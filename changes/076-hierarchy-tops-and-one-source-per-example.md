# 076 Fix: a published hierarchy starts from every top, and each example on the site is one source

Tier: small. 20 December 2026. Kind: bug fix, issues #51 and #52. Spec 005-views-and-layout (V-52 added), spec
012-releases-and-ci (R-14 changed). Released as 0.30.1.

## Scope

**Problem 1 (#51).** On ProntoView's own site, Calderbank's hierarchy map showed one tile, *principle*, and "Whole
source" showed nothing more. Most of Calderbank's 357 classes sit under classes it only names, such as PROV's Entity and
DCAT's Dataset. The page's own reading, which answers a published view and a draft, counted a term as a top only when
the source said something about it, so a parent named only as the object of `rdfs:subClassOf` was never a top, and every
class beneath one vanished from the map and the outline. The server's reading counts such a parent, and gives 25
clusters for the same file.

**Problem 2 (#52).** The site's viewer listed four sources: each example and, beside it, its records as a source of its
own. Choosing a records entry opened a second page for the same example, while the example's own Data switch showed
only the few items in its ontology files (293 for Calderbank). The page already shows a source's data behind its Data
switch, so the separate entries duplicated it.

**Hypothesis.** If the page's reading admits a parent the source only names as a top whenever something in that
perspective hangs beneath it, a published view and a draft start from the server's tops. If the site publishes each
example as one source, ontology, rules and records together, the list names two sources and the Data switch shows each
example's records.

**In.** `sectionTops` in `client/src/local.ts`; `tools/official_site.py` publishing two sources; the site's tests; the
Calderbank README. Dead code found on the way: an unused parameter in `client/src/diagram.ts` and in
`src/prontoview/diagram.py`, `personal.is_personal_file` (the index already skips personal files itself) and an unused
constant in `tools/readme_pictures.py`. **Out.** The data layer's map, which has no hierarchy to draw for items that
have none; it shows the same on the server.

**Success.** A published source's map and outline equal the server's tops; Calderbank's whole-source map shows at least
20 clusters; the site lists two sources and Calderbank's Data switch shows more than its 3,964 records. **Kill.** If
merging the records into one source lost a statement or broke the check of the data against the rules.

## Oracle

- `tests/test_publish.py::test_a_published_hierarchy_has_the_tops_the_server_gives`: a small source whose classes sit
  under PROV's Entity and Activity, published and opened in Chromium; its map and outline must equal the server's tops.
  Seen red before the fix: the page drew only Item.
- `tests/test_official_site.py::test_the_site_is_this_release`: two sources, each called fictional.
- `::test_calderbank_is_published_whole_and_unchanged`: the one published file holds all 57,042 ontology statements
  and all 35,714 records. Planted: an ontology file left out, and the records left out, are each a smaller source.
- `::test_the_tool_library_carries_its_records`: the kit's ontology, shapes and records, every statement.
- `::test_a_visitor_opens_calderbank_first_and_then_its_records`: two entries in the list, the records behind the Data
  switch within their budget, and at least 20 clusters on the whole-source map, where there was one.

## Specify

Spec 005 gains V-52 with its acceptance row, task T028 and the register entry. Spec 012's R-14 says each example is one
source with its records, with its acceptance row and task T017.

## Ship

The page is rebuilt; `tools/readme_pictures.py take` retook the README's pictures, because the page's script changed.
Released as 0.30.1: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill (1.3.2) and the Build your own guide.

**Lessons.**

- The page's reading and the server's are meant to answer alike, and a test held them alike on the drawings of one
  small fixture whose every parent was its own. Real ontologies borrow their tops. The new test publishes a source that
  does, and compares the page's tops with the server's directly.
- The site's own check passed a page whose map was one tile, because it counted that a map was drawn, not what it held.
  It now counts the clusters.

**Review.** Before release the change was read by a reviewer who did not build it, who traced both readings' tops for
each perspective and layer, the merged files' prefixes and blank nodes, every caller of the removed code and every
version line, and found nothing material. Acted on: the new test's docstring named the wrong requirement, and it sorted
the outline before comparing it, so the order of the tops went unchecked; it now compares them in order. The reviewer
noted that the test compares the page with the server rather than planting a defect itself; it was seen red on the page
built before the fix, as the Oracle says. The check of the data against the rules was run on both merged sources in
Chromium: the tool library's two planted faults are found, as before.

**Verdict.** Read on 22 December 2026 from the live site; released as 0.30.1 at 20:04 UTC on 20 December. The
hypothesis held. The site's viewer lists two sources, and Calderbank's Data switch shows 4,257 items, where success
asked for more than 3,964. Its whole-source map shows 24 clusters, where there was one and success asked for at least
20. The published file is byte for byte the one the release wrote and tested for every statement, so the kill condition
did not arise. Issues #51 and #52 are closed and neither fault has been reported again.
