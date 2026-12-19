# 067 The title links back to the site

Tier: small. 19 December 2026. Spec 011-hosted-and-published-views (V-07 changed). Released as 0.26.1.

## Scope

On ProntoView's own site the viewer sits at `/prontoview/viewer/`, and its masthead shows the ProntoView title. Clicking the title did nothing but open the small menu of three sites, so a visitor had no plain way back to the site's front page except the smaller link in the banner. The owner asked that a click on the title return to the site.

The host already names its own site to the page (V-07): the official site names `../`, its front page, and a host such as Pronto names its own page. The title is now a link to that same address. Where the host names no site, as on a person's own machine or a site published with no `--home`, the title stays as it was and is not a link, so the build still names no address but the three in its menu. The menu still opens on hover, on focus and from the small button beside the title.

Would be wrong if: a click on the title on the official site did not land on its front page; the title became a link where no host named a site; or the title's link took any address the page does not already accept for the link home (only a relative or http(s) one).

Builds on: changes 028 and 061. Extends: `client/src/main.ts`.

## Oracle

- `tests/test_official_site.py::test_a_visitor_opens_calderbank_first_and_then_its_records`: in Chromium, the masthead's title is a link to `../`, and a click on it lands on `/`, whose heading is ProntoView. Before the code changed, the click found no link and the run timed out, which the test refused.
- `tests/test_publish.py::test_a_plain_file_server_shows_the_published_sources_and_their_faults`: a site published with no home shows the title as plain text, not a link.
- `tests/test_look.py::test_the_menu_is_prontoview_s_own_three_sites_and_a_host_frame_is_not_drawn` still holds: the build names no other address on the three sites.

## Lessons

- The address for the title was already passed, checked and shown as the banner's link home. Reusing it kept the change to the page alone, with no new setting for a host and no new address in the build.

## Specify

Spec 011: V-07 changed, with task T015 and its acceptance row.

## Ship

Released as 0.26.1: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to it. `npm run build` rebuilt the page; `tools/builder_kit.py --lock` relocked the skills.
