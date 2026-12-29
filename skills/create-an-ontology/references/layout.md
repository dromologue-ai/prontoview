# The project layout

Create these in the person's own ontology repository. `NAME` is a short lower-case name; `NS` is the namespace, an address the organisation controls, ending in `#` or `/`.

```
specs/001-NAME/spec.md        purpose, users, boundaries, competency questions (references/spec-template.md)
specs/001-NAME/plan.md        the design chosen and why, the outside vocabularies reused
specs/001-NAME/tasks.md       the seven tasks as a checklist
specs/001-NAME/glossary.md    the terms gathered in task 2
specs/001-NAME/colour-map.md  the colour map from task 3
ontology/ontology.ttl         concepts (SKOS), classes and properties (OWL), contexts (Skill-O), shapes (SHACL)
ontology/sources.ttl          each outside ontology and data model brought in, and where it sits (references/composition.md)
ontology/alignments.ttl       where sources and the project's own terms meet
ontology/policy.ttl           access policy (ODRL 2.2), added when an agent skill is made
ontology/imports/             each source, kept whole, and operators.ttl, the Operators core
ontology/examples/valid/      made-up records that must conform
ontology/examples/invalid/    made-up records that must fail, one fault each
tests/competency/             one SPARQL query per competency question, with an "# expect:" line
mappings/                     RML mappings to data sources (skill map-an-ontology-to-data)
skills/                       agent skills made from the ontology (skill create-an-agent-skill)
changes/                      one change record per change
```

`ontology/ontology.ttl` starts with an `owl:Ontology` header carrying the namespace as its IRI, a label, a comment, `owl:versionInfo "0.1.0"`, a `dop:accountableOwner` naming the person or team who answers for what its terms mean, and an `owl:imports` for the Operators core and for each source, then a `skos:ConceptScheme` for the organisation's own taxonomy. `ontology/imports/operators.ttl` is a copy of [operators.ttl](operators.ttl), and is in every project.
