# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Dromologue
"""Check an ontology, its shapes and its sample records against the standards
the ontology builder works to, and against the archetypes.

    python3 tools/ontology_check.py FILE... [--standards DIR] [--kit DIR]
        [--robot JAR] [--questions FILE] [--json]

Its home is ProntoView's builder kit (change 034), where `prontoview validate`
runs it; its digest is recorded in builder/KIT-LOCK.json, and a repository
that wants the same check takes it from a ProntoView release.

Each check below has a planted defect in tests that shows it can fail.

  syntax       every file parses as RDF, with no warnings
  terms        every term used from a standard namespace exists in that standard
  shacl        every shapes graph is valid SHACL (the W3C's shapes for SHACL)
  header       an ontology has a label, one version of three numbers and a licence;
               its own classes and properties have labels and definitions
  archetypes   in an ontology that imports the archetypes, an own class names at
               most one archetype, and one that names it carries its usual rules
  records      sample records meet the rules; warnings are reported, not failed
  can-fail     each record marked as breaking a rule on purpose breaks that rule
               and no other, and every rule of the person's own is broken by one
  round-trip   each file survives N-Triples, RDF/XML and JSON-LD and back unchanged
  owl-dl       the ontology is in the OWL 2 DL profile (ROBOT, needs Java)
  reasoner     the ontology is consistent with no unsatisfiable class (HermiT
               through ROBOT, needs Java)
  questions    each question returns its expected answer

Needs rdflib and pyshacl. A check that cannot run says so and is counted as
skipped, never as passed.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import rdflib
from rdflib import BNode, Graph, Literal, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import OWL, RDF, RDFS

SH = rdflib.Namespace("http://www.w3.org/ns/shacl#")
ARC = rdflib.Namespace("https://dromologue.ai/ns/archetypes#")
RV = rdflib.Namespace("https://dromologue.ai/ns/review#")
ARCHETYPES = URIRef("https://dromologue.ai/ns/archetypes")
REVIEW_NS = "https://dromologue.ai/ns/review#"
FORMATS = {".ttl": "turtle", ".nt": "nt", ".rdf": "xml", ".owl": "xml", ".jsonld": "json-ld", ".xml": "xml"}
USUAL = {ARC.MomentInterval: ARC.MomentIntervalUsual, ARC.MomentIntervalDetail: ARC.MomentIntervalDetailUsual,
         ARC.Role: ARC.RoleUsual, ARC.PartyPlaceThing: ARC.PartyPlaceThingUsual, ARC.Party: ARC.PartyPlaceThingUsual,
         ARC.Place: ARC.PartyPlaceThingUsual, ARC.Thing: ARC.PartyPlaceThingUsual,
         ARC.Description: ARC.DescriptionUsual}
CHECKS = ("syntax", "terms", "shacl", "header", "archetypes", "records", "can-fail", "round-trip",
          "owl-dl", "reasoner", "questions")
HERE = Path(__file__).resolve().parent


@dataclass
class Finding:
    check: str
    message: str
    file: str = ""
    level: str = "error"  # error, warning or skipped

    def line(self):
        where = f"{self.file}: " if self.file else ""
        return f"[{self.check}] {self.level}: {where}{self.message}"


@dataclass
class Report:
    findings: list = field(default_factory=list)
    ran: set = field(default_factory=set)

    def add(self, check, message, file="", level="error"):
        self.findings.append(Finding(check, message, str(file), level))

    @property
    def errors(self):
        return [f for f in self.findings if f.level == "error"]

    def summary(self):
        out = {}
        for c in CHECKS:
            fs = [f for f in self.findings if f.check == c]
            if any(f.level == "error" for f in fs):
                out[c] = "failed"
            elif any(f.level == "skipped" for f in fs) and c not in self.ran:
                out[c] = "skipped"
            elif c in self.ran:
                out[c] = "passed"
            else:
                out[c] = "not applicable"
        return out

    def as_json(self):
        return {"summary": self.summary(), "findings": [f.__dict__ for f in self.findings]}


# --- reading ---------------------------------------------------------------

class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.records = []

    def emit(self, record):
        self.records.append(record.getMessage())


def parse(path, report=None):
    """The file's graph, or None when it does not parse. Warnings rdflib logs
    while parsing (a literal that is not of its datatype) are findings."""
    fmt = FORMATS.get(Path(path).suffix.lower(), "turtle")
    cap = _Capture()
    log = logging.getLogger("rdflib")
    log.addHandler(cap)
    try:
        g = Graph().parse(str(path), format=fmt)
    except Exception as e:  # noqa: BLE001 - every parse failure is a finding
        if report:
            report.add("syntax", f"does not parse: {str(e).splitlines()[0][:300]}", path)
        return None
    finally:
        log.removeHandler(cap)
    if report:
        for m in cap.records:
            report.add("syntax", f"parses with a warning: {m.splitlines()[0][:300]}", path)
    return g


def load_standards(standards):
    """{namespace: set of names it defines}, from the standards lock."""
    lock = json.loads((Path(standards) / "lock.json").read_text(encoding="utf-8"))
    names = {}
    for prefix, v in lock["vocabularies"].items():
        if prefix == "shsh":
            continue
        g = Graph().parse(str(Path(standards) / "vocabularies" / v["file"]), format=v["format"])
        ns = v["namespace"]
        names[ns] = {str(s)[len(ns):] for s in g.subjects() if isinstance(s, URIRef) and str(s).startswith(ns)}
    names[lock["xsd"]["namespace"]] = set(lock["xsd"]["names"])
    return names


def own_namespace(g):
    """The IRI an ontology's own terms start with, or None for a graph with no
    owl:Ontology."""
    onts = [o for o in g.subjects(RDF.type, OWL.Ontology) if isinstance(o, URIRef)]
    if not onts:
        return None
    return str(onts[0])


def shape_nodes(g):
    """Every node that is part of a shape: shapes, and the blank nodes and
    lists hanging from them."""
    seen, todo = set(), [s for s in g.subjects(RDF.type, SH.NodeShape)]
    todo += list(g.subjects(RDF.type, SH.PropertyShape))
    todo += [s for s, p, _ in g if str(p).startswith(str(SH)) and s not in todo]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        for _, o in g.predicate_objects(n):
            if isinstance(o, BNode):
                todo.append(o)
    return seen


def owl_part(g):
    """The graph without its shapes and review marks: what an OWL tool reads."""
    shapes = shape_nodes(g)
    out = Graph()
    for t in g:
        s, p, o = t
        if s in shapes or str(p).startswith(REVIEW_NS):
            continue
        out.add(t)
    for prefix, ns in g.namespaces():
        out.bind(prefix, ns)
    return out


def instance_part(g):
    """Triples about records: subjects that are neither terms, shapes nor the ontology."""
    shapes = shape_nodes(g)
    term_types = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty,
                  OWL.Ontology, RDFS.Class, RDF.Property}
    terms = {s for s, o in g.subject_objects(RDF.type) if o in term_types}
    return {s for s in g.subjects() if s not in shapes and s not in terms}


# --- the checks --------------------------------------------------------------

def check_terms(files, graphs, standards, report):
    names = load_standards(standards)
    for f in files:
        g = graphs.get(f)
        if g is None:
            continue
        missing = set()
        for t in g:
            for n in t:
                if not isinstance(n, URIRef):
                    continue
                s = str(n)
                for ns, defined in names.items():
                    if s.startswith(ns):
                        local = s[len(ns):]
                        if local and local not in defined and not (ns.endswith("rdf-syntax-ns#") and local.startswith("_")):
                            missing.add(s)
                        break
        for m in sorted(missing):
            report.add("terms", f"{m} is not defined by its standard", f)
    report.ran.add("terms")


def check_shacl(files, graphs, standards, report):
    from pyshacl import validate
    lock = json.loads((Path(standards) / "lock.json").read_text(encoding="utf-8"))
    shsh = Graph().parse(str(Path(standards) / "vocabularies" / lock["vocabularies"]["shsh"]["file"]), format="turtle")
    for f in files:
        g = graphs.get(f)
        if g is None or not shape_nodes(g):
            continue
        ok, _, text = validate(g, shacl_graph=shsh, inference="none", allow_warnings=False)
        if not ok:
            report.add("shacl", "is not valid SHACL: " + _violations(text), f)
    report.ran.add("shacl")


def _violations(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith(("Message:", "Focus Node:", "Result Path:"))]
    return "; ".join(lines[:6])


def check_ontologies(files, graphs, kit, report):
    from pyshacl import validate
    meta = Graph().parse(str(Path(kit) / "meta-shapes.ttl"), format="turtle")
    all_shapes = Graph()
    for g in graphs.values():
        if g is not None:
            for t in g:
                all_shapes.add(t)
    for f in files:
        g = graphs.get(f)
        if g is None:
            continue
        ns = own_namespace(g)
        if ns is None:
            continue
        report.ran.add("header")
        own = Graph()
        for t in g:
            if str(t[0]).startswith(ns):
                own.add(t)
        uses_archetypes = (URIRef(ns), OWL.imports, ARCHETYPES) in g or URIRef(ns) == ARCHETYPES
        if not uses_archetypes:
            # Header and definitions only: drop the archetype rule from the shapes.
            meta_used = Graph()
            for t in meta:
                meta_used.add(t)
            for pnode in list(meta_used.objects(ARC.ClassFollowsOneArchetype, SH.property)):
                if (pnode, SH.path, ARC.archetype) in meta_used:
                    meta_used.remove((ARC.ClassFollowsOneArchetype, SH.property, pnode))
            # The taxonomy is named with the archetype ontology's arc:inGroup, so only an ontology that imports it is asked for one.
            meta_used.remove((ARC.ClassHasAPlaceInTheTaxonomy, None, None))
        else:
            meta_used = meta
            report.ran.add("archetypes")
        _, results, _ = validate(own, shacl_graph=meta_used, inference="none", allow_warnings=True)
        for msg, focus, sev in _results(results):
            check = "archetypes" if "archetype" in msg else "header"
            report.add(check, f"{_short(focus)}: {msg}", f,
                       level="error" if sev in (None, SH.Violation) else "warning")
        if (None, ARC.archetype, None) in own and not uses_archetypes:
            report.add("archetypes", "names archetypes without importing https://dromologue.ai/ns/archetypes", f)
        if uses_archetypes and URIRef(ns) != ARCHETYPES:
            for cls, arche in own.subject_objects(ARC.archetype):
                usual = USUAL.get(arche)
                if usual is None:
                    continue
                attached = any((shape, SH.node, usual) in all_shapes
                               for shape in all_shapes.subjects(SH.targetClass, cls))
                if not attached:
                    report.add("archetypes", f"{_short(cls)} does not carry its archetype's usual rules "
                               f"(a shape targeting it with sh:node {_short(usual)})", f)


def _results(results_graph):
    out = []
    for r in set(results_graph.objects(None, SH.result)):
        out.append((str(results_graph.value(r, SH.resultMessage) or "breaks a rule"),
                    results_graph.value(r, SH.focusNode), results_graph.value(r, SH.resultSeverity)))
    return sorted(out, key=lambda x: (str(x[1]), x[0]))


def _short(n):
    s = str(n)
    for sep in ("#", "/"):
        if sep in s:
            s = s.rsplit(sep, 1)[1] or s
    return s


def check_records(files, graphs, kit, report):
    """Sample records against every shape, with the archetypes' usual rules
    available for sh:node, and the marks of records broken on purpose."""
    from pyshacl import validate
    merged, shapes = Graph(), Graph()
    for f in files:
        g = graphs.get(f)
        if g is None:
            continue
        for t in g:
            merged.add(t)
    instances = instance_part(merged)
    if not instances or not shape_nodes(merged):
        return
    report.ran.add("records")
    for name in ("archetype-shapes.ttl",):
        shapes.parse(str(Path(kit) / name), format="turtle")
    for t in merged:
        shapes.add(t)
    data = Graph()
    for t in merged:
        data.add(t)
    data.parse(str(Path(kit) / "archetypes.ttl"), format="turtle")
    _, results, _ = validate(data, shacl_graph=shapes, inference="rdfs", allow_warnings=True)
    by_focus = {}
    # Top-level results only: a result nested under sh:detail carries the inner
    # shape's severity, not the severity of the shape that refers to it.
    for r in set(results.objects(None, SH.result)):
        focus = results.value(r, SH.focusNode)
        sev = results.value(r, SH.resultSeverity)
        src = results.value(r, SH.sourceShape)
        msg = str(results.value(r, SH.resultMessage) or "breaks a rule")
        by_focus.setdefault(focus, []).append((sev, src, msg))
    marked = {s: o for s, o in merged.subject_objects(RV.breaks)}
    for focus, rs in sorted(by_focus.items(), key=lambda x: str(x[0])):
        if focus in marked:
            continue
        for sev, _, msg in rs:
            level = "error" if sev == SH.Violation else "warning"
            report.add("records", f"{_short(focus)}: {msg}", level=level)
    # can-fail
    if marked:
        report.ran.add("can-fail")
    for rec, shape in marked.items():
        rs = [x for x in by_focus.get(rec, []) if x[0] == SH.Violation]
        owners = {_owner(merged, src) for _, src, _ in rs}
        if shape not in owners:
            report.add("can-fail", f"{_short(rec)} is marked as breaking {_short(shape)} but does not break it")
        others = owners - {shape}
        if others:
            report.add("can-fail", f"{_short(rec)} breaks more than the rule it is marked for: "
                       + ", ".join(sorted(_short(o) for o in others)))
    ns_list = [own_namespace(graphs[f]) for f in files if graphs.get(f) is not None and own_namespace(graphs[f])]
    if marked:
        for shape in merged.subjects(RDF.type, SH.NodeShape):
            if not any(str(shape).startswith(ns) for ns in ns_list):
                continue
            sev = merged.value(shape, SH.severity)
            if sev not in (None, SH.Violation):
                continue
            if shape not in set(marked.values()):
                report.add("can-fail", f"no sample record breaks {_short(shape)} on purpose, so it is not shown to fail")


def _owner(g, src):
    """The node shape a result's source shape belongs to."""
    if src is None:
        return None
    if (src, RDF.type, SH.NodeShape) in g and (None, SH.property, src) not in g:
        return src
    parent = g.value(predicate=SH.property, object=src)
    return parent if parent is not None else src


