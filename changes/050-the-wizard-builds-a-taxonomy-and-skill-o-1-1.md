# 050 The wizard builds a taxonomy, and Skill-O 1.1

Tier: small. 17 December 2026. Spec 009-ontology-builder-and-wizard (O-14 added). Wizard skill 1.1.0. Released as 0.20.0 with changes 048 and 049.

## Scope

Makes true that an ontology built with the wizard has a taxonomy, as change 049 asks of every ontology the kit guides, and that ProntoView checks skills against Skill-O 1.1.

- **A taxonomy step.** The wizard gains a seventh step, `taxonomy`, after the things are named and before their links. The person names the areas of their work; each becomes a SKOS concept in a concept scheme of the ontology's own, `:Taxonomy`, with its broader concept or as a top concept, and each thing named under it is placed there with `arc:inGroup`. A concept named as a thing, a thing that is not one, and a concept broader than itself, directly or through others, are refused with what to change. The step may be skipped, like `descriptions` and `open_terms`, so a wizard begun before this change still runs. The wizard now has eleven steps; the README, `docs/wizard.md`, `docs/agents.md` and the wizard skill say so.
- **Skill-O 1.1.** The `validate` and `dev` extras pin `skill-o==1.1.0`, which accepts `skill-o: "1.1"` and reports a missing taxonomy as advice that never fails a check. The stored copy of the Skill-O specification moves to 1.1 in `builder/standards/`, and the build-an-ontology skill tells an agent to name `"1.1"` when it packages an ontology for a skill.

Would be wrong if: a finished wizard's ontology drew the kit's taxonomy warning; a planted bad taxonomy were saved; or a wizard without a taxonomy answer could not finish.

Builds on: changes 022 (the wizard), 034 (Skill-O pinned by version) and 049. Extends: `src/prontoview/wizard.py`, `pyproject.toml`, `uv.lock`, `builder/standards/` (manifest, lock and the stored page), `builder/KIT-LOCK.json`, `skills/`, `README.md`, `docs/wizard.md` and `docs/agents.md`.

## Oracle

- `tests/test_wizard.py::test_a_harness_builds_an_ontology_step_by_step_and_it_passes_every_check`: the examples of every step, the taxonomy among them, build an ontology in which the shift falls into Rota and the volunteer into Volunteering, under Rota, and `validate` names no taxonomy finding.
- `::test_an_answer_the_wizard_cannot_take_is_refused_with_what_to_change`: three planted taxonomies (a concept named as a thing, a concept holding a thing that does not exist, two concepts each broader than the other) are refused and leave the saved answers as they were.
- `::test_the_terminal_wizard_takes_an_answers_file_and_resumes` and `::test_the_examples_together_build_an_ontology_that_passes_every_check`: the terminal wizard counts eleven steps and the examples together still pass every check.
- `tests/test_skillo.py::test_skill_o_is_pinned_by_version_in_the_validate_extra`: both extras pin 1.1.0.

## Specify

Spec 009: O-14 with its acceptance row and task T014; the register in `specs/README.md` lists it.

## Ship

Released as 0.20.0: the package version, the skills pack, and the install lines in the README and the wizard skill move to it. `tools/builder_kit.py --lock` rewrote `KIT-LOCK.json`.
