# 075 The ontology skills ship as text only, and every release carries the latest

Tier: standard. 20 December 2026. Spec 009-ontology-builder-and-wizard (O-18 changed, O-19 added). Constitution 2.2.2
(principle II clarified). Released as 0.30.0.

## Scope

**Problem.** The six ontology skills of change 074 each carried a `scripts/` folder of Python programs that their steps
ran. ProntoView's rule is now that skills ship as text only: a skill that carries a program asks whoever loads it to
trust code they did not choose, and an AI app can only take it whole. Separately, nothing stopped a release from carrying copies of
the skills older than the latest their source had published.

**Hypothesis.** If every skill ProntoView ships is text only, and a step that needs a tool looks for one where the AI app
runs and asks the person when there is none, then any library or AI app can take the pack as text. If the release
workflow, and ci on any change that raises the version, compare the copies with the manifest the source publishes and
fail on any difference, then no release carries older skills.

**In.** The six skills as their source now publishes them (1.1.0, text only); `tools/ontology_skills.py`, with `check`
and `update`; the check in the release workflow before anything is built, and in ci when the version changes; a test
that no shipped skill carries a program; the skills' program tests, the made-up allotments project and morph-kgc
removed, because ProntoView no longer carries the programs they tested; the wizard skill, the pack, the README, the
page and the site moved to 0.30.0; the README's pictures retaken, because the page's script names the release.
**Out.** Shipping the programs in ProntoView as commands: the owner chose text-only skills that use what the environment
has.

**Success.** No shipped skill carries a program, a `scripts/` folder or a list of packages; the check passes against
the published manifest in ci and in the release; each planted difference is named. **Kill.** If the source's site could
not be reached from GitHub's runners, the check could not run and no release could be made; the check would then be
moved, and the record would say where.

**Constraints**: the source is named only by its public site, which the skills already cite for the Dromologue scheme;
the check reads a manifest and a zip from that site and runs nothing it fetches; `update` checks every file against the
manifest before it writes, and writes nothing on a mismatch.

**Practices.**

| Practice | On? | Signal |
|---|---|---|
| Conversation before the hypothesis | reduced | the owner named the outcome: skills always text only; check for the latest before every release |
| Approaches compared | on | two ways to keep the skills current were plausible |
| Second reader of the plan | off | reversible, no security or personal data |
| Vertical slices | off | one slice |
| Calls recorded, not stalls | on | built by an agent, unattended |
| Review by somebody who did not build it | on, before release | always |

**Calls recorded.** ProntoView reaches no other repository, so the check reads what the source publishes on its public
site: the skills as zips, and a manifest of each skill's version and each file's digest. ci checks only a change
that raises the version, so a new version of the skills published elsewhere does not turn every unrelated pull request
red; the release workflow always checks.

## Oracle

- `tests/ontology_skills/test_skills.py::test_every_shipped_skill_is_text_only`, for all seven skills, and
  `::test_a_planted_program_is_caught` (a planted program, `scripts/` folder and package list are each named);
  `::test_each_skill_looks_for_its_tools_and_asks_before_installing`.
- `tests/test_ontology_skills_source.py`: the copies match a manifest made from them; five planted differences are
  named (a changed file, a file only in the latest, a file only here, a skill published but not here, an empty
  manifest); a newer published skill fails the check, and `update` takes it, removes a stray file and leaves the
  wizard skill alone; a zip that does not match its manifest is refused with nothing written; the command exits
  non-zero on a difference; ci checks only a change that raises the version.
- `tests/test_release_workflow.py::test_a_planted_fault_is_found`: the release without the check is named.
- `tests/test_wizard.py::test_the_skills_ship_with_prontoview_and_match_the_skills_own`: no zip carries a program.

Seen red before the change: the text-only test named the six `scripts/` folders and their programs and lists of
packages.

## Specify

Spec 009: O-18 changed (every shipped skill text only), O-19 added, each with its row in the acceptance table; task
T018 done; the register gains O-19. The plan says a new version of the skills is taken with `update`. The constitution's
principle II says the skills must be the latest their source publishes before any release (2.2.2, a clarification).

## Ship

The six skills were copied from their source's latest. `tools/builder_kit.py --lock` rewrote the lock: 51 files.
`tools/readme_pictures.py take` retook the README's pictures from the 0.30.0 page.

Released as 0.30.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill and the Build your own guide move to it, and the page is rebuilt.

**Lessons.**

- Change 074 copied the skills whole, as it should, but nothing held what was in them to a rule about programs. The
  text-only test now holds every shipped skill to it.
- The first test of `--if-release` compared the version with the last commit, and passed or failed according to whether
  the version bump was committed yet. It now builds a small repository of its own.

**Review.** Before release the change was read by a reviewer who did not build it, who ran the targeted tests, the
trace and the lock. Fixed, each with a planted test: `update` could delete outside the six skills, or leave a partial
update, given a manifest naming another skill or a path with `..`, and it took its zip's address unchecked; every name,
path and the zip's address are now checked before anything is written. `--if-release` counted any edit to the package's
`__init__.py` as a release; it now compares the version alone. An unreachable source now fails in plain words. The
record's account of why the skills are text only was reworded as ProntoView's own rule. Kept: a missing blank line in
test-an-ontology's `SKILL.md`, which is for the source to fix, since an edit here alone would be drift.

**Verdict, and the next Scope.** Read on 22 December 2026; released as 0.30.0 at 15:33 UTC on 20 December. The
hypothesis held. GitHub's runners reached the source, so the kill condition did not arise: the release of 0.31.1, the
latest, reported 0 differences from what the source publishes before anything was built. No skill here carries a
program, a `scripts/` folder or a list of packages. The check now has something to catch: the source has since
published 1.2.0 of five of the six skills, and the copies here are 1.1.0, so the next release fails until
`tools/ontology_skills.py update` takes them. That update is the next Scope.
