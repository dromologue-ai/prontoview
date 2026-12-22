# 078 ProntoView offers the viewer's download, and links to the ontology site for the ontology skills

Tier: standard. 20 December 2026. Builds on change 077 (the site's Downloads page). Spec 009-ontology-builder-and-wizard (O-09 changed), spec
011-hosted-and-published-views (H-05 changed), spec 012-releases-and-ci (R-14 changed). Released as 0.31.0.

## Scope

**Problem.** The six ontology skills are published, at their latest, by the ontology site
(`https://ontology.dromologue.ai/downloads/`, change 075). ProntoView offered a second copy of each: as a zip on its
own site's front page and its Downloads page (change 077), with a zip of all seven there too, in **Build your own** on
every page, and as an asset of every release. Two places to download
the same skill is one too many: a visitor cannot tell which is the one to take, and the copies are a second thing to
keep current.

**Hypothesis.** If ProntoView's site, its page and its release offer only the viewer and ProntoView's own skill
(`prontoview-ontology-wizard`, which the ontology site does not publish), and each links to the ontology site for the
ontology skills, then every skill has one download, and a visitor is sent to it.

**In.** The front page of ProntoView's own site: a "Download the viewer" section with the install line and the wizard
skill, and a link to the ontology site in place of the six zips. The Downloads page: the viewer's install line and
release page, the wizard skill, a link to the ontology site, and the two examples with `SHA256SUMS`; the zip of all
seven skills is withdrawn. The site serves no zip of an ontology skill.
**Build your own** (`client/src/guide.ts`): a link to the ontology site, and the wizard skill alone as a download. The
release attaches the wizard skill's zip alone. The README and the Build your own guide say where each skill is
downloaded. The site check (`tests/site/site.cjs`) holds a page of 0.31.0 or later to the link and to offering the
wizard skill alone.
**Out.** The copies of the six skills in `skills/`: they stay, checked against the ontology site before every release
(change 075), because the wizard, the installed package and `prontoview skills --install` and `--zip` use them on the
person's own computer, which is not a download page.

**Success.** No page, site or release of ProntoView offers a download of an ontology skill, and each links to the
ontology site; each planted defect below is caught. **Kill.** If an AI app could take the skills only from a ProntoView
release, the release would keep them; none does.

## Oracle

- `tests/test_guide.py::test_the_guide_names_this_release_every_skill_and_guides_that_exist`, planted: an ontology
  skill offered in the guide as well as on the ontology site, and the link to that site replaced.
- `tests/test_guide.py::test_the_release_publishes_the_skills_the_guide_offers`: the release copies the wizard skill's
  zip into `dist/` and names no ontology skill.
- `tests/test_guide.py::test_a_visitor_finds_the_guide_and_builds_an_ontology_in_words`: in a real browser, the page
  offers the wizard skill of this release and links to the ontology site.
- `tests/test_official_site.py::test_the_downloads_page_lists_every_file_with_its_size_and_digest`: the Downloads page
  offers the install line, the wizard skill, the examples and `SHA256SUMS`, links to the ontology site, and names no
  ontology skill. `::test_each_planted_difference_is_found` now plants a missing example in place of the withdrawn zip.
- `tests/test_official_site.py::test_the_site_is_this_release`: the site is written from a folder holding every skill's
  zip, as `prontoview skills --zip` writes them, and still serves only the wizard skill; the front page names no
  ontology skill's zip and links to the ontology site.
  `::test_the_site_offers_every_skill_prontoview_owns_and_none_the_ontology_site_offers` replaces
  `::test_the_site_offers_every_skill_the_repository_has`.
- `tests/test_site.py::test_the_site_check_holds_a_release_to_the_checks_it_had`, planted: a page whose link to the
  ontology site points elsewhere fails with "Build your own links to the ontology site for the ontology skills".

Seen red before the change: the guide's test named the six skills it offered that the ontology site offers.

## Specify

Spec 012's R-14 also covers the Downloads page of change 077. O-09: each release carries the wizard skill's zip alone. H-05: Build your own links to the ontology site for the
ontology skills and offers ProntoView's own skills; the site check holds it to this from 0.31.0. R-14: the front page
offers the viewer and ProntoView's own skill, and links to the ontology site, which it never duplicates.

## Ship

The page is rebuilt; `tools/readme_pictures.py take` retook the README's pictures, because the page's script changed.
Released as 0.31.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts`, and the install lines in
the README, the wizard skill (1.3.4) and the Build your own guide.

**Lessons.** Change 077 added a Downloads page with a zip of every skill while this change was being written; the
merge withdrew that zip, because it is the same duplication. The site check is held by release (`since`), so a change to what the page offers needs its own `since`
line; without it, the check would fail every host still serving 0.30 or earlier.

**Verdict.** Read on 22 December 2026 from the live site and the releases; released as 0.31.0 at 20:50 UTC on 20
December. The hypothesis held. The front page and the Downloads page link to the ontology site and offer the wizard
skill alone, the withdrawn zips answer 404, and neither 0.31.0 nor 0.31.1 carries an ontology skill among its files.
The kill condition did not arise: nobody has reported an AI app that could take the skills only from a release here.
