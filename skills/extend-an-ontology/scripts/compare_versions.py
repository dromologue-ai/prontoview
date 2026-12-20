#!/usr/bin/env python3
"""Compare two versions of an ontology and say which Semantic Versioning bump the change needs.

Usage: python compare_versions.py [--json] OLD NEW

OLD and NEW are Turtle files or folders of Turtle files. The bump is judged by the effect on records, as Skill-O
defines it:

  major  a change that can make a valid record invalid, or leave a record's terms undefined: a class or property
         removed, a concept removed, or a shape added or made stricter (a higher sh:minCount, a lower sh:maxCount,
         a new constraint on a path)
  minor  terms, concepts or contexts added, with no shape made stricter
  patch  only labels, comments, definitions or other annotations changed

It also checks that NEW's owl:versionInfo is at least the bump it needs above OLD's.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from rdflib import BNode, Graph, Namespace
from rdflib.namespace import OWL, RDF, RDFS, SKOS

SH = Namespace("http://www.w3.org/ns/shacl#")
SO = Namespace("https://skill-ontology.ai/ns#")
ANNOTATIONS = {RDFS.label, RDFS.comment, SKOS.prefLabel, SKOS.altLabel, SKOS.definition, SKOS.scopeNote,
               SKOS.example, SKOS.notation, OWL.versionInfo, SH.message, SH.name, SH.description}
LIMITS = {SH.minCount: "up", SH.minLength: "up", SH.minInclusive: "up", SH.minExclusive: "up",
          SH.maxCount: "down", SH.maxLength: "down", SH.maxInclusive: "down", SH.maxExclusive: "down"}


def load(path: Path) -> Graph:
    graph = Graph()
    for file in ([path] if path.is_file() else sorted(path.rglob("*.ttl"))):
        if "examples" not in file.parts:
            graph.parse(file, format="turtle")
    return graph


def terms(graph: Graph) -> set:
    kinds = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, SKOS.Concept, SO.Context)
    return {s for k in kinds for s in graph.subjects(RDF.type, k) if not isinstance(s, BNode)}


def constraints(graph: Graph) -> dict:
    """Each property shape's constraints, keyed by (target class, path)."""
    out = {}
    for shape in graph.subjects(RDF.type, SH.NodeShape):
        targets = tuple(sorted(str(t) for t in graph.objects(shape, SH.targetClass))) or (str(shape),)
        for prop in graph.objects(shape, SH.property):
            path = graph.value(prop, SH.path)
            values = {p: o for p, o in graph.predicate_objects(prop) if p not in ANNOTATIONS and p != SH.path}
            for target in targets:
                out[(target, str(path))] = values
    return out


def compare(old: Graph, new: Graph) -> tuple[str, list[str]]:
    reasons = []
    removed, added = terms(old) - terms(new), terms(new) - terms(old)
    for term in sorted(removed, key=str):
        reasons.append(f"major: {term} was removed")
    before, after = constraints(old), constraints(new)
    for key, values in after.items():
        if key not in before:
            reasons.append(f"major: a new rule on {key[1]} for {key[0]}")
            continue
        for predicate, value in values.items():
            was = before[key].get(predicate)
            if was is None:
                reasons.append(f"major: {key[1]} for {key[0]} gained {predicate.n3(new.namespace_manager)}")
            elif predicate in LIMITS:
                try:
                    tighter = float(value) > float(was) if LIMITS[predicate] == "up" else float(value) < float(was)
                except ValueError:
                    tighter = value != was
                if tighter:
                    reasons.append(f"major: {key[1]} for {key[0]} tightened {predicate.n3(new.namespace_manager)} from {was} to {value}")
            elif value != was:
                reasons.append(f"major: {key[1]} for {key[0]} changed {predicate.n3(new.namespace_manager)}")
    for term in sorted(added, key=str):
        reasons.append(f"minor: {term} was added")
    if not reasons:
        changed = {(s, p) for s, p, _ in (old ^ new) if p in ANNOTATIONS and p != OWL.versionInfo}
        if changed:
            reasons.append(f"patch: {len(changed)} label(s), comment(s) or definition(s) changed")
    for level in ("major", "minor", "patch"):
        if any(r.startswith(level) for r in reasons):
            return level, reasons
    return "none", reasons


def version(graph: Graph) -> tuple[int, int, int] | None:
    for onto in graph.subjects(RDF.type, OWL.Ontology):
        if (imports := list(graph.objects(onto, OWL.imports))) and len(list(graph.subjects(RDF.type, OWL.Ontology))) > 1:
            continue  # an extension or policy; the main ontology carries the version
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(graph.value(onto, OWL.versionInfo) or ""))
        if match:
            return tuple(int(x) for x in match.groups())
    return None


def enough(old: tuple, new: tuple, bump: str) -> bool:
    need = {"major": (old[0] + 1, 0, 0), "minor": (old[0], old[1] + 1, 0), "patch": (old[0], old[1], old[2] + 1),
            "none": old}[bump]
    return new >= need


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    old, new = load(args.old), load(args.new)
    bump, reasons = compare(old, new)
    was, now = version(old), version(new)
    ok = was is not None and now is not None and enough(was, now, bump)
    if args.json:
        print(json.dumps({"bump": bump, "reasons": reasons, "old": was and ".".join(map(str, was)),
                          "new": now and ".".join(map(str, now)), "version_ok": ok}, indent=2))
    else:
        print(f"Needs a {bump} version." if bump != "none" else "No change to the graph's terms or rules.")
        for reason in reasons:
            print(f"  {reason}")
        if not ok:
            print(f"The version moved from {was and '.'.join(map(str, was))} to {now and '.'.join(map(str, now))}, "
                  f"which is not enough for a {bump} change.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
