# 102 The ontology skills at 1.3.0, and the check that was late

Tier: small. 29 December 2026. Spec 009-ontology-builder-and-wizard (O-18 and O-19 changed). Released with change 100 as 0.47.0.

## Scope

**Problem.** The release of 0.47.0 stopped before it built anything: the source of the six ontology skills had published newer
versions of four of them after the pull request's own check had passed. The refusal is right (change 075). What was missing is
the check on the change that puts it right: ci ran it only when a change raises the version, and this one does not, because
0.47.0 was raised already and never released. A fix that took the wrong files would have passed ci and failed the release again.

**Hypothesis.** If the skills are taken whole with `tools/ontology_skills.py update`, and ci also checks a change made while the
package's version has no release, then this change releases 0.47.0, and a fault of this kind shows on the pull request.

**What the new skills do.** The Operators core now describes datasets and which of their rows a permission reaches, the fields
it withholds, answers given in part, and an agent that acts for a person and may do no more than that person. Each term has one
definition and one accountable owner, which `test-an-ontology` 2.0.0 reports as an error when missing.

**In.** `create-an-agent-skill`, `create-an-ontology` and `extend-an-ontology` 1.3.0, `test-an-ontology` 2.0.0, the lock, and the
check. **Out.** ProntoView's wizard and viewer, which do not use the new terms.

**Would be wrong if** the release still found a difference that this change's own ci had not. The source may still publish while
a change is being checked; the release then refuses again, as it should.

**Constraints**: the skills are copied whole and never edited here.

## Oracle

- `tests/ontology_skills/test_skills.py`: each skill is valid, conforms under `--strict`, is text only and names no address
  outside the allowed list.
- `tests/test_ontology_skills_source.py::test_only_a_change_that_raises_the_version_is_checked_in_ci`: planted, a version raised
  in an earlier commit and not released is checked, and the same version with its release tag is not.
- `python3 tools/ontology_skills.py check`: 16 differences before the update, none after.

## Specify

Spec 009: O-18 (what the skills do) and O-19 (when ci checks). Task T021.

## Ship

`tools/ontology_skills.py update` took the skills and rewrote the lock. `unreleased()` asks whether the version has a release tag.

**Lesson.** A check tied to the change that raises a version misses the change that repairs a release which failed. Tie it to
whether the version has been released.

**Verdict.** Read on 31 December 2026; released in 0.48.0 at 16:46 UTC on 29 December. The hypothesis held in part. The change
did not release 0.47.0: change 101, which raised the version to 0.48.0, reached the main branch three minutes after it,
before the release ran, so 0.47.0 was never published and 0.48.0 carried all three changes. The rest held. The pull
request's own check compared the skills with those published and found no difference, and the release found none either.
The 38 tests of the skills and of that check pass again on the main branch at 0.48.0. No issue has been reported.
