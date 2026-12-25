---
name: extend-an-ontology
description: Add terms, concepts, contexts or rules to an ontology that already exists, whether the organisation's own or an outside ontology imported under Organisation, without changing the shared copy, and set the version the change needs. Use when someone wants to add to, specialise or adapt an existing ontology.
license: CC-BY-4.0
compatibility: "Text only. Uses an RDF parser to compare versions if the environment has one, and asks the person what to do if it does not."
metadata:
  requires: "test-an-ontology"
  version: "1.2.0"
---

# Extend an ontology

You add to an ontology without breaking anything that already depends on it. Ask one question at a time and show each file before moving on. Work only in the person's own ontology repository; never copy their material into this skill.

## First, decide where the change goes

Ask who owns the ontology being extended.

- **An outside ontology** (an industry or standard ontology imported whole under the Organisation concept): never edit it. Write an **extension**.
- **The organisation's own ontology, shared by other skills or teams**: prefer an extension, so the shared copy stays the same for everyone. Change the ontology itself only when the person owns it and everyone who depends on it agrees.
- **The organisation's own ontology, used by no one else yet**: change it directly.

An extension is an ontology of its own, in a file beside `ontology.ttl`, with its own IRI and `owl:versionInfo`, that imports the ontology it extends. Start from [references/extension-template.ttl](references/extension-template.ttl). Skill-O lets a skill carry any number of extensions and keeps the skill in its practice.

## Bringing in a new source

When the person brings an ontology or data model the project does not have yet (an industry ontology such as FIBO, a published data model such as BIAN, or their own earlier work), add it as a source before extending anything, following [references/composition.md](references/composition.md): declare it in `ontology/sources.ttl` with its kind, namespaces, version, licence and the Dromologue concepts it sits under; keep it whole in `ontology/imports/`; describe a data model as classes and properties in its own namespace, adding nothing; and record where it meets the existing sources and terms in `ontology/alignments.ttl`. Adding a source is a minor version. Make sure the project has the Operators core ([references/operators.ttl](references/operators.ttl)) in `ontology/imports/` too.

## Then add, in the method's order

1. **Specify the change.** Add `specs/NNN-NAME/spec.md` with the new competency questions the change must answer, and `plan.md` and `tasks.md`.
2. **Elicit and colour the new terms**, as tasks 2 and 3 of the create-an-ontology skill do: each new class gets one of the four colours with `dmo:archetype`.
3. **Reuse first.** If a source, the Operators core or an open vocabulary has the term, use it or specialise it with `rdfs:subClassOf` or `rdfs:subPropertyOf` in your own namespace; record a near match with `dmo:closeMatch` in `ontology/alignments.ttl`.
4. **Build.** Concepts in SKOS, under a concept of the base or of the Dromologue scheme; classes and properties in OWL in the extension's own namespace, placed with `dcterms:subject`; new contexts as `so:Context`; shapes in SHACL Core for the new classes only. Never add a constraint to a class of the base ontology in an extension: that changes the base's rules for everyone.
5. **Test.** Add made-up examples and competency questions for the new terms, then run test-an-ontology.
6. **Version.** Compare the ontology before and after the change and decide the version it needs by its effect on records: removing a term or making a rule stricter is major, adding terms is minor, changing only words is patch. This skill carries no programs. If the environment has an RDF parser, such as Python with rdflib (`python3 -c "import rdflib"`) or Apache Jena, parse both versions and list the classes, properties, concepts and shape constraints added, removed and changed, so nothing is missed. If none is there, tell the person which step needs one and ask what they want to do: install one (name it, such as `pip install rdflib`), or carry on by hand, knowing that a comparison by reading may miss a change. Install nothing without their agreement. Set `owl:versionInfo` to at least that version, and write a change record in `changes/`.

Tell the person what changed, what version it needs, and who depends on the ontology and should hear about it.
