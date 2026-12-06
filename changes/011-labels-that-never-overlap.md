# 011 Labels that never overlap, and a site check that must move the focus

Tier: small. 6 December 2026. Spec 002-first-release (P-03 and R-06 changed). The first run of the site check against the live Pronto site (change 010) passed, but its screenshot showed two faults: the ten children of the starting term were written over one another in a single row, and the search step had not moved the focus at all, because the check waited for a heading that was already there.

## Scope
Makes true: above and below the focus, more than four terms are dealt in turn into staggered rows, those rows use nearly the full width, and each label is cut to the gap beside its neighbour, so no two labels overlap. The site check now steps down the results to a term that is not the starting focus, waits until both the picture and the detail panel show that term, and fails if any two labels overlap. "1 more children" now reads "1 more child".
Would be wrong if: a focus with many parents and children still draws labels over one another, or the site check passes when the search leaves the focus where it was.
Builds on: changes 003 (the focus view) and 010 (the site check).
Extends: `client/src/ring.ts`, `client/src/main.ts`, `tests/site/site.cjs`, `tests/browser/crowd.cjs`, `tests/test_page.py`, `tests/test_site.py`.

## Oracle
`tests/test_page.py::test_labels_never_overlap_around_a_crowded_focus` measures every pair of label boxes around a term with ten parents and eleven children; run against the build from change 010 it fails with overlaps, and against this build it passes. `tests/test_site.py` now asserts that the focus is the chosen result and that nothing overlaps.

## Ship
Release v0.3.1; Pronto takes it on the release dispatch; the site check runs after the release and daily.
Verdict: 53 passed, 2 skipped; the planted old build fails the crowd test with overlaps.
