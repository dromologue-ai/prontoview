# 061 ProntoView's own site

Tier: medium. 18 December 2026. Spec 012-releases-and-ci (R-14 added). Released as 0.25.1.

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

Spec 012: R-14 with its acceptance row and task T012; the register in `specs/README.md` lists it.

## Ship

Released as 0.25.1, so this release publishes the site the first time: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines move to it. GitHub Pages must be turned on for the repository with GitHub Actions as its source, a setting only the owner can change.
