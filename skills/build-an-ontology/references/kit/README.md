# The builder kit

The files the build-an-ontology skill and ProntoView's builder share. Their
home is this folder; ProntoView holds a copy whose digests a test compares with
this one.

- `archetypes.ttl`: the archetype ontology, `https://dromologue.ai/ns/archetypes`, with the four archetypes as a SKOS concept scheme, their colours, usual attributes and links, the lifecycle statuses, the plug-in point annotations and `arc:inGroup`, which tags a class with the concept it falls into: a grouping that is not an archetype, and its place in the ontology's taxonomy.
- `archetype-shapes.ttl`: each archetype's usual rules as SHACL shapes that target nothing; an ontology attaches them to its classes at warning severity.
- `meta-shapes.ttl`: the rules every ontology the builder writes must meet: a header with a label, a version and a licence; every class with a definition and at most one archetype, since the archetypes are offered, never required; every grouping a SKOS concept, never a class; every class given a place in the taxonomy, as a warning; every property labelled.
- `review.ttl`: the marks a draft carries while a person reviews it, and the mark of a record broken on purpose.
- `open-terms.json`: the open vocabulary terms offered for each archetype, and how to reuse each.
- `classify.json`: the questions that tell a concept from a class and give a class its archetype, asked of each entry of a hierarchy a team already has, with cue words for a first proposal.
- `queries.yaml`: the book's archetypal interactions as SPARQL questions, with the answers expected on the example.
- `example-ontology.ttl`, `example-shapes.ttl`, `example-data.ttl`: a fictional tool library that uses every archetype and every usual link once.

## Credit

Modelling in colour is the work of Peter Coad, Eric Lefebvre and Jeff De Luca:
*Java Modeling in Color with UML: Enterprise Components and Process*, Prentice
Hall, 1999, ISBN 978-0-13-011510-2. Chapter 1, "Archetypes, Color, and the
Domain-Neutral Component", gives the four archetypes, their colours,
attributes, links, methods and plug-in points that these files restate in OWL
and SHACL. Any error in the restatement is Dromologue's.

The files are under CC BY 4.0, like every Dromologue skill.