def check_round_trip(files, graphs, report):
    for f in files:
        g = graphs.get(f)
        if g is None:
            continue
        for fmt in ("nt", "xml", "json-ld"):
            try:
                back = Graph().parse(data=g.serialize(format=fmt), format=fmt)
            except Exception as e:  # noqa: BLE001
                report.add("round-trip", f"does not survive {fmt}: {e}", f)
                continue
            if not isomorphic(g, back):
                report.add("round-trip", f"is not the same graph after {fmt} and back", f)
    report.ran.add("round-trip")


def check_owl(files, graphs, kit, robot, report):
    onts = [f for f in files if graphs.get(f) is not None and own_namespace(graphs[f])]
    if not onts:
        return
    java = shutil.which("java")
    if not robot or not Path(robot).exists() or not java:
        for c in ("owl-dl", "reasoner"):
            report.add(c, "skipped: needs Java and ROBOT (set --robot or ONTOLOGY_CHECK_ROBOT)", level="skipped")
        return
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        entries = {}
        for p in sorted(Path(kit).glob("*.ttl")):
            try:
                g = Graph().parse(str(p), format="turtle")
            except Exception:  # noqa: BLE001 - a kit file that does not parse is not an import target
                continue
            for o in g.subjects(RDF.type, OWL.Ontology):
                entries[str(o)] = p
                for v in g.objects(o, OWL.versionIRI):
                    entries[str(v)] = p
        written = {}
        for f in onts:
            part = owl_part(graphs[f])
            out = tmp / (Path(f).stem + ".owl.ttl")
            part.serialize(str(out), format="turtle")
            written[f] = out
            for o in part.subjects(RDF.type, OWL.Ontology):
                entries[str(o)] = out
                for v in part.objects(o, OWL.versionIRI):
                    entries[str(v)] = out
        catalog = tmp / "catalog-v001.xml"
        catalog.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                           '<catalog xmlns="urn:oasis:names:tc:entity:xmlns:xml:catalog">\n'
                           + "".join(f'  <uri name="{k}" uri="{Path(v).resolve().as_uri()}"/>\n'
                                     for k, v in sorted(entries.items()))
                           + "</catalog>\n", encoding="utf-8")
        for f, out in written.items():
            r = _robot(robot, ["--catalog", str(catalog), "validate-profile", "--input", str(out),
                               "--profile", "DL", "--output", str(tmp / "profile.txt")])
            if r.returncode != 0:
                detail = (tmp / "profile.txt").read_text(encoding="utf-8") if (tmp / "profile.txt").exists() else r.stderr
                report.add("owl-dl", "is not in the OWL 2 DL profile: " + _first_lines(detail), f)
            r = _robot(robot, ["--catalog", str(catalog), "reason", "--reasoner", "hermit", "--input", str(out),
                               "--output", str(tmp / "reasoned.owl")])
            if r.returncode != 0:
                report.add("reasoner", "the reasoner refuses it: " + _first_lines(r.stdout + r.stderr), f)
    report.ran.update({"owl-dl", "reasoner"})


