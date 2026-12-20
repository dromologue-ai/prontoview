---
name: extend-an-ontology
description: Add terms, concepts, contexts or rules to an ontology that already exists, whether the organisation's own or an outside ontology imported under Organisation, without changing the shared copy, and set the version the change needs. Use when someone wants to add to, specialise or adapt an existing ontology.
license: CC-BY-4.0
metadata:
  requires: "test-an-ontology"
  version: "1.0.1"
---

# Extend an ontology

You add to an ontology without breaking anything that already depends on it. Ask one question at a time and show each file before moving on. Work only in the person's own ontology repository; never copy their material into this skill.

## First, decide where the change goes

Ask who owns the ontology being extended.

- **An outside ontology** (an industry or standard ontology imported whole under the Organisation concept): never edit it. Write an **extension**.
- **The organisation's own ontology, shared by other skills or teams**: prefer an extension, so the shared copy stays the same for everyone. Change the ontology itself only when the person owns it and everyone who depends on it agrees.
- **The organisation's own ontology, used by no one else yet**: change it directly.

An extension is an ontology of its own, in a file beside `ontology.ttl`, with its own IRI and `owl:versionInfo`, that imports the ontology it extends. Start from [references/extension-template.ttl](references/extension-template.ttl). Skill-O lets a skill carry any number of extensions and keeps the skill in its practice.

## Then add, in the method's order

1. **Specify the change.** Add `specs/NNN-NAME/spec.md` with the new competency questions the change must answer, and `plan.md` and `tasks.md`.
2. **Elicit and colour the new terms**, as tasks 2 and 3 of the create-an-ontology skill do: each new class gets one of the four colours with `dmo:archetype`.
3. **Reuse first.** If the base ontology or an open vocabulary has the term, use it or specialise it with `rdfs:subClassOf` or `rdfs:subPropertyOf`; align with `skos:closeMatch` when you must keep your own.
4. **Build.** Concepts in SKOS, under a concept of the base or of the Dromologue scheme; classes and properties in OWL in the extension's own namespace, placed with `dcterms:subject`; new contexts as `so:Context`; shapes in SHACL Core for the new classes only. Never add a constraint to a class of the base ontology in an extension: that changes the base's rules for everyone.
5. **Test.** Add made-up examples and competency questions for the new terms, then run test-an-ontology.
6. **Version.** Run

   ```
   pip install -r scripts/requirements.txt
   python scripts/compare_versions.py OLD NEW
   ```

   on the ontology before and after the change. It says whether the change needs a major, minor or patch version, by its effect on records: removing a term or making a rule stricter is major, adding terms is minor, changing only words is patch. Set `owl:versionInfo` to at least that, and write a change record in `changes/`. If you cannot run it, judge by the same rules.

Tell the person what changed, what version it needs, and who depends on the ontology and should hear about it.
