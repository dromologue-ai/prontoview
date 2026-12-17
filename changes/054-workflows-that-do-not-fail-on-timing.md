# 054 Workflows that do not fail on timing

Tier: small. 17 December 2026. Specs 011-hosted-and-published-views (R-06 changed, evidence added) and 005-views-and-layout (V-18 changed, evidence added). Not yet released.

## Scope

Makes true that the site and release workflows fail only on a real fault. Three causes were found in their history:

- **The site check clicked a page that was still redrawing.** After choosing a source, the check waited for something already true, such as a table with rows, and went on while the source's starting term was still on its way. When that answer arrived it redrew the detail panel, taking away the Create panel or a picture node the check had just reached. Against the live site this failed about one run in four, as the site run of 17 December did. The check now counts the page's requests and, before each step that acts on what a source shows, waits until none has been in flight for half a second and nothing is marked `aria-busy`. Playwright's own `networkidle` was not enough: it describes the page's first load and passes at once afterwards.
- **A fix to the check could not reach the site.** The site serves whichever release Pronto last deployed, and change 019 ran that release's own copy of the check. A fault in how the check drives the page was therefore never fixed for an older release. The workflow now runs main's check and tells it which release is served; a check added from now on names the release it starts at (`since('v0.21.0')`), and a release older than v0.16.0, the oldest the check knows, is refused with that reason.
- **Publishing a release failed when GitHub's API answered 500**, as it did for v0.20.0. The publish step now tries up to four times. A retry first looks for the release a half-finished attempt may have left, and then only uploads the files to it.

The page had the same fault the check tripped on: opening the Create panel did not count as a focus asked, so a focus answered after it replaced the panel. It now counts.

Would be wrong if: the check passed with a fault in the served page, the check failed on a slow but correct page, a release failed on one 500 from GitHub, or a late focus replaced the Create panel.

Builds on: changes 019 and 048. Extends: `tests/site/site.cjs`, `.github/workflows/site.yml`, `.github/workflows/release.yml`, `client/src/main.ts`, `tests/browser/latefocus.cjs`.

## Oracle

- `tests/test_site.py::test_the_site_check_waits_for_a_slow_site`: a stand-in host whose every focus answers 1.5 seconds late; the check passes, its draft vocabulary made.
- `tests/test_site.py::test_the_site_check_holds_a_release_to_the_checks_it_had`: told the site serves v0.16.0, the check passes and names it; told v0.15.2, it fails with the reason above.
- `tests/test_extensions.py::test_a_focus_answered_late_does_not_draw_over_the_create_panel`: with the start point answered two seconds late, the Create panel opened meanwhile is still shown afterwards. With the line that counts it as a focus taken out, it reads red.
- `tests/test_served_release.py::test_the_site_workflow_checks_with_the_served_release`: the workflow passes the served release to main's check and checks out no older copy.
- `tests/test_workflows.py::test_a_release_survives_a_failed_publish`: the publish step retries and uploads to a release a failed attempt left.
- Against the live site, which serves v0.16.0: the old check failed 3 of 14 runs, each at a click on a panel being redrawn; the new check passed 12 of 12.

## Specify

Spec 011: R-06 says the check is main's, holds the page to its release's checks, and waits for the page to settle; its acceptance row cites the new tests. Spec 005: V-18 adds the Create panel; its row cites the new test.

## Ship

Not released on its own; it goes out with the next version.
