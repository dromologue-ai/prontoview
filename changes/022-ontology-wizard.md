# 022 The ontology wizard, the shipped skills and the view from a harness

Tier: medium. 12 December 2026. Spec 002-first-release (O-07, O-08 and O-09, new). Owner's request of 12 December 2026: "the prontoview repo needs to ship the ontology skills too - keep them in synch always - and also implement a step by step wizard like appraoch that a user can build an ontology and view it from within their harness using prontoview. make the docs easy to read and understand for both humans ans agenta".

## Scope
Makes true: a person builds an ontology one step at a time from their harness (`wizard_start`, `wizard_answer`, `wizard_status`) or a terminal (`prontoview wizard`), following the build-an-ontology skill's steps in its order, and sees it in ProntoView's page through `view_in_browser`. ProntoView ships the `build-an-ontology` skill inside `builder/`, under the same lock as the kit, and its own `prontoview-ontology-wizard` skill; `prontoview skills --install FOLDER` puts both in a harness. The README is rewritten for a first-time reader, `docs/wizard.md` explains each step for people and `docs/agents.md` for agents.
Would be wrong if: the wizard's output failed a check of the stored standards, a refused answer changed what was saved, a person's text became Turtle, or the shipped skill differed from the skill's own.
Builds on: change 020 (builder, validate) and 021 (kit 1.1.0). Extends: `src/prontoview/wizard.py` (new), `mcp_server.py`, `cli.py`, `server.py` (`Session.open_wizard`), `builder.py` (`skills_home`, drift over `skills/`), `skills/`, `builder/skills/`.

## Oracle
`tests/test_wizard.py`, fourteen tests, including eight planted bad answers and a planted change to the shipped skill.

## Ship
Release v0.8.0.
