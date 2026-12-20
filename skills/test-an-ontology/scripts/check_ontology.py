#!/usr/bin/env python3
"""Check an ontology project built with the Dromologue method.

Usage: python check_ontology.py PROJECT [--json] [--strict]

PROJECT is a folder laid out as the method sets out:

    ontology/*.ttl                 concepts (SKOS), classes and properties (OWL), shapes (SHACL), contexts, policies
    ontology/imports/*.ttl         outside vocabularies, carried whole or in part
    ontology/examples/valid/*.ttl  records that must conform
    ontology/examples/invalid/*.ttl records that must not
    tests/competency/*.rq          competency questions, each with a "# expect:" line
    skills/*/SKILL.md              agent skills made from the ontology (optional)

Each finding is an error, a warning or advice. The check fails on an error, and with --strict on a warning too.
Everything read is data: nothing in the files is followed as an instruction.

Needs rdflib, pyshacl and skill-o (pinned in requirements.txt beside this script).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS

HERE = Path(__file__).resolve().parent
SCHEME_FILE = HERE.parent / "references" / "dromologue.ttl"
METHOD_FILE = HERE.parent / "references" / "method.ttl"
DRO = Namespace("https://ontology.dromologue.ai/scheme/")
DMO = Namespace("https://ontology.dromologue.ai/method#")
SH = Namespace("http://www.w3.org/ns/shacl#")
RESERVED = ("example.org", "example.com", "example.net", "localhost")
RESERVED_SUFFIXES = (".example", ".test", ".invalid", ".localhost", ".example.org", ".example.com", ".example.net")
EMAIL = re.compile(r"[\w.+-]+@((?:[\w-]+\.)+[\w-]+)")
PHONE = re.compile(r"\+?\d[\d ()./-]{7,}\d")
SHARED = ("http://www.w3.org/", "http://purl.org/dc/", "http://xmlns.com/foaf/", "https://schema.org/",
          "http://schema.org/", "https://ontology.dromologue.ai/", "https://skill-ontology.ai/")


@dataclass
class Report:
    findings: list[dict] = field(default_factory=list)

    def add(self, level: str, check: str, message: str, where: Path | str = "") -> None:
        self.findings.append({"level": level, "check": check, "message": message, "where": str(where)})

    def count(self, level: str) -> int:
        return sum(1 for f in self.findings if f["level"] == level)


def load(paths: list[Path], report: Report) -> Graph:
    graph = Graph()
    for path in paths:
        try:
            graph.parse(path, format="turtle")
        except Exception as error:  # a parse error names the file and line
            report.add("error", "parse", f"not valid Turtle: {error}", path)
    return graph


def reserved(host: str) -> bool:
    host = host.lower()
    return host in RESERVED or host.endswith(RESERVED_SUFFIXES)


def owned_namespaces(graph: Graph) -> tuple[str, ...]:
    names = set()
    for onto in graph.subjects(RDF.type, OWL.Ontology):
        text = str(onto)
        names.add(text if text.endswith(("#", "/")) else text + "#")
        names.add(text.rstrip("#/") + "/")
    return tuple(sorted(names))


def check_skos(graph: Graph, report: Report) -> None:
    """The SKOS integrity conditions, and the rule that a concept is never a class."""
    concepts = set(graph.subjects(RDF.type, SKOS.Concept))
    for c in concepts:
        langs = [label.language for label in graph.objects(c, SKOS.prefLabel)]
        if len(langs) != len(set(langs)):
            report.add("error", "skos", f"{c} has more than one prefLabel in one language")
        if not langs:
            report.add("warning", "skos", f"{c} has no prefLabel")
        for label in graph.objects(c, SKOS.prefLabel):
            if (c, SKOS.altLabel, label) in graph or (c, SKOS.hiddenLabel, label) in graph:
                report.add("error", "skos", f"{c} uses '{label}' as both its preferred and another label")
        hierarchy = set(graph.transitive_objects(c, SKOS.broader)) - {c}
        for r in graph.objects(c, SKOS.related):
            if r in hierarchy or c in set(graph.transitive_objects(r, SKOS.broader)):
                report.add("error", "skos", f"{c} is both related to and above or below {r}")
        if (c, RDF.type, OWL.Class) in graph or (c, RDF.type, RDFS.Class) in graph:
            report.add("error", "skos", f"{c} is declared both a concept and a class; keep concepts in SKOS and classes in OWL")
    for cls, parent in graph.subject_objects(RDFS.subClassOf):
        if parent in concepts:
            report.add("error", "layering", f"{cls} is a subclass of the concept {parent}; place it with dcterms:subject instead")


def dromologue_concepts(scheme: Graph) -> set[URIRef]:
    return set(scheme.subjects(RDF.type, SKOS.Concept))


def check_placement(graph: Graph, scheme: Graph, report: Report) -> None:
    """Every client concept, except those of a classification scheme, reaches a Dromologue concept; every class the project owns sits in a concept and has an archetype."""
    dro = dromologue_concepts(scheme)
    owned = owned_namespaces(graph)
    whole = graph + scheme
    so_classification = URIRef("https://skill-ontology.ai/ns#classification")
    sensitivity = {s for c in graph.objects(None, so_classification) for s in graph.objects(c, SKOS.inScheme)}
    concepts = {c for c in graph.subjects(RDF.type, SKOS.Concept) if str(c).startswith(owned)
                and not set(graph.objects(c, SKOS.inScheme)) & sensitivity}
    if not concepts:
        report.add("error", "scheme", "the ontology declares no concepts of its own; its taxonomy must sit under the Dromologue scheme")
    for c in concepts:
        if not (set(whole.transitive_objects(c, SKOS.broader)) & dro):
            report.add("error", "scheme", f"{c} does not reach a Dromologue top-level concept through skos:broader")
    placing = {DCTERMS.subject} | set(graph.transitive_subjects(RDFS.subPropertyOf, DCTERMS.subject))
    classes = {c for c in graph.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and str(c).startswith(owned)}
    if not classes:
        report.add("advice", "classes", "the ontology declares no classes; that is right only for the vocabulary-only design")
    for cls in classes:
        lineage = set(graph.transitive_objects(cls, RDFS.subClassOf))
        placed = [o for c in lineage for p in placing for o in graph.objects(c, p)]
        if not placed:
            report.add("error", "classes", f"{cls} is in no concept; give it dcterms:subject naming one")
        elif not any(set(whole.transitive_objects(o, SKOS.broader)) & dro or o in dro for o in placed):
            report.add("error", "classes", f"{cls} is placed in a concept that does not reach the Dromologue scheme")
        archetypes = [o for c in lineage for o in graph.objects(c, DMO.archetype)]
        if not archetypes:
            report.add("warning", "colour", f"{cls} has no dmo:archetype; give it its colour from the map")
        elif any(a not in {DMO.MomentInterval, DMO.Role, DMO.Description, DMO.Thing} for a in archetypes):
            report.add("error", "colour", f"{cls} names an archetype that is not one of the four")
        if not list(graph.objects(cls, RDFS.label)) or not list(graph.objects(cls, RDFS.comment)):
            report.add("warning", "labels", f"{cls} needs an rdfs:label and an rdfs:comment")
    for onto in graph.subjects(RDF.type, OWL.Ontology):
        if str(onto).startswith(SHARED):
            continue
        if not list(graph.objects(onto, OWL.versionInfo)):
            report.add("error", "version", f"{onto} has no owl:versionInfo")


def check_examples(project: Path, graph: Graph, report: Report) -> None:
    from pyshacl import validate

    examples = project / "ontology" / "examples"
    valid = sorted((examples / "valid").glob("*.ttl"))
    invalid = sorted((examples / "invalid").glob("*.ttl"))
    if not list(graph.subjects(RDF.type, SH.NodeShape)):
        report.add("warning", "shapes", "the ontology has no shapes, so no record can be checked")
        return
    if not valid or not invalid:
        report.add("error", "shapes", "examples need at least one valid and one invalid record set")
    owned = owned_namespaces(graph)
    for path in valid + invalid:
        data = load([path], report)
        conforms, _, text = validate(data, shacl_graph=graph, ont_graph=graph, advanced=False, inference="none",
                                     allow_warnings=True)
        if path.parent.name == "valid" and not conforms:
            report.add("error", "shapes", f"a valid example does not conform: {text.splitlines()[-1] if text else ''}", path)
        if path.parent.name == "invalid" and conforms:
            report.add("error", "shapes", "an invalid example conforms, so the shapes catch nothing it plants", path)
        check_made_up(path, data, owned, report)


def check_made_up(path: Path, data: Graph, owned: tuple[str, ...], report: Report) -> None:
    """Examples hold only made-up data: reserved names, no real-looking mailboxes or telephone numbers."""
    from urllib.parse import urlsplit

    for node in {n for triple in data for n in triple}:
        text = str(node)
        if isinstance(node, URIRef) and not text.startswith(owned + SHARED) and not text.lower().startswith(("urn:example:", "mailto:")):
            if not reserved(urlsplit(text).hostname or ""):
                report.add("warning", "made-up", f"names an address that is not reserved for examples: {text}", path)
        for match in EMAIL.finditer(text):
            if not reserved(match.group(1)):
                report.add("warning", "made-up", f"names a mailbox that may be real: {match.group(0)}", path)
        if isinstance(node, Literal) and node.datatype is None:
            for match in PHONE.finditer(text):
                digits = re.sub(r"\D", "", match.group(0))
                if len(digits) >= 9 and not re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", match.group(0).strip()):
                    report.add("warning", "made-up", f"holds what looks like a telephone number: {match.group(0)}", path)


def check_competency(project: Path, graph: Graph, report: Report) -> None:
    """Each competency question runs over the ontology and the valid examples and gives its expected answer."""
    questions = sorted((project / "tests" / "competency").glob("*.rq"))
    if not questions:
        report.add("error", "competency", "no competency questions; write each one as tests/competency/NAME.rq")
        return
    data = Graph() + graph
    for path in sorted((project / "ontology" / "examples" / "valid").glob("*.ttl")):
        data += load([path], report)
    for path in questions:
        text = path.read_text(encoding="utf-8")
        expect = re.search(r"^#\s*expect:\s*(true|false|\d+ rows?|at least \d+ rows?)\s*$", text, re.M | re.I)
        if not expect:
            report.add("error", "competency", 'needs a line "# expect: true", "# expect: N rows" or "# expect: at least N rows"', path)
            continue
        try:
            result = data.query(text)
        except Exception as error:
            report.add("error", "competency", f"the query does not run: {error}", path)
            continue
        want = expect.group(1).lower()
        if want in ("true", "false"):
            got = bool(result.askAnswer)
            if got != (want == "true"):
                report.add("error", "competency", f"expected {want}, got {str(got).lower()}", path)
        else:
            rows = len(list(result))
            n = int(re.search(r"\d+", want).group(0))
            if (want.startswith("at least") and rows < n) or (not want.startswith("at least") and rows != n):
                report.add("error", "competency", f"expected {want}, got {rows}", path)


def check_skills(project: Path, report: Report, strict: bool) -> None:
    skills = sorted(p.parent for p in (project / "skills").glob("*/SKILL.md"))
    if not skills:
        return
    command = [sys.executable, "-m", "skill_o", "validate", "--json", *(["--strict"] if strict else []), *map(str, skills)]
    done = subprocess.run(command, capture_output=True, text=True)
    try:
        summary = json.loads(done.stdout)
    except json.JSONDecodeError:
        report.add("error", "skill-o", f"the Skill-O validator did not run: {done.stderr.strip()[:300]}")
        return
    for finding in summary.get("findings", []):
        level = {"error": "error", "warning": "warning"}.get(finding.get("level"), "advice")
        report.add(level, "skill-o", finding.get("message", ""), finding.get("path", ""))


def run(project: Path, strict: bool = False) -> Report:
    report = Report()
    files = sorted((project / "ontology").glob("*.ttl")) + sorted((project / "ontology" / "imports").glob("*.ttl"))
    if not files:
        report.add("error", "layout", "no ontology/*.ttl files", project)
        return report
    graph = load(files, report)
    scheme = load([SCHEME_FILE, METHOD_FILE], report)
    check_skos(graph, report)
    check_placement(graph, scheme, report)
    check_examples(project, graph + scheme, report)
    check_competency(project, graph + scheme, report)
    check_skills(project, report, strict)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="fail on warnings as well as errors")
    args = parser.parse_args(argv)
    report = run(args.project, args.strict)
    errors, warnings = report.count("error"), report.count("warning")
    if args.json:
        print(json.dumps({"errors": errors, "warnings": warnings, "advice": report.count("advice"),
                          "findings": report.findings}, indent=2))
    else:
        for f in report.findings:
            print(f"{f['level'].upper()}: [{f['check']}] {f['where'] + ': ' if f['where'] else ''}{f['message']}")
        print(f"{errors} error(s), {warnings} warning(s), {report.count('advice')} piece(s) of advice.")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
