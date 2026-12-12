# 024 The skills in plain view, and set-up for each AI app

Tier: standard. 12 December 2026. Spec 002-first-release (O-09 changed). Owner's request of 12 December 2026: "i dont see the ontology skills in the prontoview repo.... when users download it they must have the ontology skills and clear setup instrcutions for their AI harness. also the graphic doesnt reflect the new look and feel".

## Scope
Makes true:
- `build-an-ontology` sits in the top-level `skills/` folder beside `prontoview-ontology-wizard`, in the repository, the wheel and the release. The skill repository's `tools/builder_kit.py --sync-to` writes it there and `builder/KIT-LOCK.json` still locks it, so drift is caught as before.
- `prontoview skills --zip FOLDER` writes one zip per skill, the same bytes each time, and each release carries those zips.
- The README now has an install that works without PyPI (uv from the repository or a release wheel), and set-up steps for Claude Code, Claude Desktop, claude.ai, ChatGPT, GitHub Copilot in VS Code and any other MCP app. Where an app cannot reach a local MCP server (claude.ai, ChatGPT), it says so and gives the way round.
- The README and the worked example have new screenshots in the orange and plum look of change 023. The README's screenshots show the wizard's own pantry rota.
- The wizard's step examples together build an ontology that passes every check, so the docs no longer teach a failure. The command `prontoview wizard` prints for viewing names sources by file name, as `serve --map` expects. The archetypes' and review vocabulary's terms no longer show as undefined when records are mapped.

Would be wrong if: a download lacked either skill; the copy of `build-an-ontology` differed from its source; or a set-up step did not work as written.

Builds on: change 022 (wizard, shipped skills) and change 023 (the look). Extends: `skills/`, `builder.py` (`skills_home`, `drift`), `index.py` (common vocabularies), `wizard.py`, `cli.py` (`skills --zip`), `release.yml`, `README.md`, `docs/`.

## Oracle
- `tests/test_wizard.py`: the skills test checks the top-level folder, the lock and the zips; the examples test builds the pantry rota from the step examples and passes every check; and the end-to-end test finds no undefined property.
- the practices repository `tools/builder_kit.py --self-test` plants a change to the shipped skill and catches it.

## Ship
Release v0.10.0. Pronto takes it through its viewer-release dispatch.