def _robot(jar, args):
    env = dict(os.environ)
    return subprocess.run(["java", "-jar", str(jar), *args], capture_output=True, text=True, timeout=600, env=env)


def _first_lines(text, n=4):
    lines = [ln for ln in text.splitlines() if ln.strip() and "JAVA_" not in ln and "Picked up" not in ln]
    return " | ".join(lines[:n])[:600]


def check_questions(files, graphs, questions, report):
    import yaml
    qs = yaml.safe_load(Path(questions).read_text(encoding="utf-8"))
    merged = Graph()
    for g in graphs.values():
        if g is not None:
            for t in g:
                merged.add(t)
    for q in qs.get("questions", []):
        if "expect" not in q:
            continue
        try:
            rows = merged.query(q["sparql"])
        except Exception as e:  # noqa: BLE001
            report.add("questions", f"{q['id']}: the query does not run: {e}")
            continue
        got = sorted(sorted(_term(v) for v in row) for row in rows)
        want = sorted(sorted(str(v) for v in row) for row in q["expect"])
        if got != want:
            report.add("questions", f"{q['id']}: expected {want}, got {got}")
    report.ran.add("questions")


def _term(v):
    if isinstance(v, Literal):
        return str(v)
    return _short(v)


# --- the whole check ---------------------------------------------------------

