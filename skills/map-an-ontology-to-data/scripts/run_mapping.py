#!/usr/bin/env python3
"""Run an ontology project's RML mappings, record where each record came from, and check the result.

Usage: python run_mapping.py [--out FILE] [--strict] [--json] PROJECT

Reads every mappings/*.rml.ttl in PROJECT (sources are named relative to PROJECT), and:

  1. checks that every class and property the mappings use is declared in the ontology (error if not);
  2. lists the ontology's classes that no mapping produces (advice);
  3. materialises the records with morph-kgc;
  4. adds PROV-O: one prov:Activity for the run, with its time, the mapping files and the sources it used, and
     prov:wasGeneratedBy on every record;
  5. checks the records against the ontology's SHACL shapes and reports each record that falls short, with the
     shape's message: a fault in the source data is a warning, or an error under --strict.

The records are written to FILE (default: PROJECT/out/records.ttl). They are the organisation's data: keep them in
its own systems, never in a skill or a public repository.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, XSD

PROV = Namespace("http://www.w3.org/ns/prov#")
RR = Namespace("http://www.w3.org/ns/r2rml#")
RML = Namespace("http://semweb.mmlab.be/ns/rml#")
SH = Namespace("http://www.w3.org/ns/shacl#")
BUILT_IN = (str(RDF), str(RDFS), str(OWL), str(XSD), str(PROV))


def ontology(project: Path) -> Graph:
    graph = Graph()
    for path in sorted((project / "ontology").glob("*.ttl")) + sorted((project / "ontology" / "imports").glob("*.ttl")):
        graph.parse(path, format="turtle")
    return graph


def declared(graph: Graph) -> set[URIRef]:
    kinds = (OWL.Class, RDFS.Class, OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property, OWL.AnnotationProperty)
    return {s for k in kinds for s in graph.subjects(RDF.type, k)}


def check_terms(mappings: Graph, onto: Graph, findings: list) -> None:
    known = declared(onto)
    used = set(mappings.objects(None, RR["class"])) | set(mappings.objects(None, RR.predicate))
    for term in sorted(used - known, key=str):
        if not str(term).startswith(BUILT_IN):
            findings.append({"level": "error", "check": "terms",
                             "message": f"the mappings use {term}, which the ontology does not declare"})


def coverage(mappings: Graph, onto: Graph, findings: list) -> None:
    namespaces = tuple(str(o).rstrip("#/") for o in onto.subjects(RDF.type, OWL.Ontology))
    produced = set(mappings.objects(None, RR["class"]))
    owned = {c for c in onto.subjects(RDF.type, OWL.Class) if str(c).startswith(namespaces)}
    missing = sorted(owned - produced, key=str)
    if missing:
        findings.append({"level": "advice", "check": "coverage",
                         "message": "no mapping produces " + ", ".join(m.n3(onto.namespace_manager) for m in missing)})


def materialise(project: Path, files: list[Path]) -> Graph:
    import logging

    import morph_kgc

    logging.getLogger("morph_kgc").setLevel(logging.WARNING)
    config = "[DataSource]\nmappings: " + ",".join(str(f.relative_to(project)) for f in files) + "\n"
    here = os.getcwd()
    os.chdir(project)
    try:
        return morph_kgc.materialize(config)
    finally:
        os.chdir(here)


def provenance(records: Graph, mappings: Graph, files: list[Path], project: Path) -> URIRef:
    run = URIRef(f"urn:uuid:{uuid.uuid4()}")
    records.add((run, RDF.type, PROV.Activity))
    records.add((run, PROV.startedAtTime, Literal(datetime.now(timezone.utc).isoformat(), datatype=XSD.dateTime)))
    for f in files:
        records.add((run, PROV.used, Literal(str(f.relative_to(project)))))
    for source in sorted({str(s) for s in mappings.objects(None, RML.source)}):
        records.add((run, DCTERMS.source, Literal(source)))
    for subject in set(records.subjects(RDF.type, None)) - {run}:
        records.add((subject, PROV.wasGeneratedBy, run))
    return run


def check_records(records: Graph, onto: Graph, findings: list, strict: bool) -> None:
    from pyshacl import validate

    conforms, report, _ = validate(records, shacl_graph=onto, ont_graph=onto, inference="none", allow_warnings=True)
    if conforms:
        return
    for result in report.subjects(RDF.type, SH.ValidationResult):
        focus = report.value(result, SH.focusNode)
        message = report.value(result, SH.resultMessage)
        findings.append({"level": "error" if strict else "warning", "check": "shapes",
                         "message": f"{focus}: {message}"})


def run(project: Path, out: Path | None = None, strict: bool = False) -> tuple[list, Graph | None]:
    findings: list = []
    files = sorted((project / "mappings").glob("*.rml.ttl"))
    if not files:
        return [{"level": "error", "check": "layout", "message": "no mappings/*.rml.ttl in the project"}], None
    mappings = Graph()
    for f in files:
        mappings.parse(f, format="turtle")
    onto = ontology(project)
    check_terms(mappings, onto, findings)
    coverage(mappings, onto, findings)
    if any(f["level"] == "error" for f in findings):
        return findings, None
    records = materialise(project, files)
    provenance(records, mappings, files, project)
    check_records(records, onto, findings, strict)
    target = out or project / "out" / "records.ttl"
    if "skills" in target.resolve().parts:
        findings.append({"level": "error", "check": "privacy", "message": "records are never written inside a skill"})
        return findings, records
    target.parent.mkdir(parents=True, exist_ok=True)
    records.serialize(target, format="turtle")
    return findings, records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings, records = run(args.project, args.out, args.strict)
    errors = sum(1 for f in findings if f["level"] == "error")
    if args.json:
        print(json.dumps({"errors": errors, "records": len(records) if records is not None else 0, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['level'].upper()}: [{f['check']}] {f['message']}")
        print(f"{len(records) if records is not None else 0} statements written; {errors} error(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
