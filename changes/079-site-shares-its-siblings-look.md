# 079 Fix: the site takes the look of its sibling site, in light and dark

Tier: small. 20 December 2026. Kind: bug fix, issue #58. Spec 012-releases-and-ci (R-14 changed). Released as 0.31.1.

## Scope

**Problem (#58).** ProntoView's site and its sibling, https://ontology.dromologue.ai/, were drawn in one look and had
drifted apart. The sibling follows the device's light or dark theme, sets its name in IBM Plex Mono capitals beside a
hollow orange diamond, underlines the current page in orange, and sets its eyebrows, headings, tables and footer one
way on a 960 pixel measure. ProntoView's site was light only, with its own masthead, rounded buttons and tables, an 880
pixel measure and a plain footer. Change 077 gave the site a masthead, but in the viewer's style rather than the
sibling's.

**Hypothesis.** If the site's stylesheet takes the sibling's tokens and rules value for value, and every page uses the
classes those rules style, the two sites read as one family in light and in dark, and a test that holds the tokens and
rules catches the next drift.

**In.** `STYLE` in `tools/official_site.py`, now the sibling's stylesheet with the few rules the site alone needs
(the front page's buttons, and the guides' code, pictures and quotations) set in its tokens; every page gains the skip
link, `main#main`, an eyebrow in place of the breadcrumb, the `lede` and the sibling's footer; the Downloads tables sit
in the sibling's `.table`; the tab's icon becomes the hollow diamond. **Out.** The viewer, which keeps its own look.

**Success.** The site's stylesheet carries every token and rule the test lists; every page uses the classes; every
text on its ground meets WCAG 2.2 AA in light and dark. **Kill.** If a page lost its masthead, menu or downloads, or a
pair fell below AA.

## Oracle

- `tests/test_official_site.py::test_the_site_shares_its_siblings_look`: the stylesheet carries the sibling's sixteen
  colour tokens in light and dark and twelve of its rules, copied from its stylesheet; four pages use the skip link,
  masthead, eyebrow and footer; nine text and ground pairs meet 4.5:1 on both sides. Planted: the light-only stylesheet
  the site had before is found to differ on every token and rule.
- The tests of change 077 still hold: every page carries the mark, the name, the menu and the icon, and the Downloads
  page lists every file.

## Specify

Spec 012: R-14 now says every page takes the sibling's look in light and dark; its acceptance row lists the new test.
Task T019.

## Ship

Released as 0.31.1: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill (1.3.5) and the Build your own guide. The page's script is rebuilt for the new `RELEASE`.

**Lesson.** Two sites drawn in one look will drift unless something holds them together. The sibling's tokens and
masthead rules are now written into a test here, so a change to this site's look that the sibling does not share fails,
and a change to the shared look has to be made in both places on purpose.
