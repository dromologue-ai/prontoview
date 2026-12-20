# Where each component is defined

Each kind of component has exactly one home and one standard. Write it there and nowhere else.

| Component | Standard | File | Task |
|---|---|---|---|
| Specification, plan, tasks | Spec-driven Markdown | `specs/NNN-name/` | 1 |
| Glossary of terms | Markdown | `specs/NNN-name/glossary.md` | 2 |
| Colour map | Coad's archetypes | `specs/NNN-name/colour-map.md` | 3 |
| Concepts and taxonomy | SKOS | `ontology/ontology.ttl` | 5 |
| Classes and properties | OWL 2 DL, RDFS | `ontology/ontology.ttl` | 5 |
| A class's concept | `dcterms:subject` | `ontology/ontology.ttl` | 5 |
| A class's colour | `dmo:archetype` | `ontology/ontology.ttl` | 3, 5 |
| Bounded contexts | Skill-O `so:Context`, `so:includes` | `ontology/ontology.ttl` | 5 |
| Sensitivity of data | SKOS concepts named by `so:classification` | `ontology/ontology.ttl` | 5 |
| Rules a record must meet | SHACL Core | `ontology/ontology.ttl` | 5 |
| Access policy | ODRL 2.2 | `ontology/policy.ttl` | skill 6 |
| Outside vocabularies | as published | `ontology/imports/` | 4 |
| Example records | RDF in Turtle | `ontology/examples/` | 6 |
| Competency questions | SPARQL 1.1 | `tests/competency/*.rq` | 6 |
| Data mappings | RML, R2RML | `mappings/*.rml.ttl` | skill 5 |
| Version | Semantic Versioning, `owl:versionInfo` | `ontology/ontology.ttl` | 7 |
| Change record | Markdown | `changes/NNNN-title.md` | 7 |

Concepts are SKOS individuals and classes are OWL classes. A class joins a concept only through `dcterms:subject`; it is never `rdfs:subClassOf` a concept. That keeps the ontology inside OWL 2 DL.
