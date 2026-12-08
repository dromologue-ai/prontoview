# 019 The site check holds the page to the release it serves

Tier: small. 8 December 2026. Spec 002-first-release (R-06).

## Scope
Makes true: the site workflow fails only when the page the site serves fails that page's own checks. Before, a run
started by a release checked the new release's expectations against a site that still served the one before, because a
release reaches the site only at Pronto's next deploy. Runs 47824652178, 47825919331 and 47826626960 on 7 December
failed that way ("the demo's records are offered as data mapped onto its ontology", "the demo opens on its ontology",
both v0.6.0 checks against v0.5.0), and the same checks passed at 14:35 once Pronto had deployed v0.6.0.
Would be wrong if: a run straight after a release still failed on the release's new checks, or a fault in the served
release passed.
Builds on: changes 010 and 017. Extends: `.github/workflows/site.yml`, adds `tools/served_release.py`.

## Oracle
`tests/test_served_release.py`: a served build is named by the newest matching ref, HEAD first and tags ordered as
versions (v0.10.0 after v0.9.0); a planted build matches nothing; the workflow uses the tool on a full-history checkout.
Red run before the change: the workflow test failed.

## Ship
The workflow fetches the served `static/app.js`, finds the ref whose committed app.js is the same git blob, and checks
out that ref's `tests/site` before the check runs. A build that matches no release is held to main's checks, with a
warning. The site check run by hand after the push is recorded in the commit that follows, if any.
