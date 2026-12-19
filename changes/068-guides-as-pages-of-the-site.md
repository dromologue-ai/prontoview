# 068 The guides as pages of the site, and an introduction to ontologies

Tier: small. 19 December 2026. Specs 011-hosted-and-published-views (H-05 changed) and 012-releases-and-ci (R-14 changed). Released as 0.27.0.

## Scope

Two things, both about the guides a visitor to ProntoView's own site reads.

- **Guides as pages.** The front page of the site and the viewer's Build your own panel linked each guide to its Markdown file on GitHub, so a visitor left the site for a code host to read it. Each guide is now a page of the site, `guides/NAME.html`, in the site's own style, with a list of them at `guides/`. The release writes them from the Markdown of the commit it releases, so a page cannot differ from its file. A link from one guide to another leads to its page, a picture is copied beside the pages, and a link to any other file of the repository, such as the README or a specification, leads to that file at the release's tag. Each heading carries the anchor GitHub gives it, so a link written for the repository finds the same heading on the site. Raw HTML in a guide is shown as text, never as markup, and a link with a script address is not made live. The viewer's panel links the same pages on the site, so a local copy of the viewer opens them too. `release.json` names the SHA-256 of each page, and the check that ends each release fails unless the live site serves exactly those pages.
- **An introduction to ontologies.** A new guide, `docs/introduction.md`, says for someone meeting ontologies for the first time what an ontology is (things, links, details and rules), the five ways it keeps an agent from guessing, the open and closed worlds of OWL and SHACL, how to design one, and the open standards it is written in. It is first in every list of guides and has its own button on the front page.

Would be wrong if: the front page or the panel linked a guide's Markdown on GitHub; a guide's page differed from its file at the release; a link between guides led off the site or to a page that does not exist; a guide's raw HTML became markup; or the live site served an old guide page without the release's check failing.

Builds on: changes 059 and 061. Extends: `tools/official_site.py`, `client/src/guide.ts`, `README.md`; adds `docs/introduction.md`; adds `markdown-it-py` 4.4.0, pinned, to the `dev` extra, which only the release's site step and the tests use.

## Oracle

- `tests/test_official_site.py::test_the_site_is_this_release`: the front page lists every guide as `guides/NAME.html` and names no Markdown on GitHub; `release.json` holds each page's digest.
- `::test_every_guide_is_a_page_of_the_site`: each page is in the site's style and names its source at the tag; every anchor in it exists, every link to another guide leads to a page that exists, and every other Markdown link leads to a file of the repository at the tag. The skill's front matter is not shown.
- `::test_a_guide_is_data_never_markup`: planted, a guide carrying a `<script>` element and a `javascript:` link; the page shows the element as text and makes no such link.
- `::test_the_introduction_is_a_guide_and_the_viewer_links_the_site_pages`: the introduction comes first, and every guide the panel links is one the site writes.
- `::test_each_planted_difference_is_found`: planted, an old guide page and a missing guide page; the check names each.
- `tests/test_look.py::test_the_menu_is_prontoview_s_own_three_sites_and_a_host_frame_is_not_drawn`: the page names `https://dromologue.ai/prontoview/` exactly once, for the guides, and still refuses any other dromologue.ai address beyond the menu's and the vocabularies' (planted: `https://dromologue.ai/elsewhere/`).
- `tests/test_guide.py::test_a_visitor_finds_the_guide_and_builds_an_ontology_in_words`: in Chromium, the panel's guides are pages of `https://dromologue.ai/prontoview/guides/`, starting with the introduction (it asserted GitHub addresses before this change, which the new assertion refuses).

## Lessons

- A guide written for GitHub carries GitHub's conventions: anchors made from its headings, links relative to its folder, and links to files that are not guides. Rendering it elsewhere keeps working only when all three are carried over, so the test follows every link and anchor of every page rather than sampling one.
- The first full run failed one test: the page may name no dromologue.ai address but the menu's (change 028), and the panel's guide links named ProntoView's own site under it. The rule's aim is that the menu names no site but ProntoView's own three; ProntoView's own site is the one place every ProntoView link now leads, so the test allows that one address, once, and keeps refusing any other.
- The renderer is a pinned dependency of the release step alone, not of the package: the page a person installs is unchanged, and the release's site step runs with the `dev` extra it now needs.

## Specify

Spec 011: H-05 changed. Spec 012: R-14 changed, with its acceptance row. The README lists the introduction and points to the guides on the site.

## Ship

Released as 0.27.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to it. `npm run build` rebuilt the page.
