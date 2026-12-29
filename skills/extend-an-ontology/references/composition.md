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
| `dop:AuditRecord` | Moment-interval | One action an operator took or tried to take, the operator it was taken for, whom or what it concerned, and its outcome: permitted, denied or answered in part |
| `dop:Dataset` | Party, place or thing | A table, file or other set of records kept row by row, which a policy opens in whole or in part |
| `dop:RowRule` | Description | Which rows a permission reaches, one of six |

Its rules: an AI agent has exactly one identity and is accountable to a person or team; a mandate names the policy it grants and is never granted by the operator who holds it; an approval is never decided by the operator who asked for it; every audit record names its actor, time, action and outcome. Five more rules follow. The first four bear only on a project that uses what they are about; the last bears on every project:

- **A permission on a dataset says how far it reaches.** Declare the table or file a `dop:Dataset`. The permission targets an `odrl:AssetCollection` whose `odrl:source` is the dataset, with exactly one row rule, and names each field it holds back by the property the field is mapped to:

  ```turtle
  odrl:permission [ odrl:assignee ex:Clerk ; odrl:action odrl:read ;
      odrl:target [ a odrl:AssetCollection ; odrl:source ex:MembersTable ;
          odrl:refinement [ odrl:leftOperand dop:rows ; odrl:operator odrl:eq ; odrl:rightOperand dop:AreaRows ] ;
          dop:withholds ex:dateOfBirth ] ] .
  ```

  The six row rules are `dop:EveryRow`, `dop:OwnRow` (the subject's own row), `dop:ListedRows` (rows on a list), `dop:AssignedRows` (rows assigned to the asker), `dop:AreaRows` (rows of the asker's area) and `dop:NoRow`. Use no rule of your own. Which column decides each is stated in the mapping.
- **A team that holds a mandate has a member.** Join an operator to a team with `org:memberOf`, from the W3C Organization ontology. A team with a mandate and no member is a warning.
- **An answer in part says what was left out.** An audit record whose outcome is `dop:AnsweredInPart` carries `dop:leftOut`, in words a reader can be shown, and may name each field with `dop:withholds`.
- **Never more than the person.** An audit record may name the operator its actor acted for (`dop:actedFor`) and the person or thing the action concerned (`dop:concerned`). Where it names an operator acted for and the action was not denied, the mandate it names with `dop:underMandate` permits a policy that the operator acted for is also granted, by their own mandate or their team's. Grant an agent that acts for people the policy those people hold, and no other.
- **Every term has one meaning and one owner.** Every concept, class and property the project owns has one definition and one accountable owner. A term's definition is its `skos:definition` or, for a class or property that has none, its `rdfs:comment`; it has one in each language and no more. Its owner is one person or team, named with `dop:accountableOwner` on the term or, for every term that names none, once on the `owl:Ontology` the term belongs to. Terms of a source are the source's and are not checked. Name the owner on the ontology first, so that no term is left without one, and name another on a term only where someone else answers for it.

A person or team the ontology itself names, such as the owner of a term, is declared an `owl:NamedIndividual` as well, so that a validator carries it over when it checks the examples. The role an agent skill acts as (its `access-role`) is the role an operator takes with `dop:actsAs`.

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
