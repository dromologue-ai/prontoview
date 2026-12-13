# 029 The builder kit at Skill-O 1.0

Tier: small. 13 December 2026. Version 0.13.1. Spec 002-first-release (O-01, unchanged). Owner's ruling of 13 December 2026, 10:33, "mark it released!": Skill-O is released as 1.0.

## Scope
Makes true: `builder/` and `skills/build-an-ontology` are the skill's kit at the practices repository 4b878e0. The stored Skill-O specification is the released 1.0, and the build-an-ontology skill (2.0.1) packages an ontology with `skill-o: "1.0"`.
Would be wrong if: the copy differed from the skill's kit or its lock.
Builds on: change 021. Extends: `builder/` and `skills/build-an-ontology` only.

## Oracle
`tests/test_builder.py::test_the_kit_matches_its_lock_and_a_change_to_it_is_caught` and `::test_the_kit_is_the_skills_kit`.
