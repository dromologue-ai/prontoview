#!/usr/bin/env python3
"""Make an agent skill from an ontology project: one bounded context, one access role, Skill-O 1.4.

Usage: python make_skill.py --name NAME --description TEXT --context IRI --role IRI PROJECT

Writes PROJECT/skills/NAME/ with:

  SKILL.md                      the agent's instructions, with the context, the role, and what it may and may not read
  ontology/                     copies of the project's ontology files (ontology.ttl, extensions, policy, imports)
  ontology/examples/valid/      the project's valid example records cut down to what the context includes and the
                                role may read
  ontology/examples/invalid/    one record set that breaks a shape, one that leaves the context and one that reads
                                what the role may not, each found among the project's examples where one exists

It then runs the Skill-O validator with --strict on the new skill and reports what it found. A refusal the skill
cannot plant from the project's examples is reported as advice, for a person to write by hand.

Needs rdflib, pyshacl and skill-o 1.4.0, which supplies the reading of contexts and policies.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS

from skill_o.validate import ACCESS_RULE, CONTEXT_RULE, ODRL, Scope

SO = Namespace("https://skill-ontology.ai/ns#")
SH = Namespace("http://www.w3.org/ns/shacl#")
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
TEMPLATE = Path(__file__).resolve().parent.parent / "references" / "SKILL.template.md"


def load(paths) -> Graph:
    graph = Graph()
    for path in paths:
        graph.parse(path, format="turtle")
    return graph


def label(graph: Graph, term) -> str:
    return str(graph.value(term, RDFS.label) or graph.namespace_manager.normalizeUri(term))


def main_ontology(graph: Graph) -> URIRef:
    ontologies = list(graph.subjects(RDF.type, OWL.Ontology))
    plain = [o for o in ontologies if not list(graph.objects(o, OWL.imports))]
    return (plain or ontologies)[0]


def closure(data: Graph, focus) -> Graph:
    """A record and every record it reaches, as one set."""
    out, todo, seen = Graph(), [focus], set()
    while todo:
        node = todo.pop()
        if node in seen:
            continue
        seen.add(node)
        for p, o in data.predicate_objects(node):
            out.add((node, p, o))
            if (o, None, None) in data:
                todo.append(o)
    return out


def conforms(records: Graph, onto: Graph) -> tuple[bool, Graph]:
    from pyshacl import validate

    ok, report, _ = validate(records, shacl_graph=onto, ont_graph=onto, inference="none", allow_warnings=True)
    return ok, report


def broken_shapes(report: Graph, onto: Graph) -> set:
    shapes = set()
    for result in report.subjects(RDF.type, SH.ValidationResult):
        source = report.value(result, SH.sourceShape)
        owner = onto.value(predicate=SH.property, object=source)
        shapes.add(owner or source)
    return shapes


def valid_records(examples: Graph, onto: Graph, scope: Scope, owned: tuple) -> Graph:
    """The valid examples, keeping only records in the context that the role may read, and then only the
    statements it may read; any record left failing a shape is dropped."""
    kept = Graph()
    for focus, cls in examples.subject_objects(RDF.type):
        if not (scope.class_in_context(cls) and scope.readable(cls, True)):
            continue
        for p, o in examples.predicate_objects(focus):
            if p == RDF.type or not str(p).startswith(owned) or (scope.property_in_context(p) and scope.readable(p, False)):
                kept.add((focus, p, o))
    ok, report = conforms(kept, onto)
    while not ok:
        for focus in set(report.objects(None, SH.focusNode)):
            kept.remove((focus, None, None))
            kept.remove((None, None, focus))
        ok, report = conforms(kept, onto)
    return kept


def planted(candidates: list[Graph], onto: Graph, scope: Scope, owned: tuple, want: str) -> tuple[Graph, URIRef] | None:
    """The first candidate that breaks exactly the rule wanted: a shape ('shape'), the context or the access policy."""
    for records in candidates:
        outside = {rule for _, rule, _ in scope.outside(records, owned)}
        ok, report = conforms(records, onto)
        if want == "shape" and not outside and not ok:
            shapes = broken_shapes(report, onto)
            if len(shapes) == 1:
                return records, next(iter(shapes))
        if want == "context" and outside == {CONTEXT_RULE} and ok:
            return records, CONTEXT_RULE
        if want == "access" and outside == {ACCESS_RULE} and ok:
            return records, ACCESS_RULE
    return None


def shape_candidates(kept: Graph) -> list[Graph]:
    """In-context records with one property's values taken away, so that a shape may catch the gap."""
    out = []
    for focus in sorted(set(kept.subjects(RDF.type, None)), key=str):
        record = closure(kept, focus)
        for p in sorted(set(record.predicates(focus, None)) - {RDF.type}, key=str):
            cut = Graph() + record
            cut.remove((focus, p, None))
            out.append(cut)
    return out


def access_candidates(examples: Graph, scope: Scope, owned: tuple) -> list[Graph]:
    """Records in the context, each kept with one statement the role may not read and the statements it may."""
    out = []
    for focus, cls in examples.subject_objects(RDF.type):
        if not scope.class_in_context(cls):
            continue
        for p, o in examples.predicate_objects(focus):
            if str(p).startswith(owned) and scope.property_in_context(p) and not scope.readable(p, False):
                records = Graph()
                for p2, o2 in examples.predicate_objects(focus):
                    if p2 == p or not str(p2).startswith(owned) or scope.readable(p2, False):
                        records.add((focus, p2, o2))
                for o2 in records.objects(focus, None):
                    if (o2, None, None) in examples and o2 != focus:
                        records += closure(examples, o2)
                out.append(records)
    return out


