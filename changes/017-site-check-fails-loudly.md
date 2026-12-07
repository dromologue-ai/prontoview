# 017 The site check fails loudly, and nothing hides under the masthead

Tier: small. 7 December 2026. Spec 002-first-release (R-06, P-07 unchanged in wording).

## Scope
Makes true: `.github/workflows/site.yml` fails when the site check fails. Before, its `node ... | tee site.json` step took the exit code of `tee`, so run 47807307421 on v0.5.0 was green while its site.json named a failure. The check also scrolls to the top before pressing Create, because the live vocabulary's long table had scrolled the Create button under the sticky masthead, where a click could not reach it. The page now keeps anything scrolled or tabbed to clear of the masthead (`scroll-padding-top`), which WCAG 2.2 (2.4.11, focus not obscured) asks for.
Would be wrong if: a failing check showed green, or a control reached by keyboard sat under the masthead.
Builds on: changes 010 and 016. Extends: `.github/workflows/site.yml`, `tests/site/site.cjs`, `static/app.css`.

## Oracle
The site check run on the live site after this change: green with an empty failure list, the draft step included.

## Ship
Pushed to main; the stylesheet goes out with the next release.
