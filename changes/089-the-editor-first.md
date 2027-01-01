# 089 The editor first

Tier: medium. 28 December 2026. Specs 008-editing (V-57 added) and 012-releases-and-ci (R-19 added). Released as 0.38.0.

## Scope

**Problem.** ProntoView's site presented a viewer to download. That a visitor can make, open, edit and download an
ontology there, with nothing installed, was found only inside the viewer's menu, after an example had opened.

**Hypothesis.** If the front page says so and offers the three ways in, and the editor opens on a start page that lists
what the visitor made before, then a visitor gets to their own ontology in one step and can come back to it.

**Would be wrong if**: a way in did not lead to the visitor's own ontology; a file given to the site left the browser; an
example could be changed for others; anything that could be downloaded before could no longer be found; or an address of
before stopped working.

**Builds on**: changes 016 and 087 (drafts), 077 and 079 (the site), 086 (its titles and counting), 088 (OWL files).

## Oracle

`tests/browser/editor.cjs`, judged by `tests/test_official_site.py`, as the evidence of V-57 and R-19 lists.

## Specify

V-57 and R-19, their register rows and evidence. The site's check that the front page has the sibling site's cards and no
buttons (change 079) is replaced: the front page now has three buttons, its ways in.

## Ship

`client/src/start.ts` and `prontoview publish --start`; the site serves the page twice, `viewer/` on the examples and
`editor/` on its start page. `tools/site/start.js` passes a chosen or dropped file to the editor through the browser's own
database, since a file cannot be carried in an address.

Lesson: opening a source writes its address more than once, so a step back first landed on the same source. The test that
presses Back found it; opening from the start page now makes one place in the history.

**Verdict.** Read on 30 December 2026; released as 0.38.0 at 12:06 UTC on 28 December. The hypothesis held as far as a
test can show it. In a real browser each of the three ways in leads to the visitor's own ontology, a file given to the
site stays in the browser, and the visitor finds it again on the start page. That passed in the release's run of 545
tests, the check of the live site passed after the release, and the 39 tests of `tests/test_official_site.py` pass
again on the main branch at 0.48.0. None of the things that would have shown the change wrong has been seen. Whether
visitors take the ways in has not been observed.
