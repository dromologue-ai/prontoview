# 071 What the scanner found

Tier: standard. 19 December 2026. Specs 012-releases-and-ci (R-10 and R-15 changed, R-16 added). Released as 0.28.1.

## Scope

**Problem.** The first OpenSSF Scorecard runs (change 070) read ProntoView as an adopter's scanner would and found four
things such a scanner flags. Dangerous-Workflow scored 0: the release workflow, started by `workflow_run` when `ci`
passes, checked out the commit named in that event, the pattern by which a workflow with secrets can be made to run
code nobody reviewed. Pinned-Dependencies scored 7: three workflows installed Playwright with `npm install -g`, by
version, not by a hash a lockfile holds. SAST scored 0: no static analysis read any commit. Security-Policy scored 4:
the policy linked nowhere a reporter could go.

**Hypothesis.** If the release checks out only what the event cannot choose and proves it is the commit `ci` passed,
Playwright is installed from a lockfile by hash, CodeQL reads every pull request and every push to `main`, and the
security policy links the private reporting form and states its timelines, then Dangerous-Workflow and
Pinned-Dependencies reach 10, Security-Policy rises, and SAST starts to count checked commits, with no loss to what
the release, the tests and the site check do.

**In.** `release.yml`, `ci.yml` and `site.yml`; a CodeQL workflow; `tests/browser/package.json` and its lockfile;
`SECURITY.md`; Dependabot for the new lockfile; the gate, which now holds the checks only a run on `main` reports.
**Out.** Branch-Protection, Code-Review, Signed-Releases, CII-Best-Practices, Fuzzing and Maintained, which are
settings, history or programmes rather than code; they are listed in the verdict as the next Scope.

**Success.** Scorecard on this change's pull request: Dangerous-Workflow 10, Pinned-Dependencies 10, Security-Policy
above 4, and the gate's floors raised to match; CodeQL runs and reports; every browser test still runs in CI, and a run
in which Playwright cannot be found fails rather than skipping. **Kill.** If the release can no longer build the commit
`ci` passed, or the browser tests can be skipped without failing the build, the change is undone.

**Constraints**: every workflow starts read-only, pins its Actions by commit and writes no value into a shell script
(R-10, principle X); every dependency is pinned and an upgrade verified (principle IX); a check is never weakened to
pass (AGENTS.md).

