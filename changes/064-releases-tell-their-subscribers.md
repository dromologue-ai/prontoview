# 064 A release tells its subscribers

Tier: medium. 18 December 2026. Spec 012-releases-and-ci (R-05 changed). Constitution 2.2.0. Released as 0.25.5.

## Scope

Makes true that a host serving ProntoView can take each release as soon as it is out, without looking for one on a timer.

- **The gap.** Since change 034 a release told nobody about itself, and each host looked for new releases on its own. A host that looks only when it deploys itself can serve an old release for hours after a new one is out, and a host that looks on a timer is always behind by up to its interval.
- **The signal.** Once a release is published, a new `notify` job sends one `viewer-released` repository dispatch, naming the tag, to each repository listed in the `RELEASE_SUBSCRIBERS` repository variable (space separated). The repository names no subscriber. The signal carries nothing a subscriber needs to trust: it should still fetch the release and check its digests and provenance as before.
- **Its limits.** Only the `notify` job holds the `RELEASE_NOTIFY_TOKEN` secret. It has no permissions of its own, checks nothing out, runs no project code and waits for the publish job, so a subscriber is never told of a release that does not exist. With no subscribers listed it does not run; with subscribers but no token it fails, so a missing setting is seen.

Would be wrong if: a subscriber was told before the release was published, the notify token reached any other job, or the notify job could run project code.

Builds on: the release workflow (changes 026, 032, 034, 061). Extends: `.github/workflows/release.yml`, `tests/test_workflows.py`, `AGENTS.md`, the constitution, spec 012.

## Oracle

- `tests/test_workflows.py::test_the_workflows_are_hardened` holds the notify job to its limits.
- `::test_a_planted_fault_in_a_workflow_is_found` catches a notify job that runs before publish, one that checks out code, a signal of another kind, and the notify token placed in the release job.

## Specify

Spec 012: R-05 now describes the signal and its limits, with its acceptance row. The constitution's principle that ProntoView reaches nothing below it gains this one exception (2.2.0, minor).

## Ship

Released as 0.25.5: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines move to it. To take effect, the owner sets the `RELEASE_SUBSCRIBERS` variable and the `RELEASE_NOTIFY_TOKEN` secret (a token allowed to start workflows in each subscriber's repository).
