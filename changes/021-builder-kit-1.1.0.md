# 021 The builder kit at archetypes 1.1.0

Tier: small. 12 December 2026. Spec 002-first-release (O-01, unchanged). Owner's request of 11 December 2026, as for change 020: "ensure alignment with the skill and keep them up to synch".

## Scope
Makes true: `builder/` is the build-an-ontology skill's kit at the practices repository 5f25c42. The archetypes' usual rule that a role takes part in a moment-interval is its own shape, `arc:MomentIntervalTakesPart`, because SHACL Core does not follow `rdfs:subPropertyOf` and the rule fired on every record whose team names participants with its own word. The stored standards now include the Agent Skills and Skill-O specifications as pages.
Would be wrong if: the copy differed from the skill's kit or its lock.
Builds on: change 020. Extends: `builder/` only.

## Oracle
`tests/test_builder.py::test_the_kit_matches_its_lock_and_a_change_to_it_is_caught` and `::test_the_kit_is_the_skills_kit`.

## Ship
Release v0.7.1.
