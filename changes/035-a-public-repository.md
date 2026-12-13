# 035 A public repository

Tier: small. 13 December 2026. No version change. No requirement changes.

## Scope

Makes true: this repository is public, and its guidance says so. Nothing committed here discusses private repositories, internal processes, plans or issues, or names the people behind them. `AGENTS.md` (which `CLAUDE.md` links to) replaces its account of how other repositories depend on each other with what ProntoView itself does: it takes from Skill-O alone, pins every dependency and checks each one for updates itself, and tells nobody of a release. The `requests/` folder, which held an instruction about other repositories, is removed. Comments, specifications and change records that named private repositories or internal rules are reworded to say the same thing about ProntoView alone; no requirement changes. The workflow test now refuses a checkout of any other repository by name, not one by name alone, and the tests that need an implementer find it through `PRONTO_CHECKOUT` only. Two finished owner tasks are removed from `tasks/todo.md`. The kit's archetypes file changes only in its header comment, so `KIT-LOCK.json` is relocked.

Would be wrong if: a requirement's meaning changed, or the kit's lock failed.

Builds on: change 034.

## Oracle

The whole suite, including `tests/test_builder.py::test_the_kit_lives_here_and_reads_no_other_repository` with the relocked kit.
