# 006 Release by hand, without a tag push

Tier: small. 6 December 2026. Spec 002-first-release (R-03).

## Scope
Makes true: the release workflow can be run by hand with a version, and then makes the release and its tag through GitHub's API at the commit it runs on, because tag pushes are refused from the owner's cloud sessions. A tag push still works as before.
Would be wrong if: a hand run releases a version other than the package's own, or the event sent to Pronto names a different tag from the release.
Builds on: change 005.
Extends: `.github/workflows/release.yml` (a `workflow_dispatch` trigger and one `TAG` used throughout).

## Oracle
The workflow's existing check that the tag names the package's version runs first on both triggers. Exercised by the first release.

## Ship
Verdict: the first release, v0.1.0, can be made once CI is green with the owner's two secrets.
