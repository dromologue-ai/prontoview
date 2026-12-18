# 061 ProntoView's own site

Tier: medium. 18 December 2026. Spec 012-releases-and-ci (R-14 added); spec 005-views-and-layout (V-18 changed). Released as 0.25.3.

## Scope

Makes true that ProntoView has its own site, reached at `https://dromologue.ai/prontoview/`, that can never differ from the repository's latest release, because only a release publishes it and the release fails unless the live site serves exactly what it built.

- **The gap.** ProntoView had no site of its own. People met it through hosted copies that implementers run, each taking releases on its own schedule, so what a visitor saw could lag the latest release.
- **The site.** `tools/official_site.py write` builds it from the commit released: a front page naming the release, its install line, the skills it carries and its guides at its tag; the viewer, a published view (`prontoview publish`) of the builder kit's fictional tool library and its records; and `release.json`, naming the release and the SHA-256 of the viewer's script and of each skill.
- **Publishing.** The release job writes the site and uploads it as the Pages artifact. Once the release is published, the `site` job deploys it to GitHub Pages; it can write only the site and runs no project code, so the hardening of change 032 holds. The address under dromologue.ai forwards to the Pages site.
- **The check.** A read-only `site-check` job fetches `release.json`, the viewer's script, each skill and the front page from both addresses, retrying for up to five minutes while the deploy spreads, and fails the release on any difference.
- **No timer.** Nothing publishes or checks the site except a release.

Would be wrong if: the live site could serve a viewer, a skill or a front page other than the latest release's with no failing run, or the site job could run project code with write access.

Builds on: `prontoview publish` (change 027), the release workflow (changes 026, 032, 054), the skill zips (change 024), Build your own (change 059). Extends: `.github/workflows/release.yml`, `tools/official_site.py` (new), `README.md`, spec 012.

## Oracle

- `tests/test_official_site.py::test_the_site_is_this_release`: the written site names this release, links the viewer, Build your own, every skill and guides that exist at this tag, and publishes both example sources.
- `::test_a_site_serving_the_release_passes_the_check` on a local server, and `::test_each_planted_difference_is_found`: an old viewer script, a missing skill, another release named, no `release.json`, an old front page.
- `::test_the_release_publishes_and_checks_the_site`: the jobs, their permissions, the check's `pipefail` and both addresses, and no schedule. `::test_the_check_needs_nothing_but_the_standard_library`, since the check runs with nothing installed.
- `tests/test_workflows.py::test_the_workflows_are_hardened` allows the site job its two permissions only while it runs nothing but the deploy; a planted step that runs project code there is caught.

## Specify

Spec 012: R-14 with its acceptance row and task T012; the register in `specs/README.md` lists it. Spec 005: V-18 now says the diagram is busy until the last diagram asked is drawn, and the detail panel is busy while a source opens.

## Fixed on the way

- **The failure.** `tests/test_personal.py::test_a_person_marks_terms_in_the_page` failed in continuous integration: the box of a diagram shape it had just found was empty, because the shape had been taken out of the page.
- **Root cause.** Going back to the picture from the table shows the picture drawn before at once, then asks for a new one and replaces every shape when it arrives. Nothing in the page said a new picture was on its way, so the test, and a person's pointer, could take hold of a shape that was about to be replaced. On a slower machine the new picture landed between finding the shape and measuring it.
- **Seen on main too.** The same test failed the same way on main after the readable-diagrams change (062), so its release 0.25.2 never went out; this release carries that change with the fix.
- **The fix.** The diagram carries `aria-busy` from the moment a picture is asked until the last one asked is drawn, as the detail panel has since change 048. The test waits for it to clear before it acts.
- **The test that would have caught it.** The same test now answers the diagram slowly on purpose and requires the diagram to say it is busy meanwhile; with the old page it fails every time, not one run in many.
- **A second failure, the same kind.** `tests/test_extensions.py::test_the_page_offers_every_new_reading` then failed: it changed the address to another source, found an edit form, opened it, and the form vanished. Changing only the part after `#` does not reload the page, so the previous source's term stayed in the detail panel, not marked busy, while the new source opened; the test opened that old term's form, and the new term replaced it. The detail panel is now busy from the moment a source starts opening until its first focus is shown. The test answers slowly on purpose and requires the panel to say it is busy; with the old page it fails every time. It now waits for the panel to be ready and to show the term asked.
- **Lesson.** Any part of the page that redraws from an answer must say it is busy until it has drawn, and a browser test must wait on that signal, never on the first matching element, which may belong to the drawing being replaced.

## Ship

Released as 0.25.3, so this release publishes the site the first time: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines move to it. GitHub Pages must be turned on for the repository with GitHub Actions as its source, a setting only the owner can change.
