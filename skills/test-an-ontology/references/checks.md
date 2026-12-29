# The checks, for reading by hand

Work through these checks with the tools the environment has, and by reading where it has none. Work through the project in this order and note each finding as error, warning or advice, exactly as the checker would.

## 1. Parse

Every `.ttl` file under `ontology/` must be valid Turtle. An error names the file and line.

## 2. SKOS integrity (error)

For each `skos:Concept`: at most one `skos:prefLabel` per language tag; the preferred label is not repeated as an `skos:altLabel` or `skos:hiddenLabel`; it is not `skos:related` to anything above or below it in `skos:broader`; it is not also typed `owl:Class` or `rdfs:Class`.

## 3. Layering (error)

No `rdfs:subClassOf` points at a concept. Classes are placed in concepts with `dcterms:subject`.

## 4. The Dromologue scheme (error)

Each concept in the project's own namespace, except those in a scheme used for `so:classification`, has a `skos:broader` chain that ends in one of the twelve concepts of `references/dromologue.ttl`. The project must declare at least one concept.

## 5. Classes (error, warning)

For each `owl:Class` in the project's namespace: it, or a class above it, has `dcterms:subject` naming a concept that reaches the scheme (error if not); it has `dmo:archetype` naming `dmo:MomentInterval`, `dmo:Role`, `dmo:Description` or `dmo:Thing` (warning if missing, error if another value); it has `rdfs:label` and `rdfs:comment` (warning). Each `owl:Ontology` of the project has `owl:versionInfo` (error).

## 6. Shapes (error)

There is at least one `sh:NodeShape` (warning if none). There is at least one valid and one invalid example (error). Each valid example conforms to the shapes; each invalid example does not. A rule marked as a warning (`sh:severity sh:Warning`) that a valid example does not meet is a warning, reported once with the record it is about.

## 7. Made-up data (warning)

In every example: each IRI is the project's own, a shared vocabulary's, under a reserved host (`example.org`, `example.com`, `example.net`, `localhost`, or a `.example`, `.test`, `.invalid` or `.localhost` name) or `urn:example:`. No mailbox at an unreserved domain. No plain string holding nine or more digits laid out like a telephone number.

## 8. Competency questions (error)

There is at least one `tests/competency/*.rq`. Each has an expect line, runs, and gives the expected answer over the ontology, the scheme and the valid examples together.

## 9. Sources (error, warning)

Each `dmo:Source` in `ontology/sources.ttl` has `dmo:namespace` (error), a `dmo:sourceKind` of `dmo:OntologySource` or `dmo:DataModelSource` (error) and `dmo:placedUnder` naming a concept that reaches the scheme (error), and has `dmo:sourceVersion` and `dcterms:license` (warning). No two sources share or nest a namespace, and no source shares or nests one with the project (error). In the project's own files, a source's term is the subject only of `dcterms:subject`, `dmo:archetype`, `dmo:closeMatch`, `owl:equivalentClass`, `owl:equivalentProperty`, `rdfs:seeAlso` or a SKOS mapping property (error otherwise). Every class or property the project names in a shape, a context, a class axiom, an alignment or an example comes from the project's namespace, a declared source or a shared standard (error otherwise).

## 10. Operators core (warning, advice)

The project brings in `https://ontology.dromologue.ai/operators`, as `ontology/imports/operators.ttl` or by `owl:imports`. Missing it is a warning when the project has agent skills, advice otherwise.

What the project itself states, in every `ontology/*.ttl` file and import but not in the examples, keeps the rules of the Operators core the project carries (error, or warning where the rule is marked one). This is where a policy that names a dataset with no row rule, an owner who is not a person or team, and a team that holds a mandate with no member are found. Validate those files as data against the shapes in `ontology/imports/operators.ttl` alone. A validator that checks examples with the ontology beside them copies over only classes, properties and named individuals, so it does not do this by itself.

## 11. Agent skills (error, warning)

Each `skills/*/SKILL.md` passes `skill-o validate --strict`: read the Skill-O specification at https://skill-ontology.ai/specification if you are checking by hand.

## 12. Meaning and owner (error)

Every concept, class and property the project owns has one definition and one accountable owner. A term's definition is its `skos:definition` or, for a class or property that has none, its `rdfs:comment`; it has one in each language and no more. Its owner is one person or team, named with `dop:accountableOwner` on the term or, for every term that names none, once on the `owl:Ontology` the term belongs to. Terms of a source are the source's and are not checked. A term with no definition, with two in one language, with no owner or with two is an error.