**Practices.** Spine on. Conversation reduced (the scanner's findings are the request). Approaches compared: on, for
the release checkout. Second reader of the plan: on, because the change touches the release path. Review by somebody
who did not build it: on, before release. Calls recorded: on (built by an agent, unattended).

## Oracle

The checks were written first, in `tests/test_workflows.py` (`scanner_problems`), and on the code before this change
they named every finding Scorecard made, twelve in all: the release's checkout of the event's commit, three
`npm install` lines, no proof of the commit built, browser tests that could be skipped in CI and in the release, no
static analysis, Playwright without a hash, Dependabot not watching it, and a security policy with no link and no
timelines.

- `::test_what_the_scanner_found_is_fixed` holds the twelve.
- `::test_each_planted_scanner_finding_is_named` and `::test_a_planted_finding_outside_the_workflows_is_named`:
  planted, a checkout of the event's commit and one of a value carried through a job's outputs, an `npm install`, a
  release whose comparison is gone, the browser not required, a CodeQL job that can write contents or leaves a language
  unread, no CodeQL at all, a lockfile with no hash, Dependabot not watching it, and a policy that links nowhere.
- `tests/test_page.py::test_a_run_that_needs_the_browser_fails_when_playwright_is_missing`: planted, no Node, and a
  NODE_PATH without Playwright; with the browser required each is an error, not a skip.
- `tests/test_scorecard_gate.py::test_the_checks_only_main_reports_are_held_on_main_and_not_on_a_pull_request`.
- `tests/test_spec_tools.py::test_the_gate_passes_dependabot_moving_pins_and_nothing_else`: the browser tests'
  lockfile moved by Dependabot passes; moved by a person without a record, it is refused.

**Plan.** Two ways to stop the release checking out the event's commit were weighed. Passing the commit through an
output of an unprivileged job still carries the event's value into the checkout, and CodeQL's data-flow query follows
it. Checking out what the run was started on (`github.sha`, main's tip when `ci` finished) and comparing it with the
commit `ci` passed takes nothing from the event into a checkout, and skips exactly when the old code skipped, when a
newer commit has reached `main`. The second was chosen.

## Specify

Spec 012: R-16 added; R-15 changed (the checks only `main` reports). The register gains R-16; task T014.

## Ship

`release.yml` checks out without a `ref` and compares `git rev-parse HEAD` with the commit `ci` passed before it builds;
its site check checks out `github.sha`. `ci.yml`, `release.yml` and `site.yml` install Playwright with
`npm ci --prefix tests/browser` from `tests/browser/package-lock.json`, whose entries carry their SHA-512, and run its
own `playwright install`; `PRONTOVIEW_BROWSER_REQUIRED` makes a missing Playwright an error in CI and the release.
`codeql.yml` runs CodeQL on Python, TypeScript and the workflows, leaving out the committed minified bundle, with a job
that may write only its findings. `SECURITY.md` links the private reporting form and the published advisories and says
when a report is answered, fixed and disclosed. Dependabot watches the new lockfile, and `tools/spec_gate.py` treats it
as a pin file. The gate holds the checks only `main` reports (Branch-Protection 4, CII-Best-Practices 0, Code-Review 0,
Maintained 0, Signed-Releases 0, from the run on `main` after change 070); CI-Tests and Contributors are left out,
because they move with the project's history rather than with any change.

**What the gate found on this change.** The first Scorecard run on this pull request failed the gate: Vulnerabilities
fell from 10 to 9, naming GHSA-7mvr-c777-76hp, in which Playwright before 1.55.1 downloads its browsers without
checking the server's certificate. The root cause was the pin itself: ProntoView had used Playwright 1.55.0 since its
first browser tests, but installed it by version outside any lockfile, where no scanner could see it; holding it by
hash in a lockfile made it visible, and the gate stopped it. Playwright moves to 1.55.1, the first version with the fix,
and the contributing guide now installs it from the lockfile. The gate that caught it is its test: it failed on the
commit with 1.55.0 and is run again on the fix.

**The measure.** This pull request's Scorecard run on the fix scored 9.2 (from 6.0 on change 070's pull request):
Dangerous-Workflow 10 (was 0), Pinned-Dependencies 10 (was 7, all 23 actions and 5 npm commands pinned), SAST 10
(was 0, CodeQL), Security-Policy 10 (was 4), Vulnerabilities 10. The baseline's floors for those four checks are raised
to 10 from that run; the others are unchanged.

**Review.** Read before release by a reviewer who did not build it, given the scope, the specification and the diff.
No high findings. Medium: the floors were not yet raised (they are raised from this pull request's own Scorecard run,
below); and R-16 said the release proves the commit `ci` passed on every trigger, when it does so only when `ci` starts
it (R-16 now says so, and the test now holds where the comparison sits and that it skips, not only that the words
appear). Low, fixed: the site check's `ref` came from the event through an output (now `github.sha`, and the test
refuses such a value); `npm root -g` ran even when NODE_PATH worked and failed where npm is absent; no test covered a
NODE_PATH without Playwright; the minified bundle was read by CodeQL; CI-Tests and Contributors would fail the weekly
run as history moved. Low, recorded: the test's install rule reads only workflow steps and only npm; the Chromium
download is not held by a hash; a Playwright update now merges on its own once `ci` passes (change 037); a
`workflow_dispatch` of Scorecard on another branch is held to `main`'s floors.

**Verdict.** Released as 0.28.1 at 20:39 UTC on 19 December 2026 from merge `1e5572e`. The release workflow, started by
`ci` through `workflow_run`, checked out without a `ref`, found `git rev-parse HEAD` equal to the commit `ci` passed,
built and published; the site check passed at 20:40, and the script the site serves has the SHA-256 of the merge's
`app.js` (`b6e2ad00…`). The signal the hypothesis named was read from Scorecard. On this change's pull request:
Dangerous-Workflow 10 (was 0), Pinned-Dependencies 10 (was 7), SAST 10 (was 0), Security-Policy 10 (was 4),
Vulnerabilities 10, aggregate 9.2 (6.0 on change 070's). On `main` after the merge: the same four checks at 10 except
SAST at 7, and the aggregate from 4.5 to 6.3; the first `main` run failed the gate on SAST, which change 073 traced to a
floor set from the wrong kind of run. The hypothesis held, and SAST began to count checked commits as it said it would.
Along the way the gate stopped a known vulnerability (Playwright 1.55.0) the moment it became visible.

**Next Scope.** What `main` still scores low on is settings and history rather than code: Branch-Protection 4 (no
review required of administrators, no code owners), Code-Review 0 (changes merged without an approving review),
Signed-Releases 0 (no signature or provenance on releases), CII-Best-Practices 0 and Fuzzing 0. Signed releases with
build provenance are the next change, since they are what an adopter's scanner asks of a release.
