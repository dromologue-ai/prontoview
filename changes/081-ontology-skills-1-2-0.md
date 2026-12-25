# 081 The ontology skills at 1.2.0

Tier: small. 25 December 2026. Spec 009-ontology-builder-and-wizard (O-18 changed). Released as 0.32.0.

## Scope

**Problem.** The source of the six ontology skills has published 1.2.0 of five of them, and the copies here are 1.1.0.
Change 075 refuses a release whose copies are not the latest, and its verdict named this update as the next Scope.

**Hypothesis.** If the copies are taken whole with `tools/ontology_skills.py update`, then the next release passes the
check and carries what the source publishes, with no change to ProntoView's own code.

**What the new skills do.** `create-an-ontology` and `extend-an-ontology` start from whatever a person brings: any
number of industry ontologies and data models, each declared as a source, kept whole in its own namespace and lined up
with the others, never merged. Every project also carries the Operators core, a small shared vocabulary for who may act:
people, teams, systems and AI agents, with their identity, mandates, approvals and audit records.
`create-an-agent-skill` agrees an agent's identity and mandate with the person before it writes the skill.
`map-an-ontology-to-data` and `test-an-ontology` follow suit. `create-an-ontology-from-documents` stays at 1.1.0.

**In.** The five skills, the lock, the words that describe `create-an-ontology` in the README and the Build your own
guide, and the release number. **Out.** ProntoView's wizard and viewer, which do not use the new terms.

**Success.** The check reports 0 differences from what the source publishes, in ci and in the release. **Kill.** If a
new skill failed Skill-O under `--strict`, carried a program or named an address outside the allowed list, it would not
be taken, and the fault would go to the source.

**Constraints**: the skills are copied whole and never edited here.

## Oracle

The tests of changes 074 and 075 decide this change, and none was altered:

- `tests/ontology_skills/test_skills.py`: each skill is valid, conforms under `--strict`, is text only, and names no
  address outside the allowed list; `::test_a_planted_program_is_caught` is the planted defect.
- `tests/test_ontology_skills_source.py::test_check_fails_on_a_newer_published_skill_and_update_takes_it`, and its
  refusals of a zip that does not match its manifest.
- `python3 tools/ontology_skills.py check`, run by ci because the version is raised, and by the release before it builds.

Seen red before the change: the check named the files of five skills that differed or were missing.

## Specify

Spec 009: O-18 changed (the sources a person brings; an agent's identity, mandate and approvals). Task T019.

## Ship

`tools/ontology_skills.py update` took the skills and rewrote the lock: 56 files, five of them new. Released as 0.32.0:
the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard
skill and the Build your own guide move to it, and the page is rebuilt. The README's pictures did not need retaking.

**Verdict.** Read on 25 December 2026; released as 0.32.0 at 21:05 UTC that day. The hypothesis held. The release
reported 0 differences from what the source publishes before it built anything, its 430 tests passed, and the site's
check found the release served at both addresses. The kill condition did not arise: each new skill conforms under
`--strict`, is text only and names no address outside the allowed list. No code of ProntoView's own changed beyond the
release number. No next Scope follows from this change; a newer version of the skills is taken the same way.
