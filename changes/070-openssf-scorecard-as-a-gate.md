# 070 OpenSSF Scorecard as a gate

Tier: small. 19 December 2026. Spec 012-releases-and-ci (R-15 added). No release of its own: it changes no package
code, and ships beside change 069 in 0.28.0.

## Scope

**Problem.** A team that adopts ProntoView will often run a security scanner over it before they do: something that
reads how the repository is built and guarded, not only its code. ProntoView's own checks hold its workflows hardened
(R-10), but nothing ran the kind of scan an adopter runs, so a fall that such a scan would see could reach `main`
unnoticed. OpenSSF Scorecard is the open, widely used scanner of this kind.

**Hypothesis.** If Scorecard runs on every pull request and its result is held to a recorded baseline, then no change
merges that lowers what an adopter's scanner would see, and the score is in front of the reviewer of every change.

**In.** A `scorecard` workflow on every pull request, every push to `main`, weekly and by hand; a gate,
`tools/scorecard_gate.py`, that holds the result to `.github/scorecard-baseline.json`; the result as an artefact and as
a table in the run's summary. **Out.** Publishing results to the Scorecard service, a badge, uploading to code
scanning (which needs a token that can write), and raising any score: this change measures and holds, and each fall
it finds is its own change.

**Success.** The workflow runs on this change's own pull request and reports every check; the gate passes a result that
holds the baseline and fails each planted fall. **Kill.** If Scorecard cannot run on a pull request (its
`pull_request` trigger is marked experimental), the gate moves to `main` and the schedule alone, and this record says so.

**Constraints**: every workflow starts read-only, pins each Action to a commit, leaves no token on disk and writes no
value into a shell script (R-10, principle X); every dependency is pinned (principle IX); the gate is never weakened to
pass (the practice of AGENTS.md).

## Oracle

- `tests/test_scorecard_gate.py::test_each_planted_fall_is_named`: planted, the aggregate under the minimum, a check
  under its floor, a check that goes unreported and a result with no score; each is named.
- `::test_a_result_that_holds_the_baseline_passes_and_is_tabled` and `::test_a_check_scorecard_cannot_judge_is_reported_and_does_not_fail`.
- `::test_the_command_fails_on_a_fall_and_writes_the_summary`: the exit status and the summary.
- `::test_the_workflow_runs_on_every_pull_request_publishes_nothing_and_gates_on_the_baseline`, and
  `tests/test_workflows.py::test_the_workflows_are_hardened`, which now reads the new workflow too.

## Specify

Spec 012: R-15 added, with its acceptance row; the register gains R-15; task T013.

## Ship

The workflow pins `ossf/scorecard-action` v2.6.0, `actions/checkout` v7.0.1 and `actions/upload-artifact` v7.0.2 by
commit. The baseline started empty and took the scores of the first run on this pull request, so the gate holds what the
repository is now and fails any fall from it.

**The first run** (Scorecard v2.6.0, on this pull request, 19 December 2026): aggregate 6.0. Full marks for
Binary-Artifacts, Dependency-Update-Tool, Token-Permissions and Vulnerabilities (none known); License 9, Pinned-Dependencies
7, Security-Policy 4; Dangerous-Workflow, Fuzzing and SAST 0; Packaging not judged. On a pull request Scorecard does not
run Branch-Protection, Code-Review, Maintained, CI-Tests, Contributors, CII-Best-Practices or Signed-Releases, which need
the default branch; the run on `main` reports them, and they join the baseline from there.

The aggregate's minimum stays at 0 for now: the aggregate is an average over the checks that ran, and a run on `main`
runs more checks than a pull request, so one minimum would hold one of them falsely. Each check is held to its own
floor instead, which is the stricter gate. The gate now also lists what each check under full marks found, so the
reader of a run sees the findings without fetching the artefact; `tests/test_scorecard_gate.py::test_what_a_check_under_full_marks_found_is_listed`.

**Lessons.** Scorecard's `pull_request` trigger ran and reported, so the kill condition did not apply. The artefact is
the full record, but a reader often cannot fetch it where they read the run, so the findings belong in the summary.
Dangerous-Workflow at 0 is the first finding to follow up as a change of its own, since it is the one an adopter's
scanner treats as critical.

**Verdict.** Scorecard ran on its own pull request and on `main` after the merge (4.5 there, with the checks only `main`
reports: Branch-Protection 4, Code-Review 0, CII-Best-Practices 0, Maintained 0, Signed-Releases 0, CI-Tests 10,
Contributors 6), and the gate held both runs to the baseline. The hypothesis holds: the scan an adopter would run is
now in front of every change. **The next Scope** is what it found: change 071.