def check(files, standards, kit, robot=None, questions=None):
    files = [Path(f) for f in files]
    report = Report()
    graphs = {f: parse(f, report) for f in files}
    report.ran.add("syntax")
    check_terms(files, graphs, standards, report)
    check_shacl(files, graphs, standards, report)
    check_ontologies(files, graphs, kit, report)
    check_records(files, graphs, kit, report)
    check_round_trip(files, graphs, report)
    check_owl(files, graphs, kit, robot, report)
    if questions:
        check_questions(files, graphs, questions, report)
    return report


def default_dirs():
    """Where the standards and the kit are, beside this file in either home."""
    for base in (HERE.parent, HERE):
        st = base / "standards"
        kit = base / "free-skills" / "build-an-ontology" / "references" / "kit"
        if (st / "lock.json").exists() and kit.exists():
            return st, kit
        if (st / "lock.json").exists() and (base / "kit").exists():
            return st, base / "kit"
    return None, None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--standards")
    ap.add_argument("--kit")
    ap.add_argument("--robot", default=os.environ.get("ONTOLOGY_CHECK_ROBOT"))
    ap.add_argument("--questions")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    st, kit = default_dirs()
    report = check(a.files, a.standards or st, a.kit or kit, a.robot, a.questions)
    if a.json:
        print(json.dumps(report.as_json(), indent=2))
    else:
        for f in report.findings:
            print(f.line())
        for c, s in report.summary().items():
            print(f"{c:12} {s}")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
