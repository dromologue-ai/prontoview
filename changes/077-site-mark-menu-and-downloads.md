# 077 Fix: every page of the site carries the mark and a menu, and a Downloads page lists every file

Tier: small. 20 December 2026. Kind: bug fix, issues #54 and #55. Spec 012-releases-and-ci (R-14 changed). Released as
0.30.2.

## Scope

**Problem 1 (#54).** The pages of ProntoView's site, the front page, the guides and their list, showed a plain text
"ProntoView" in a purple band. They had no mark, no menu and no icon in the browser tab, while the viewer at `viewer/`
shows its orange diamond beside its name. A visitor moving from the front page to the viewer met two looks, and had no
way from a guide to the downloads or back to the viewer but the browser's back button.

**Problem 2 (#55).** The site had no page listing what a visitor can take away. The front page linked each skill's zip,
but there was no zip of all the skills, no download of the two examples the viewer shows, and no size or digest beside
any file. `downloads/` answered 404.

**Hypothesis.** If every page is written with one shared head and header, carrying the viewer's mark and name, a menu of
Viewer, Guides, Downloads and GitHub, and the mark as the tab's icon, the site and its viewer read as one product. If the
release also writes a Downloads page from the files it publishes, with their sizes measured at write time and a
`SHA256SUMS` beside them, a visitor finds every file in one place and can check what they took.

**In.** `tools/official_site.py`: `_head` and `_masthead` shared by every page, `mark.svg`, the Downloads page, the zip of
all seven skills (`downloads/prontoview-skills.zip`), both examples as Turtle (`downloads/calderbank.ttl` and
`downloads/tool-library.ttl`, the same files the viewer is published from), `downloads/SHA256SUMS`, and the digest of
every file under `downloads/` in `release.json`, so the release's check of the live site covers them. **Out.** The
viewer's own header, which already carries the mark, and the Python package, which stays on the release page.

**Success.** Every page of the site shows the mark, the name, the menu and the tab's icon, and the menu marks the page
the visitor is on; the Downloads page offers every skill's zip, the zip of all of them, both examples and `SHA256SUMS`,
each with its size; `sha256sum -c downloads/SHA256SUMS` passes from the top of the site. **Kill.** If a download differed
from the file the viewer was published from, or the release's check of the site could pass with an old or missing
download.

## Oracle

- `tests/test_official_site.py::test_every_page_carries_the_mark_and_the_menu`: the front page, the list of guides, the
  Downloads page and every guide carry the icon, the mark and name, and the menu with its four entries; the menu marks
  the current page. Planted: the header every page had before this change is found to lack all eight parts.
- `::test_the_downloads_page_lists_every_file_with_its_size_and_digest`: the page offers exactly the skills' zips, the
  zip of all of them, both examples and `SHA256SUMS`, each with its measured size; every digest in `SHA256SUMS` and in
  `release.json` matches its file; the zip of all the skills holds each skill's zip entry for entry; the tool library's
  download holds the kit's three files. Planted: a page that leaves a file out is caught.
- `::test_each_planted_difference_is_found` gains an old download and a missing download, each found by the release's
  check of the live site.
- The site fixture now writes real zips, since the Downloads page reads them.

## Specify

Spec 012: R-14 now names the mark, the menu, the icon and the Downloads page, and `release.json` names each download's
digest; its acceptance row lists the two new tests and the new planted differences. Task T018.

## Ship

Released as 0.30.2: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill (1.3.3) and the Build your own guide. The page's script is rebuilt for the new `RELEASE`.

**Lessons.**

- The site was given its own pages in change 061, and the viewer its own look in change 025; nothing held the two to
  one header, so the site's pages kept the plain band they started with. The test now reads every page for the same
  header, so a new page that leaves it out fails.
- The front page's skill links were the only downloads, so nothing showed that the examples could not be taken away.
  The Downloads page is now written from the files themselves, and the test compares what it offers with what the site
  holds.

**Verdict.** Read on 22 December 2026 from the live site; released as 0.30.2 at 20:33 UTC on 20 December. The
hypothesis held. The front page, the guides' list, a guide and the Downloads page each carry the mark's icon, the name
and the menu, and every file named in `downloads/SHA256SUMS` matches its digest when downloaded. Two parts were changed
by later releases: the zip of all the skills was withdrawn (change 078), and the masthead took the sibling site's look
(change 079). The site had been given a look of its own twice in one evening, so the next Scope of a page starts from
the look it must share.
