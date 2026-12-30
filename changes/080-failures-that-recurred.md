# 080 Fix: two workflow failures that recurred

Tier: small. 21 December 2026. Kind: bug fix. Specs 011-hosted-and-published-views (R-06 changed) and
012-releases-and-ci (R-12 changed). No release of its own: it changes no package code.

## Scope

**Problem.** Between 19 and 20 December three workflows failed again and again. Each was traced to its cause.

1. `scorecard` failed on `main` with "SAST scores 7, below its baseline 10". Change 073 already found and fixed this;
   every run since has passed. Nothing more is done here.
2. `site` failed twice on 20 December, at "Find the release the site serves", with `HTTP Error 503: Service
   Unavailable` and a traceback. A release now tells Pronto (change 065), and Pronto deploys at once; the site check is
   started by the same release, so it can reach the host while the host is being replaced. The check judged the first
   answer it got, so a deploy in progress failed the run. The page check in `tests/site/site.cjs` had the same fault.
3. `dependabot-merge` failed on every Dependabot pull request, at `gh pr review --approve`, with "GitHub Actions is not
   permitted to approve pull requests". Change 037 said the approval needs the repository setting "Allow GitHub
   Actions to create and approve pull requests", which the owner turns on once; it was never turned on, and the
   message the run gave did not say which setting it needed. The updates waited, and the owner merged them by hand.

**Hypothesis.** If the site check waits through the answers a host being deployed gives (502, 503 and 504) for a
bounded time, at the pause the host asks for, then a deploy no longer fails the check, while a host that stays down,
or answers anything else, still fails it and says what it answered. If the merge names the setting it needs when the
approval is refused, the owner can turn it on from the run's own message, and once it is on the run passes.

**In.** `tools/served_release.py`, `tests/site/site.cjs`, `.github/workflows/dependabot-merge.yml` and their tests.
**Out.** Turning the setting on, which only the owner can do in the repository's settings. Changing how Pronto deploys.

**Success.** A stand-in host that answers 503, 502 and 504 before it answers is waited for, by both steps of the site
check; one that stays at 503 fails with a plain message; a 404 is never waited through. A merge that does not name the
setting is found by the workflow check. **Kill.** If the live site fails the check with 502, 503 or 504 after ten
minutes, the cause is not a deploy and is looked at again.

**Constraints**: a check is never weakened to pass (AGENTS.md). Waiting is bounded, applies only to answers that mean
"not yet", and every other answer is judged as before. The page check's console errors from the unavailable answers
belong to the page that was replaced, and are dropped with it; those from the page that answered are kept.

## Oracle

- `tests/test_served_release.py::test_a_host_being_deployed_is_waited_for` (failed before this change, on the first
  503), `::test_a_host_that_stays_unavailable_or_answers_otherwise_fails_and_says_so` (planted: a host that stays at
  503 with no wait left; a 404, asked once and never again) and `::test_the_pause_is_the_hosts_and_bounded`.
- `tests/test_site.py::test_the_site_check_waits_for_a_host_being_deployed`: a host whose page answers 503 twice. It
  failed before this change with "the page answers 200".
- `tests/test_workflows.py::test_a_planted_fault_in_a_workflow_is_found`: planted, a refused approval that does not name
  the setting it needs.

## Specify

Spec 011: R-06 changed (a host being deployed is waited for, within a bound). Task T016. Spec 012: R-12 changed (the
approval's setting is named when refused). Task T020.

## Ship

`served_release.fetch` and the page check's first load ask again on 502, 503 and 504, at the Retry-After pause held
between 0 and 60 seconds, or 15 seconds, for up to ten minutes. `dependabot-merge` prints which setting to turn on when
the approval is refused, and still fails.

The lesson: when one event starts two pieces of work, one of which replaces what the other checks, the checker must
expect to meet the replacement in progress. A check that reads a host it does not own tells "not yet" apart from
"wrong", and waits only for the first. And a setting a workflow depends on is named by the workflow when it is
missing, not only in the record that added it.

**Verdict.** Read on 22 December 2026; merged at 13:07 UTC on 21 December. The hypothesis held as far as its signal
goes. Both runs of the site check since the merge passed, and the kill condition did not arise. The owner has turned on
"Allow GitHub Actions to create and approve pull requests", seen on in the repository's settings on 22 December. Two
things have been shown by the tests and not yet met in use: neither run met a host being deployed (each waited 0
seconds), and Dependabot has opened no pull request since the setting was turned on. Neither holds the verdict open,
because each fails in plain words if it is wrong: the site check says what the host answered, and `dependabot-merge`
names the setting.

**Verdict, continued (29 December 2026).** Dependabot's first updates since the setting was turned on, pull requests
65, 66 and 67 of 27 December, were each approved by `dependabot-merge` and merged by it once `ci` passed, about eight
minutes after they were opened, with nobody's hand. That part of the hypothesis is now met in use.
