# 057 Skill-O 1.2, and packaged skills that ask for RDFS

Tier: small. 18 December 2026. Spec 009-ontology-builder-and-wizard (O-17 added). Build skill 2.4.0, wizard skill 1.2.1. Released as 0.23.0.

## Scope

Makes true that a skill the build-an-ontology skill packages is checked by Skill-O as the kit checked it.

- **The gap.** The kit checks sample records with RDFS inference, so a record may be typed only by a property's `rdfs:domain`. Skill-O 1.1 checked with no inference and, through its validator, without the ontology's own facts beside the records, so a packaged skill could fail Skill-O on records the kit had passed, and its examples had to repeat facts the ontology states, such as the scheme a status is in.
- **Skill-O 1.2.** The `validate` and `dev` extras pin `skill-o==1.2.0`. It checks records with the ontology beside them, applies RDFS inference when the ontology states `sh:entailment <http://www.w3.org/ns/entailment/RDFS>`, and does not count another shape's warning against an invalid example. The stored copy of the Skill-O specification moves to 1.2 in `builder/standards/`.
- **Step 14.** The build skill now tells an agent to name Skill-O `"1.2"`, to add `sh:entailment` RDFS to the packaged ontology, and to keep each invalid example to its record and the records it points to.

Would be wrong if: a skill packaged as step 14 says drew a Skill-O error, or the same skill without `sh:entailment` passed although its planted fault can only be seen with RDFS.

Builds on: changes 034 (Skill-O pinned by version), 050 and the modelling-in-colour change 055, and the VOWL change 056 that 0.22.1 released. Extends: `pyproject.toml`, `uv.lock`, `builder/standards/` (manifest, lock and the stored page), `builder/KIT-LOCK.json`, `skills/` and `tests/test_skillo.py`.

## Oracle

- `tests/test_skillo.py::test_a_skill_packaged_as_the_build_skill_says_meets_skill_o_and_its_planted_fault_is_caught`: a rota skill packaged as step 14 says, with a valid record typed only by `rdfs:domain` and a status whose scheme only the ontology states, has no Skill-O error. Planted defect: with `sh:entailment` removed, the invalid example with two workers is reported as conforming, because without inference nothing makes it a shift.
- `::test_skill_o_is_pinned_by_version_in_the_validate_extra`: both extras pin 1.2.0, and 1.2.0 is installed.

## Specify

Spec 009: O-17 with its acceptance row and task T016; the register in `specs/README.md` lists it.

## Ship

Released as 0.23.0: the package version, the skills pack, and the install lines in the README and the wizard skill move to it. `tools/builder_kit.py --lock` rewrote `KIT-LOCK.json`.
