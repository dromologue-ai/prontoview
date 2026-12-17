# 047 Groupings that are not archetypes

Tier: small. 17 December 2026. Spec 009-ontology-builder-and-wizard (O-11 added). Kit 1.2.0. Released as 0.19.0.

## Scope

Makes true that classes of different archetypes can share a grouping without any class losing its one archetype. Modelling in colour gives every class exactly one archetype, and `arc:ClassFollowsOneArchetype` holds every `owl:Class` to that. Teams also use convenient aggregations, such as "resources" that gather a role, a place and a thing. Made a class, such a grouping has no honest archetype: the modeller either names a nominal one and switches its usual rules off, or breaks the check.

A grouping is now a SKOS concept, not a class, and each member class names it:

- `arc:inGroup`, an annotation property in the archetype ontology, whose value is the concept that groups a class with others. A class's subclasses share its grouping. The archetype ontology moves from 1.1.0 to 1.2.0, a minor version because a term is added, and the kit's version in `open-terms.json` moves with it.
- `arc:GroupIsAConcept`, a meta-shape: the value of `arc:inGroup` is a `skos:Concept`. Its message names the archetype, so the checker reports it under `archetypes`.
- A paragraph in the build-an-ontology skill, "Groupings are not archetypes": when a proposed thing would gather things of different archetypes, propose a concept in a scheme of the ontology's own and tag its members; a rule that needs any member of the grouping lists the member classes in `sh:or`.

The meta-shapes judge an ontology's own terms only, so the grouping concept is declared in the ontology that uses it.

Would be wrong if: a grouping held as a concept failed a check, a grouping made a class passed, or an ontology that does not use `arc:inGroup` were judged differently.

Builds on: changes 020, 021 and 034. Extends: `builder/kit/archetypes.ttl`, `builder/kit/meta-shapes.ttl`, `builder/kit/open-terms.json`, `builder/kit/README.md`, the same files under `skills/build-an-ontology/references/kit/`, `skills/build-an-ontology/SKILL.md` and `builder/KIT-LOCK.json`.

## Oracle

`tests/test_builder.py::test_a_grouping_is_a_concept_and_a_grouping_made_a_class_is_refused`: `tests/kit/grouping.ttl`, a made-up clinic whose clinician (role), room (place) and scanner (thing) share the concept "resources", passes every check. With the grouping typed `owl:Class` instead, `validate` fails with "A class's grouping (arc:inGroup) is a SKOS concept, not a class, and names no archetype" under `archetypes`. With one member grouped under a well-formed class of the ontology, that message is the only error. Run against the kit without `arc:GroupIsAConcept`, the test reads red. `::test_validate_passes_the_kits_example_and_fails_a_planted_defect` still passes, so an ontology without groupings is judged as before.

## Specify

Spec 009: O-11 added with its acceptance row, an edge case, task T011 and the register entry in `specs/README.md`.

## Ship

`tools/builder_kit.py --lock` rewrote `KIT-LOCK.json`; `--check` and `--verify` report no findings. Released as 0.19.0 in a following commit, which raises the package version, the skills pack and the install lines in the README and the wizard skill.
