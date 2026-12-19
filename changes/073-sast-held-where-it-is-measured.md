# 073 SAST held where it is measured

Tier: small. 19 December 2026. Spec 012-releases-and-ci (R-15 changed). No release of its own: it changes no package
code.

## Scope

**Problem.** Change 071 raised the Scorecard gate's floor for SAST to 10 from its pull request's own run. The first
run on `main` after it merged scored SAST 7 and failed the gate: "SAST tool detected but not run on all commits".
Scorecard judges SAST in two ways. On a pull request it can read only the configuration, and CodeQL's workflow is
there, so it gives 10. On `main` it also asks whether the tool ran on the recently merged commits, and the changes
merged before CodeQL existed had none. Change 071's own hypothesis said SAST would "start to count checked commits";
the floor was set as if it had finished counting. The 10 was never a measure of `main`.

**Hypothesis.** If the gate holds SAST at 10 on a pull request, where the configuration is what is judged, and at
`main`'s own first measure, 7, on `main`, then both runs pass for the reason they should, and a fall in either is still
named. As merges checked by CodeQL replace the older ones, `main`'s score rises, and its floor is raised with it.

**In.** `.github/scorecard-baseline.json`, a test that holds the real baseline to both measured runs.
**Out.** Changing the gate's code, which already holds `default_branch_checks` on every run but a pull request's.

**Success.** The pull request's Scorecard run passes with SAST 10 held at 10; the next run on `main` passes with SAST at
or above 7. **Kill.** If `main`'s SAST does not rise as checked merges land, the check is not counting what this record
says it counts, and the floor is looked at again.

**Constraints**: the gate is never weakened to pass (the practice of AGENTS.md). No floor on a pull request falls; the
floor on `main` is `main`'s first measure, not a value chosen to pass.

## Oracle

`tests/test_scorecard_gate.py::test_the_baseline_holds_both_measured_runs_and_each_is_held_where_it_is_measured` reads
the real baseline and both runs of change 071, the pull request's and `main`'s. It failed before this change, naming
"SAST scores 7, below its baseline 10" for `main`'s run. Planted: `main`'s 7 on a pull request is still named, and a 6
on `main` is named.

## Specify

Spec 012: R-15 changed (a check Scorecard judges differently on `main` is held there at `main`'s own measure). Task
T016.

## Ship

`default_branch_checks` gains SAST 7. The lesson: a floor is raised only from a run of the same kind as the one it
will hold. A check whose score depends on history is measured on `main` before its `main` floor is set.

**Verdict.** The pull request's Scorecard run passed with SAST 10 held at 10. The run on `main` after the merge
(`7e17353`) passed with SAST 7 held at 7, aggregate 6.3. `main`'s SAST floor is raised when a later run measures it
higher.
