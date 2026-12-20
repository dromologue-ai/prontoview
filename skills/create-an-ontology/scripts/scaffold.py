#!/usr/bin/env python3
"""Lay out a new ontology project for the Dromologue method.

Usage: python scaffold.py --name NAME --namespace NS --design N PROJECT

NAME is a short lower-case name, NS the ontology's namespace (an https address ending in # or /), and N one of the
five designs (1 vocabulary only, 2 model in colour, 3 model with rules, 4 start from a compound component, 5 extend
a core ontology). PROJECT is the folder to create; it must not exist or must be empty.

The project holds no data: every file is a template for the person to fill in their own repository.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DESIGNS = {
    1: "Vocabulary only",
    2: "Model in colour",
    3: "Model with rules",
    4: "Start from a compound component",
    5: "Extend a core ontology",
}
TASKS = ["Specify", "Elicit", "Map in colour", "Reuse", "Build", "Test", "Release"]
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

HEADER = """@prefix {prefix}:  <{ns}> .
@prefix dro:     <https://ontology.dromologue.ai/scheme/> .
@prefix dmo:     <https://ontology.dromologue.ai/method#> .
@prefix so:      <https://skill-ontology.ai/ns#> .
@prefix owl:     <http://www.w3.org/2002/07/owl#> .
@prefix rdfs:    <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos:    <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix sh:      <http://www.w3.org/ns/shacl#> .
@prefix xsd:     <http://www.w3.org/2001/XMLSchema#> .

<{ns}> a owl:Ontology ;
    rdfs:label "{title}"@en ;
    rdfs:comment "TO DO: one sentence on what this ontology describes."@en ;
    owl:versionInfo "0.1.0" .

# Concepts (SKOS). Place each under a Dromologue top-level concept with skos:broader.
{prefix}:Taxonomy a skos:ConceptScheme ; skos:prefLabel "{title} taxonomy"@en .
"""

CLASSES = """
# Classes and properties (OWL). Give each class dcterms:subject (its concept) and dmo:archetype (its colour).
"""

CONTEXTS = """
# Bounded contexts (Skill-O so:Context). Each names the Operating Model concepts it serves and the terms it includes.
"""

SHAPES = """
# Rules (SHACL Core). One sh:NodeShape per record that must be checked.
"""

COMPOUND = """
# Starting point from the domain-neutral component: rename, delete or extend each term.
{prefix}:Party a owl:Class ; rdfs:label "Party"@en ; rdfs:comment "TO DO: the person or organisation."@en ;
    dmo:archetype dmo:Thing .
{prefix}:Participant a owl:Class ; rdfs:label "Participant"@en ; rdfs:comment "TO DO: the role a party plays."@en ;
    dmo:archetype dmo:Role .
{prefix}:Event a owl:Class ; rdfs:label "Event"@en ; rdfs:comment "TO DO: the moment or interval to track."@en ;
    dmo:archetype dmo:MomentInterval .
{prefix}:EventDetail a owl:Class ; rdfs:label "Event detail"@en ; rdfs:comment "TO DO: a line item of the event."@en ;
    dmo:archetype dmo:MomentInterval .
{prefix}:Kind a owl:Class ; rdfs:label "Kind"@en ; rdfs:comment "TO DO: the description shared by many things."@en ;
    dmo:archetype dmo:Description .
{prefix}:playedBy a owl:ObjectProperty ; rdfs:domain {prefix}:Participant ; rdfs:range {prefix}:Party .
{prefix}:participant a owl:ObjectProperty ; rdfs:domain {prefix}:Event ; rdfs:range {prefix}:Participant .
{prefix}:detail a owl:ObjectProperty ; rdfs:domain {prefix}:Event ; rdfs:range {prefix}:EventDetail .
{prefix}:describedBy a owl:ObjectProperty ; rdfs:range {prefix}:Kind .
"""


def files(name: str, ns: str, design: int) -> dict[str, str]:
    title = name.replace("-", " ").capitalize()
    prefix = re.sub(r"[^a-z]", "", name)[:6] or "ex"
    onto = HEADER.format(prefix=prefix, ns=ns, title=title)
    if design != 1:
        onto += CLASSES + (COMPOUND.format(prefix=prefix) if design == 4 else "") + CONTEXTS + SHAPES
    spec = Path(__file__).resolve().parent.parent / "references" / "spec-template.md"
    folder = f"specs/001-{name}"
    out = {
        f"{folder}/spec.md": spec.read_text(encoding="utf-8").replace("NNN NAME", f"001 {title}"),
        f"{folder}/plan.md": f"# 001 Plan\n\nDesign {design}: {DESIGNS[design]}.\n\nTO DO: why this design, and the outside vocabularies reused.\n",
        f"{folder}/tasks.md": "# 001 Tasks\n\n" + "".join(f"- [ ] T{i} {t}\n" for i, t in enumerate(TASKS, 1)),
        f"{folder}/glossary.md": "# Glossary\n\n| Term | Meaning, in their words | Example | Where it came from |\n|---|---|---|---|\n",
        f"{folder}/colour-map.md": "# Colour map\n\n## Moment-intervals (pink)\n\n## Roles (yellow)\n\n## Descriptions (blue)\n\n## Parties, places and things (green)\n\n## Links\n",
        "ontology/ontology.ttl": onto,
        "ontology/imports/README.md": "Outside vocabularies the ontology uses, carried whole or in part.\n",
        "ontology/examples/valid/README.md": "Made-up records that must conform. Use example.org names only.\n",
        "ontology/examples/invalid/README.md": "Made-up records that must fail, one planted fault each.\n",
        "tests/competency/README.md": "One SPARQL query per competency question, each with a line \"# expect: ...\".\n",
        "changes/README.md": "One change record per change, numbered, in the same commit as the change.\n",
    }
    if design == 1:
        out["ontology/examples/valid/README.md"] = "Design 1 has no shapes, so no examples are needed.\n"
        out["ontology/examples/invalid/README.md"] = out["ontology/examples/valid/README.md"]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--design", type=int, choices=sorted(DESIGNS), default=2)
    parser.add_argument("project", type=Path)
    args = parser.parse_args(argv)
    if not NAME.match(args.name):
        parser.error("the name is lower-case letters, digits and single hyphens")
    if not re.match(r"^https?://[^\s#]+[#/]$", args.namespace):
        parser.error("the namespace is an http or https address ending in # or /")
    if args.design == 5:
        print("Design 5 extends an ontology that already exists: use the extend-an-ontology skill instead.")
        return 2
    if args.project.exists() and any(args.project.iterdir()):
        parser.error(f"{args.project} is not empty; nothing was written")
    for path, text in files(args.name, args.namespace, args.design).items():
        target = args.project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    print(f"Laid out {args.project} for design {args.design}, {DESIGNS[args.design]}. Start with task 1, Specify.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
