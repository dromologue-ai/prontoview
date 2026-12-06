# 010 The site as the acceptance test

Tier: standard. 6 December 2026. Spec 002-first-release (R-06 added). The owner asked on 6 December 2026 that the viewer on the Pronto site work and serve as the test of ProntoView itself. Pronto put the hosted viewer live in its change 076 (f302734), with the Calderbank demo ontology.

## Scope
Makes true: a browser checks the live hosted viewer every day, by hand and after each release, and fails when the page does not answer, loads scripts from elsewhere, offers any edit, lacks the Calderbank demo, shows a picture that disagrees with its text twin, turns source text into markup, or logs a console error.
Would be wrong if: the check passes on a host with a loose script policy, a planted form or a refused preview header.
Builds on: changes 005 (the web build and ReadOnlyViewer), 007 and 009; Pronto spec 023 V2-08 and V2-12.
Extends: `tests/site/site.cjs`, `tests/test_site.py` (a stand-in host), `.github/workflows/site.yml`, docs/hosting.md.

## Oracle
`tests/test_site.py`: passes on a good stand-in host; catches a wrong password, `'unsafe-inline'` scripts and a planted form.

## Ship
Needs the repository secret PRONTO_PREVIEW_PASSWORD while the site has its preview gate.
Verdict: the site is now the standing acceptance test. Left open: the run checks the version the site serves, which follows a release at Pronto's next deploy.
