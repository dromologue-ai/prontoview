# Composing sources

Most organisations arrive with something already: an industry ontology (such as FIBO in finance), a published data model (such as BIAN in banking), a standard vocabulary, or an ontology of their own from earlier work. The method lets any number of these co-exist with each other and with the organisation's new terms. The Dromologue concepts are what make that possible: every term, whichever source it comes from, sits under one or more of them, so a question asked in Dromologue terms reaches all of them at once.

FIBO and BIAN are only examples. The steps are the same for any source.

## The rules

1. **Declare every source.** Each source is a `dmo:Source` in `ontology/sources.ttl`, with its kind (`dmo:OntologySource` or `dmo:DataModelSource`), every namespace its terms use (`dmo:namespace`), the Dromologue concepts it sits under (`dmo:placedUnder`), the version used (`dmo:sourceVersion`), its licence (`dcterms:license`) and where it came from (`dcterms:source`).
2. **Keep it whole.** Put the source, exactly as published, in `ontology/imports/NAME/` (or `ontology/imports/NAME.ttl`), and import it from `ontology.ttl` with `owl:imports`. Never edit it, never copy parts of it into the project's files, and never add a rule (SHACL) to one of its classes. A newer version replaces the folder as a whole.
3. **One namespace each.** No two sources share a namespace, and no source shares one with the project. The organisation's new terms always go in its own namespace.
4. **Place it.** Every source sits under Organisation, because it is something the organisation integrates, and under any other concept its subject matter belongs to: an industry ontology's contracts under Obligations, a banking data model's service domains under Processes. Where one of its classes belongs more precisely, say so with `dcterms:subject` on that class, in `ontology/alignments.ttl`. Polyhierarchy is allowed.
5. **Line terms up, never merge them.** Where two sources, or a source and the project, describe the same thing, record it in `ontology/alignments.ttl`: `owl:equivalentClass` or `owl:equivalentProperty` only where the meaning is the same in every case, `rdfs:subClassOf` from the project's term to a source's broader one, and `dmo:closeMatch` where they are close but not the same, such as a record in a banking system and the legal contract it stands for. Give a source's class its colour with `dmo:archetype` there too. Nothing else may be said about a source's terms.
6. **Use, then extend.** Use a source's term wherever it fits. Where the organisation needs something narrower or new, declare it in the project's namespace and link it to the source's term.

## Ontologies and data models

An **ontology** source (RDF, RDFS, OWL or SKOS) is imported as published.

A **data model** source (a logical data model, a message or API model, a database schema) is not an ontology. Describe its entities as classes and its attributes as properties in the model's own namespace, using the model's own names and definitions and adding nothing, and keep that description in `ontology/imports/NAME.ttl` as if it were the source. Describe only the parts the organisation uses. Its data is reached with the map-an-ontology-to-data skill.

## The Operators core

Every project also brings in the Dromologue Operators core, [operators.ttl](operators.ttl), as `ontology/imports/operators.ttl`. It is shared, not a source to declare. It describes who may act and how they are held to account, the same way in every project:

| Class | Archetype | What it records |
|---|---|---|
| `dop:Operator`, with `dop:Person`, `dop:Team`, `dop:System` and `dop:AIAgent` | Party, place or thing | Anyone or anything that can act |
| `dop:Identity` | Party, place or thing | The identifier an operator is known by and who issued it. Never a secret |
| `dop:Mandate` | Moment-interval | A grant of authority: to whom, by whom, for which bounded context, under which ODRL policy, from when, and the obligation it derives from |
| `dop:Approval` | Moment-interval | A request by one operator and the decision on it by another |
| `dop:AuditRecord` | Moment-interval | One action an operator took or tried to take, and its outcome |

Its rules: an AI agent has exactly one identity and is accountable to a person or team; a mandate names the policy it grants and is never granted by the operator who holds it; an approval is never decided by the operator who asked for it; every audit record names its actor, time, action and outcome. The role an agent skill acts as (its `access-role`) is the role an operator takes with `dop:actsAs`.

## A typical composition

A bank might combine the Dromologue concepts, FIBO for contracts and parties, BIAN for its service landscape and business objects, the Operators core for its agents, and its own terms for what is particular to it:

| Source | Kind | Placed under |
|---|---|---|
| Dromologue scheme | Shared | (the top) |
| FIBO | Ontology | Organisation; contracts also under Obligations |
| BIAN | Data model | Organisation and Processes |
| Operators core | Shared | Operators |
| The bank's own terms | The project | Wherever each concept belongs |

`examples/lending` in the method's repository shows this with small, invented stand-ins.
