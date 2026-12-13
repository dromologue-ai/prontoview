# 034 Own the viewer contract and the kit; take Skill-O directly; reach nothing in Pronto

Tier: large. 13 December 2026. Version 0.14.0 to 0.15.0. Specs 003-contract-and-conformance (C-01, K-03, K-05 changed; C-04 and C-05 added), 009-ontology-builder-and-wizard (O-01 changed; O-10 added) and 012-releases-and-ci (R-01, R-02, R-03 and R-05 rewritten). From Justin's instruction of 13 December 2026 in `requests/inbound/2026-12-13-one-route.md`.

## Scope

Makes true Justin's one-route rule for this repository: ProntoView takes from Skill-O alone, and dromologue-pronto and dromologue-skills take from it.

1. ProntoView owns the viewer contract. Its source is `contract/source/`, unpacked byte for byte from contract 1.2.1, which Pronto had published; `contract/record.json` holds the version, digest and summary Pronto had recorded. `tools/contract_build.py` packs the source into the archive and lock, records a new version by the strictest change, and fails when anything has fallen behind the source. The first contract built here is 1.2.1 with the same bytes, so Pronto can move its pin to a ProntoView release with no change in behaviour. The daily job that pinned Pronto's contract (`contract-update.yml`, `tools/contract_update.py`) is retired.
2. Nothing here checks out Pronto. `prontoview large` writes the large fixture from the kit's recipe, and CI and the release use it. The kit's edits are judged by an implementer's authoring service: Pronto runs `prontoview conformance --pronto` against its own checkout. Without `--pronto` they are reported as left to the implementer, not as skipped, so the kit passes here on every pull request.
3. skill-o 1.0.0 is pinned in the `validate` extra. `prontoview skill-o FOLDERS` checks skills with Skill-O's reference validator, and `prontoview.skillo` is the door Pronto will use instead of pinning skill-o itself.
4. The builder kit and the build-an-ontology skill live here. The last copy from dromologue-practices was taken on 13 December 2026; `tools/builder_kit.py` relocks and checks the kit, and `KIT-LOCK.json` names this repository as its home.
5. The release tells no one. The "Tell Pronto" step and its token are gone; each release carries the contract archive and the large fixture beside the wheel, the web build and the skills.

`skills/pack.yaml` makes the skills ProntoView owns one pack, `prontoview-skills`, versioned with each release, so a library takes build-an-ontology from a ProntoView release as a pack of its own (`tests/test_builder.py::test_the_skills_pack_carries_this_release_and_its_skills`, with a planted wrong version and a planted missing skill).

Dependabot's uv updates move rdflib, pyshacl and owlrl as one group: they are pinned exactly and need each other, and the update job failed on 13 December 2026 trying pyshacl 0.40.2 alone.

The package version is now read from `src/prontoview/__init__.py`. `pyproject.toml` held its own number, 0.13.1, so the v0.14.0 release published `prontoview-0.13.1-py3-none-any.whl` and Pronto recorded that name; from 0.15.0 the wheel carries the release number.

Would be wrong if: the archive built from the source differed from the published 1.2.1 by one byte; a change to the source went unrecorded without failing CI; any workflow checked out Pronto or held a token for it; the large fixture written here differed from the kit's digest; a skill that breaks Skill-O passed `prontoview skill-o`; or the kit could change without its lock failing.

Builds on: changes 005 (the contract pin), 007 (packs through Pronto), 020 to 022 (the kit), 026 and 032 (releases). Extends: `src/prontoview/conformance.py` and `cli.py`; adds `src/prontoview/skillo.py`, `src/prontoview/large.py`, `tools/contract_build.py` and `tools/builder_kit.py`.

## Oracle

`tests/test_tools.py`: the archive packed from `contract/source/` has the lock's SHA-256 and the record's digest; a planted change to one source file is named by `check`, and `record` then moves the patch version and agrees again; a removed operation moves the major version and an added term the minor one; a planted change to a kit file is named against `KIT-LOCK.json`. `tests/test_large.py`: the fixture written here has the kit's digest and triple count; a planted change to the recipe is refused and leaves no file. `tests/test_skillo.py`: skill-o is pinned in both extras and installed at 1.0.0; a skill that meets Skill-O passes and one with `ontology-version` removed is refused, through the module and the command; the skills shipped here pass. `tests/test_workflows.py`: a workflow that checks out Pronto or holds its token, a kit step that runs only on push, and a release that does not publish the contract are each found. `tests/test_builder.py`: the kit's lock names this repository. `tests/test_conformance.py`: without Pronto the edits are reported as the implementer's, not skipped.

## Specify

Specs 003, 009 and 012 as listed above, their plans and tasks, and the register in `specs/README.md`. The constitution's principle II is rewritten: the contract is ours, and nothing is copied by hand. `CLAUDE.md`, `AGENTS.md`, the README, `docs/hosting.md`, `builder/README.md` and `builder/standards/README.md` say the same.

## Ship

Pronto still pins contract 1.2.1 from its own release until its own change moves the pin to this release; the bytes are the same, so nothing breaks in between. Next: Pronto implements the contract from a ProntoView release, calls `prontoview.skillo`, takes the skill from a release and pulls releases; dromologue-skills takes the skill from a release; dromologue-practices retires its copy of the kit.