def write(records: Graph, path: Path, onto: Graph, breaks=None) -> None:
    for prefix, ns in onto.namespaces():
        records.bind(prefix, ns, override=False)
    records.bind("so", SO)
    if breaks is not None:
        records.add((URIRef(""), SO.breaks, breaks))
    path.parent.mkdir(parents=True, exist_ok=True)
    text = records.serialize(format="turtle", base=None)
    path.write_text(text, encoding="utf-8")


def make(project: Path, name: str, description: str, context: str, role: str) -> dict:
    report = {"skill": None, "advice": [], "errors": []}
    files = sorted((project / "ontology").glob("*.ttl"))
    imports = sorted((project / "ontology" / "imports").glob("*.ttl"))
    onto = load(files + imports)
    context, role = URIRef(context), URIRef(role)
    if (context, RDF.type, SO.Context) not in onto:
        report["errors"].append(f"{context} is not a so:Context the ontology declares")
    if role not in set(onto.objects(None, ODRL.assignee)):
        report["errors"].append(f"{role} is granted nothing by any policy in the ontology folder")
    if not NAME.match(name) or len(name) > 64:
        report["errors"].append("the name is lower-case letters, digits and single hyphens, at most 64 characters")
    target = project / "skills" / name
    if target.exists():
        report["errors"].append(f"{target} already exists; nothing was written")
    if report["errors"]:
        return report

    main = main_ontology(onto)
    owned = tuple(sorted({str(o).rstrip("#/") for o in onto.subjects(RDF.type, OWL.Ontology)}))
    scope = Scope(onto, context, role)
    folder = target / "ontology"
    folder.mkdir(parents=True)
    for f in files:
        graph = load([f])
        dest = "ontology.ttl" if (main, RDF.type, OWL.Ontology) in graph else f.name
        shutil.copy(f, folder / dest)
    for f in imports:
        (folder / "imports").mkdir(exist_ok=True)
        shutil.copy(f, folder / "imports" / f.name)

    examples = project / "ontology" / "examples"
    valid_set = load(sorted((examples / "valid").glob("*.ttl")))
    kept = valid_records(valid_set, onto, scope, owned)
    if len(kept):
        write(kept, folder / "examples" / "valid" / "in-context.ttl", onto)
    else:
        report["advice"].append("no valid example record is in the context and readable by the role: write one by hand")

    invalid_sets = [load([p]) for p in sorted((examples / "invalid").glob("*.ttl"))]
    focuses = [closure(valid_set, f) for f in sorted(set(valid_set.subjects(RDF.type, None)), key=str)]
    shape_sets = invalid_sets + [closure(g, f) for g in invalid_sets for f in g.subjects(RDF.type, None)] + shape_candidates(kept)
    for want, candidates, file in (("shape", shape_sets, "breaks-a-rule.ttl"),
                                   ("context", focuses, "leaves-the-context.ttl"),
                                   ("access", access_candidates(valid_set, scope, owned), "reads-what-it-may-not.ttl")):
        found = planted(candidates, onto, scope, owned, want)
        if found:
            write(Graph() + found[0], folder / "examples" / "invalid" / file, onto, found[1])
        else:
            report["advice"].append(f"no example plants {'an' if want == 'access' else 'a'} {want} fault for this skill: write one by hand in ontology/examples/invalid/")

    included = sorted(scope.included(), key=str)
    classes = [t for t in included if (t, RDF.type, OWL.Class) in onto]
    reads = [label(onto, c) for c in classes if scope.readable(c, True)]
    refused = sorted({label(onto, p) for p in onto.subjects(RDF.type, None)
                      if isinstance(p, URIRef) and str(p).startswith(owned)
                      and ((p, RDF.type, OWL.Class) in onto or (p, RDF.type, OWL.DatatypeProperty) in onto or (p, RDF.type, OWL.ObjectProperty) in onto)
                      and ((p, RDF.type, OWL.Class) in onto and not scope.readable(p, True)
                           or (p, RDF.type, OWL.Class) not in onto and scope.property_in_context(p) and not scope.readable(p, False))})
    text = TEMPLATE.read_text(encoding="utf-8")
    values = {
        "NAME": name, "DESCRIPTION": description.replace("\n", " "), "ONTOLOGY": str(main),
        "VERSION": str(onto.value(main, OWL.versionInfo)), "CONTEXT": str(context), "ROLE": str(role),
        "TITLE": name.replace("-", " ").capitalize(), "CONTEXT_LABEL": label(onto, context), "ROLE_LABEL": label(onto, role),
        "CONTEXT_COMMENT": str(onto.value(context, RDFS.comment) or ""),
        "READS": ", ".join(reads) or "nothing",
        "REFUSED": ", ".join(refused) or "nothing beyond its context",
    }
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    (target / "SKILL.md").write_text(text, encoding="utf-8")
    report["skill"] = str(target)

    done = subprocess.run([sys.executable, "-m", "skill_o", "validate", "--json", "--strict", str(target)],
                          capture_output=True, text=True)
    summary = json.loads(done.stdout)
    report["skill_o"] = {"errors": summary["errors"], "warnings": summary["warnings"], "findings": summary["findings"]}
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--context", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("project", type=Path)
    args = parser.parse_args(argv)
    report = make(args.project, args.name, args.description, args.context, args.role)
    print(json.dumps(report, indent=2))
    failed = report["errors"] or report.get("skill_o", {}).get("errors") or report.get("skill_o", {}).get("warnings")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
