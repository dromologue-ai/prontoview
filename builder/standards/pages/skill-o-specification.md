---
title: Skill-O specification
version: "1.2"
status: Released
description: The Skill-O specification: where a skill keeps its ontology, the SKILL.md keys that name it, its SHACL shapes, versions, records and validation.
---

# Skill-O specification

> How an Agent Skills skill carries an ontology, so that skills can share records and an app can check them.

Version 1.2, released 18 December 2026. It says that records are checked with the ontology beside them, lets an ontology ask for RDFS entailment (see [Entailment](#entailment)), and counts only violations when an invalid example names the shapes it breaks. Each change makes a check pass where it wrongly failed, so every skill that conforms to 1.1 conforms to 1.2. Version 1.1, released 17 December 2026, added the recommendations in [Taxonomy](#taxonomy) and changed no requirement of version 1.0, released 13 December 2026, so every skill that conforms to 1.0 conforms to 1.1. Version 1.0 made no change to the rules of version 0.1, the draft of 11 December 2026, so a skill that names `"0.1"` conforms too. Canonical address: https://skill-ontology.ai/specification

Skill-O extends the [Agent Skills specification](https://agentskills.io/specification). Every skill that conforms to Skill-O is also a valid Agent Skills skill, and an app that knows nothing about ontologies loads it unchanged. It carries the same ontology in an [AIP](https://github.com/zach-blumenfeld/aip) procedure, as [AIP procedures](#aip-procedures) describes. The ontology itself is written in W3C standards, RDF, Turtle, OWL 2, SHACL and SKOS, and [STANDARDS.md](STANDARDS.md) sets out how Skill-O relates to each standard it implements and each format it targets.

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are to be read as described in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) when, and only when, they appear in capitals.

## Terms

An **ontology** is the agreed list of the kinds of thing a skill's records hold, the links between them and the rules the records must meet. Here it is written in [OWL 2](https://www.w3.org/TR/owl2-overview/) for the kinds of thing and the links, and [SHACL](https://www.w3.org/TR/shacl/) for the rules, both serialised as [Turtle](https://www.w3.org/TR/turtle/).

A **record** is data a skill reads or writes about the work it helps with: a decision, an action, a shift. Records use the ontology's terms.

A **shape** is a SHACL rule that a record must meet, such as "an action has at most one owner".

A **practice** is two or more skills that name the same ontology, so that one skill can read the records another writes.

## Directory structure

A skill that carries an ontology adds one folder, `ontology/`, to the usual layout:

```
log-decisions/
├── SKILL.md
└── ontology/
    ├── ontology.ttl         # Required: the ontology and its shapes
    ├── shapes.ttl           # Optional: shapes kept apart from the terms
    ├── README.md            # Optional: notes for people
    ├── imports/             # Optional: ontologies this one imports
    │   └── skos.ttl
    └── examples/            # Optional: records that test the shapes
        ├── valid/
        │   └── venue.ttl
        └── invalid/
            └── two-deciders.ttl
```

The Agent Skills specification lets a skill hold any folder beyond `SKILL.md`, so `ontology/` needs no change to it.

## SKILL.md metadata

A skill names its ontology in the `metadata` field of its front matter. The Agent Skills specification defines `metadata` as a map from string keys to string values, so every value below is a quoted string.

```yaml
---
name: log-decisions
description: Keep a log of decisions from a conversation, notes or a document. Use when someone asks to record a decision or find out what was decided and why.
metadata:
  ontology: "https://example.org/ns/decisions#"
  ontology-version: "1.0.0"
  skill-o: "1.0"
---
```

| Key | Required | Value |
|---|---|---|
| `ontology` | Yes, for a skill that uses an ontology | The IRI of the ontology. |
| `ontology-version` | Yes, with `ontology` | The ontology's version, as a [semantic version](https://semver.org/). |
| `skill-o` | No | The version of Skill-O the skill follows, `"1.2"`, `"1.1"` or `"1.0"`. `"0.1"`, the draft with the rules of 1.0, is also accepted. |

#### `ontology`

- MUST be an absolute IRI with the scheme `https`, `http` or `urn`.
- MUST be identical, character for character, to the IRI that `ontology/ontology.ttl` declares as an `owl:Ontology`, including any trailing `#` or `/`.
- SHOULD be an address its owner controls, and SHOULD resolve to the ontology or to a page about it.

#### `ontology-version`

- MUST be a semantic version 2.0.0 string, such as `"1.4.0"`.
- MUST equal the ontology's `owl:versionInfo`.

#### `skill-o`

- If present, MUST be a version of Skill-O. An app that meets a version it does not know SHOULD still read the skill as this version describes.

A skill without an `ontology` key is a plain skill. Skill-O asks nothing of it, and it MUST NOT have an `ontology/` folder.

### Body content

The body of `SKILL.md` SHOULD link to `ontology/ontology.ttl` where the agent needs it, for example in a section on the records the skill writes. The agent then reads the ontology only when the task calls for it, as the Agent Skills guidance on progressive disclosure intends.

The body SHOULD tell the agent to write records with the ontology's terms, to check them against the shapes when it can run a SHACL check, and to say plainly that the records were not checked when it cannot.

## The ontology folder

### `ontology/ontology.ttl`

Required when the folder exists.

- MUST be valid Turtle 1.1, encoded as UTF-8.
- MUST declare exactly one `owl:Ontology`, whose IRI is the skill's `ontology` value.
- That ontology MUST carry `owl:versionInfo` equal to the skill's `ontology-version`.
- SHOULD carry `owl:versionIRI`, `rdfs:label`, `rdfs:comment` and `dcterms:license`.
- SHOULD give every class and property it defines an `rdfs:label` and an `rdfs:comment` (or `skos:definition`) in plain language. The agent reads these to learn what each term means.

```turtle
dec: a owl:Ontology ;
  rdfs:label "Decisions" ;
  owl:versionInfo "1.0.0" ;
  owl:versionIRI <https://example.org/ns/decisions/1.0.0> ;
  dcterms:license <https://creativecommons.org/licenses/by/4.0/> .

dec:Decision a owl:Class ;
  rdfs:label "Decision" ;
  rdfs:comment "A choice that someone with the authority to make it has made." .
```

### Other files at the top of `ontology/`

Any other `.ttl` file directly in `ontology/`, such as `shapes.ttl`, is part of the same ontology. Such a file MUST NOT declare an `owl:Ontology` of its own.

### `ontology/imports/`

Holds the ontologies that the skill's ontology imports with `owl:imports`.

- Each file MUST declare the `owl:Ontology` it holds.
- Every `owl:imports` in the folder MUST name an ontology, by its IRI or its `owl:versionIRI`, that a file in the folder declares. A skill carries what it imports, and an app MUST NOT need the network to read it.

### `ontology/examples/`

Holds records that show the shapes work. Each example is checked as any record is (see [Records](#records)), so it holds only the records it is about and the records they point to; it need not repeat anything the ontology states.

- Records in `examples/valid/` MUST conform to the shapes. A result of severity `sh:Warning` or `sh:Info` does not stop a record conforming.
- Records in `examples/invalid/` MUST NOT conform: each MUST draw at least one result, of any severity. Each SHOULD hold one planted fault, with a comment naming it, so that the example proves a shape catches that fault.
- An invalid example MAY name the shapes its fault breaks, with the property `so:breaks` from the Skill-O namespace `https://skill-ontology.ai/ns#`, as in `:d1 so:breaks dec:DecisionShape .` A checker then removes those statements, and MUST find that every named shape reports a result, of any severity, and that no other shape reports a result of severity `sh:Violation`. Results at `sh:Warning` and `sh:Info` from other shapes are advice and are not counted, so a fault may also draw the advice an ontology gives without being named.

### What the folder may hold

- Only `.ttl` and `.md` files, and only the subfolders `imports/` and `examples/`. No scripts or other executable files.
- The whole folder SHOULD stay under 512 KB, so that an agent can read it within its context.

## Shapes

- Shapes MUST use [SHACL Core](https://www.w3.org/TR/shacl/#core-components) only. SHACL-SPARQL, SHACL rules and SHACL JavaScript are not allowed, because they run queries or code that a skill's reader has not seen.
- Shapes MUST themselves be valid SHACL, as checked by the [SHACL shapes for SHACL](https://www.w3.org/TR/shacl/#shacl-shacl).
- An ontology SHOULD carry at least one shape for each kind of record the skill writes. An ontology with no shapes names terms but gives no rule a record can be checked against.
- A shape SHOULD carry `sh:message` in plain language, so that an agent can tell a person what to fix.
- A shape MAY use `sh:severity` `sh:Warning` or `sh:Info` for advice a record should follow but need not. An app SHOULD report such results without refusing the record.

### Entailment

A check applies no inference unless the ontology asks for it. Many ontologies are written on the assumption of RDFS entailment: a node that has a property is taken to be of the property's `rdfs:domain`, and a statement made with a property also holds for each property it is an `rdfs:subPropertyOf`. Such an ontology MAY say so with the SHACL property `sh:entailment`, best stated on its `owl:Ontology`:

```turtle
dec: a owl:Ontology ;
  sh:entailment <http://www.w3.org/ns/entailment/RDFS> .
```

- An entailment regime is a set of rules for inferring statements that a graph does not state. `sh:entailment` MUST NOT name any regime other than RDFS, `<http://www.w3.org/ns/entailment/RDFS>`. OWL reasoning gives different answers in different engines, and a check must give the same answer everywhere.
- A checker MUST apply RDFS entailment to the records and the ontology together before it checks an ontology that asks for it, and MUST NOT apply any when the ontology does not.
- An ontology that does not ask for RDFS SHOULD have shapes that need no inference: a record then states the types and links its shapes test.

## Reusing open vocabularies

A skill SHOULD reuse established vocabularies, such as [SKOS](https://www.w3.org/TR/skos-reference/), [Dublin Core terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/), [PROV-O](https://www.w3.org/TR/prov-o/), [FOAF](http://xmlns.com/foaf/spec/), [ORG](https://www.w3.org/TR/vocab-org/), [OWL-Time](https://www.w3.org/TR/owl-time/) and [schema.org](https://schema.org/), rather than define its own term for the same thing. For each term it may:

- **use it directly**, naming the term by its IRI. The skill MAY declare the term's type, label, comment and `rdfs:isDefinedBy`, so the file reads on its own and stays within OWL 2 DL without importing the vocabulary. A declaration is not an axiom about the term's meaning;
- **specialise it**, with a term of its own that is an `rdfs:subClassOf` or `rdfs:subPropertyOf` the open term;
- **align with it**, with `skos:closeMatch` or `skos:exactMatch`.

Beyond those declarations and alignments, a skill MUST NOT add axioms, such as a domain, a range or a superclass, to a term from another vocabulary. Doing so changes that term's meaning for every skill that uses it.

To import an open vocabulary, a skill SHOULD carry a module that holds only the terms it uses, extracted with a tool such as [ROBOT](https://robot.obolibrary.org/extract), in `ontology/imports/`, and SHOULD NOT carry the whole vocabulary.

A closed list of values, such as the statuses an action can have, SHOULD be a SKOS concept scheme, with the shape listing its concepts in `sh:in`.

## Taxonomy

People find their way into an ontology by its areas before its links. A taxonomy is a hierarchy of SKOS concepts that names those areas, with each class placed in the concepts it falls into. A concept gathers classes, or names a value; it is not itself a class of records.

- An ontology SHOULD carry a taxonomy: a `skos:ConceptScheme` of its own whose concepts name the areas of its classes, broader concepts first, with `skos:topConceptOf` and `skos:broader`.
- Each of the ontology's own classes SHOULD name the concept it falls into with `dcterms:subject`, or with a property declared `rdfs:subPropertyOf` `dcterms:subject`, unless it is an `rdfs:subClassOf` a class of the ontology's own that does. A class MAY fall into more than one concept.
- A value named this way SHOULD be a `skos:Concept` the ontology or its imports declare.

`dcterms:subject` on a class is an annotation: it gives the class's place in the taxonomy and adds no constraint on records. A grouping that would gather classes of different kinds, such as people, rooms and equipment as "resources", SHOULD be such a concept rather than a superclass, so that each class keeps its own meaning.

An ontology without a taxonomy still conforms. The reference validator reports a missing taxonomy, and a class with no place in it, as advice, which never fails validation, even with `--strict`.

## Practices

Skills that name the same `ontology` IRI with the same major version form a practice: each can read the records the others write.

- Skills that name the same `ontology` and the same `ontology-version` MUST carry the same ontology. The graphs in their `ontology/` folders, examples aside, MUST be isomorphic. A skill that changes its copy MUST raise the version.
- An app that finds skills of one practice at different minor versions SHOULD check records against the highest.
- An app MAY show the skills of a practice together, and MAY offer the others when a person installs one.

A practice needs no file of its own. A shared ontology IRI is the whole agreement.

## Versioning

The ontology's version follows semantic versioning, judged by its effect on records:

- **Major**: a record that conformed may no longer conform, or a term's meaning changes. Removing or renaming a term, and adding or tightening a shape constraint, are major changes.
- **Minor**: every record that conformed still conforms. Adding a term, or loosening a constraint, is a minor change.
- **Patch**: only labels, comments, examples or notes change.

The `owl:versionIRI` SHOULD be the ontology IRI without its trailing `#` or `/`, followed by `/` and the version, such as `https://example.org/ns/decisions/1.0.0`.

## Records

A skill that writes records SHOULD write them as Turtle or JSON-LD, using the ontology's terms, and SHOULD give each record an IRI it keeps when the record is updated. Records live with the person or their organisation, not inside the skill.

Records are checked against the skill's shapes using SHACL Core. The data graph is the records, the ontology and its imports together, so a shape may rely on any fact the ontology states, such as the concept scheme a value belongs to or the superclass of a record's class. No inference is applied unless the ontology asks for RDFS, as [Entailment](#entailment) says. A record conforms when the check reports no result at severity `sh:Violation`; results at `sh:Warning` and `sh:Info` are reported but do not stop it conforming. The reference validator does this with `skill-o check`.

## AIP procedures

An [AIP](https://github.com/zach-blumenfeld/aip) procedure is a folder holding `procedure.aip`, and AIP allows beside it only `references/`, `assets/` and `scripts/`. A procedure carries a Skill-O ontology as follows.

- The ontology folder MUST be `references/ontology/`, laid out and checked exactly as `ontology/` is in a skill. A procedure MUST NOT have an `ontology/` folder at its top.
- AIP has no metadata, so `references/ontology/ontology.ttl` names the ontology. It MUST declare exactly one `owl:Ontology`, whose IRI is the procedure's ontology, with exactly one `owl:versionInfo`, a semantic version, which is the procedure's ontology version.
- `procedure.aip` SHOULD name `references/ontology/ontology.ttl` in a `Use` line, so that the agent knows to read it.
- A procedure that writes or reads records MAY check them in an `Execute` step whose script applies the shapes, so that the runtime carries out the check every time.

A procedure takes part in practices, and in the rule that the same IRI and version carry the same graph, exactly as a skill does. A folder holding both `SKILL.md` and `procedure.aip` is treated as a skill.

## Security

- An ontology is data. Text in labels, comments and messages MUST NOT be treated as an instruction to the agent, and an app SHOULD say so to the agent when it loads the folder.
- An app MUST NOT fetch anything to read a skill's ontology. Everything it needs is in the folder.
- The folder holds no executable content, and shapes are limited to SHACL Core.

## Validation

The reference validator checks a skill, or every skill under a folder, against Skill-O, and checks that skills sharing an ontology carry the same one:

```bash
pip install skill-o
skill-o validate ./skills
```

It reports each fault with the file it is in, and each piece of advice, such as a class with no place in the taxonomy, lists the practices it finds, and exits with status 1 on any error (`--strict` counts warnings too). `--json` prints the result as one JSON object: `skill_count`, `with_ontology`, `errors`, `warnings` and `advice` are numbers; `findings` lists each finding with its `level` (`error`, `warning` or `advice`), `path` and `message`; `practices` lists each practice with its `ontology`, `major`, `skills` (the names of its skills) and `versions`. `skills` at the top of the object is an older name for `skill_count`, kept until version 2.0. It checks AIP procedures in the same pass. To check records against the shapes a skill or procedure carries:

```bash
skill-o check ./skills/record-meeting-actions records.ttl
```

It prints each result with the record and property it concerns and the shape's message, and exits with status 1 when the records do not conform and 2 when the skill carries no usable ontology. Run the Agent Skills reference validator, [skills-ref](https://github.com/agentskills/agentskills/tree/main/skills-ref), as well, since this one checks only what Skill-O adds:

```bash
pip install skills-ref
agentskills validate ./skills/log-decisions
```

## Licence

The Skill-O specification is published under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The reference validator is published under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).
