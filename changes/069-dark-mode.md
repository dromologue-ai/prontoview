# 069 A dark mode

Tier: standard. 19 December 2026. Spec 005-views-and-layout (P-10 and P-11 added, P-09 changed). Released as 0.28.0.

## Scope

**Problem.** ProntoView has one look, dark ink on a white workspace. A person who keeps their machine in dark mode, or
works in a dim room, opens it and meets a full screen of white, and the page offers them nothing but high contrast,
which is also light. The page should follow the theme the person's machine already asks for, and let them choose light
or dark for themselves, without losing any contrast or any meaning a colour carries.

**Hypothesis.** If the page draws every surface from colour tokens that each hold a light and a dark value, and follows
the device's theme unless the person chooses otherwise, then a person who prefers dark reads the whole page in dark at
WCAG 2.2 AA, with high contrast still on offer, and a person who prefers light sees exactly the look they had before.

**In.** Every surface of the page (the masthead, the menus, the panels, the tree, the radial picture, the map, the
table, the readings, the forms and the Build your own panel) in a dark theme; the theme the device asks for by default;
a choice of Device, Light or Dark in the actions menu, kept in this browser; high contrast in both themes; the local
server, the read-only web build hosts serve and a published static view alike.

**Out.** The diagrams of the perspectives (VOWL and UML) keep their light sheet in both themes. Their notations fix
their colours against white, and a person exporting or comparing a diagram expects the colours the notation names, so
the sheet is drawn light inside a dark page. A dark sheet for the diagrams is left for a later
change, once the verdict shows whether people want it. The typefaces, the layout and the light look are unchanged. No
theme is stored by the server or written beside a source.

**Success.** In Chromium with the dark preference, the page opens dark, and every visible piece of text on every
surface meets 4.5:1 against the ground it sits on; every token pair meets 4.5:1 in dark and in dark high contrast; the
choice of Light or Dark holds across a reload and Device hands back to the machine; the light look's tokens are exactly
those of before.

**Kill.** The change stops if a token pair cannot reach 4.5:1 in dark without changing the light look, or if the
picture, the map or the diagrams lose a colour's meaning in dark (a VOWL element no longer told apart, a mark no longer
seen), because then a dark page would read worse than the light one it replaces.

**Constraints**, each held by the constitution: every text and ground pair, and every pair in high contrast, meets WCAG
2.2 AA, and a test computes the ratios (principle V); every action has a keyboard path and high contrast is offered
(principle V); the page loads nothing from elsewhere and runs no inline script (principles IV and VIII), so the device's
theme is read by the stylesheet and the person's choice by the page's own script; a hosted or published view stays
read-only and keeps the person's choice only in their browser (principle VII).

**Practices.**

| Practice | On? | Signal |
|---|---|---|
| Conversation before the hypothesis | reduced | the request names the outcome; the boundary choices are recorded below as calls |
| Approaches compared | on | three ways to hold two palettes are plausible |
| Second reader of the plan | off | the change is reversible, touches no security or personal data, and costs under a day |
| Vertical slices | on | crosses the stylesheet, the page's script and the browser tests |
| Review focus | on | the stored choice is read back from the browser |
| Calls recorded, not stalls | on | built by an agent, unattended |
| Fresh context | on | built by an agent |
| Review by somebody who did not build it | on, before release | always |

**Calls recorded.** The request was "add a dark mode". The page follows the device by default because that is what a
person who keeps their machine dark expects on first opening; a choice in the menu covers the person who wants the
opposite of their machine. The diagrams keep a light sheet, as above. High contrast stays one switch and works in both
themes, rather than becoming a third theme.

Builds on: changes 023, 025 and 053. Extends: `src/prontoview/static/app.css`, `client/src/main.ts`,
`client/src/ring.ts`, `client/src/map.ts`, `tests/test_look.py`; adds `client/src/theme.ts`, `tests/browser/theme.cjs`,
`tests/browser/theme-hosted.cjs`, `tests/browser/contrast.cjs`, `tests/test_theme.py`.

## Oracle

**Obligations.** The applying set is every principle of the constitution that bears on the page's look; each selected
one has its check fixed before the behaviour was written, and each check was seen to fail on the build before this
change.

| ID | Principle | Obligation | Check | Seen red |
|---|---|---|---|---|
| OB-01 | V | Every text and ground pair meets 4.5:1 in dark, and 7:1 in dark high contrast where the light theme does | `tests/test_look.py::test_every_text_and_ground_pair_meets_aa_in_dark`, `::test_high_contrast_stays_light_on_dark` | yes: no dark values existed |
| OB-02 | V | Every visible text on every view meets AA against its ground, in a browser, in both themes and in high contrast | `tests/test_theme.py::test_the_page_follows_a_dark_device_and_every_text_meets_aa`, `::test_high_contrast_holds_in_dark`, `::test_a_light_device_sees_the_look_unchanged_and_may_choose_dark` | yes: the page stayed white on a dark device |
| OB-03 | V | The theme is chosen by keyboard, and says which is chosen | `tests/test_theme.py::test_the_theme_is_chosen_in_the_menu_by_keyboard_and_kept` | yes: no choice existed |
| OB-04 | IV, VIII | No inline script or style; nothing loaded from elsewhere | the page's content security policy, exercised by every browser test (a planted inline style in `theme.cjs` was refused by it, so the planted defect is set through the element's own style) | yes |
| OB-05 | VII | A hosted or published view keeps the choice only in the browser; the server stores nothing | `tests/test_theme.py::test_device_hands_back_to_the_machine_and_a_stored_value_the_page_never_wrote_is_ignored` | yes |

Excluded: principle VI (performance), because the change adds no work per frame; checked by the existing budgets.
Principles I to III and IX to X hold through the usual checks and are not changed.

**Plan.** Three ways to hold two palettes were compared. A second block of tokens under a `prefers-color-scheme` query,
written again under a class for a chosen theme, writes every dark value twice and lets the two drift. A second
stylesheet must be served and allowed by every host. Writing each token once as `light-dark(light, dark)` and letting
the root's `color-scheme` choose keeps one list, follows the device before any script runs, and lets a chosen theme be
one attribute, `data-theme`, on the root. That way was chosen. Every colour written directly in a rule became a token,
so that no surface could be left light; the diagrams' sheet, VOWL's and UML's colours, the heat map's shades and
shadows are the only colours written directly, and a test holds it so.

**Tests, written before the behaviour.**

- `tests/test_look.py::test_every_colour_token_has_a_light_and_a_dark_value_and_the_light_look_is_unchanged`: each
  token of the light look is written with a dark value, and its light value is exactly what it was.
- `::test_the_page_follows_the_device_unless_a_theme_is_chosen`: the root's `color-scheme` is `light dark`, and each
  chosen theme fixes it.
- `::test_every_text_and_ground_pair_meets_aa_in_dark` and `::test_high_contrast_stays_light_on_dark`: the ratios, with
  the focus ring at 3:1 against the dark ground.
- `::test_no_colour_is_written_outside_the_tokens_but_on_the_diagrams_sheet`: no rule outside the sheet writes a colour
  of its own.
- `::test_the_dark_checks_catch_a_failing_pair_and_a_stray_colour`: planted, the light plum on the dark ground (below
  4.5:1) and a panel given a white of its own; both are caught, and a shadow or a colour on the sheet is not.
- `tests/test_theme.py`, driving `tests/browser/theme.cjs` in Chromium: every visible piece of text on every view the
  first page offers (each visualisation, the table, the menu, the Build your own panel) is measured against the ground
  composed from its ancestors, on a dark device, on a light device, with Light chosen, with Dark chosen and with high
  contrast on; the light look's ground and ink are exactly white and `#1d1b19`; Light chosen by the keyboard holds
  across a reload and is kept in this browser; Device forgets it; the diagram's sheet and zoom buttons stay white.
  Planted: a heading set too dark for the dark ground, which the scan names, and a kept theme the page never wrote,
  which is ignored.

Seen red on the build before this change: all six browser tests and five of the six stylesheet tests failed (the
planted check passed, as a planted check should, since it tests the measure and not the page). On the light look the
same scan found no failure on any view, so the measure was shown to pass a page that meets AA before it was trusted.

## Specify

Spec 005: P-10 and P-11 added; P-07 and P-09 changed to name both themes; user story 5 gains three scenarios; SC-02
names both themes; the plan records the approaches compared; the register gains P-10 and P-11; task T027 is done, and a
dark sheet for the diagrams is listed as open.

## Ship

`app.css` writes each colour token as `light-dark(light, dark)` and sets `color-scheme: light dark` on the root, with
`:root[data-theme="light"]` and `[data-theme="dark"]` fixing it; high contrast does the same for its tokens, and its
masthead token moved into its one block. The colours written directly in rules (hover grounds, the tree's and the
ring's lines, the notice's and the remove button's borders, the map's labels, the masthead's rules and the menu's
ground) became tokens. A pressed perspective and the menu's paid link use the masthead's plum, which is the same colour
in light and stays dark in dark, rather than the plum of labels, which turns light. The diagram's pane is the light
sheet, and its zoom buttons keep their dark border. `client/src/theme.ts` reads the kept choice, sets `data-theme`, and
offers the three buttons, which `main.ts` places under High contrast; the menu stays open when one is chosen. `npm run
build` rebuilt the page.

Released as 0.28.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill and the Build your own guide move to it.

**Lessons.**

- The content security policy refused the test's first planted defect, an inline style sheet. That is the policy
  working; the defect is now set through the element's own style, which the policy allows to script.
- Several rules carried colours from an earlier, dark look that later rules overrode. They were never seen, so no test
  had held them; the stray-colour check now holds every rule, overridden or not.

**Review.** Before release the change was read by a reviewer who did not build it, given the specification, the plan
and the diff, who ran the checks and measured the page in Chromium. Each finding was checked against the page and
fixed at its cause, with a test that fails on the build before the fix:

- High: the data layer's focus, white on the dark theme's light green, measured 1.84:1. The scan never reached the data
  layer, because the source it opened had none. Fixed with `--green-fill`, which keeps the green of the light look in
  both themes; `tests/test_theme.py::test_a_hosted_data_source_is_read_in_dark_and_the_choice_stays_in_the_browser`
  scans a host's mapped data on every view with high contrast off and on, and names the 1.84:1 focus when the old rule
  is put back. The pair is in the stylesheet's pairs too.
- High: a hovered action, white on the dark theme's light orange, measured 2.09:1. The scan does not hover, and no pair
  held white on that orange. Fixed with `--gold-deep`; the pair is held, and a planted light orange is named.
- Medium: the radial picture's lines and plum dots, and the map's pale tiles, are drawn on a canvas the stylesheet
  cannot reach. Each now has dark colours; `tests/test_look.py::test_the_canvas_colours_are_seen_in_dark` holds every
  dot and line at 3:1 on the dark ground and every tile dark, and names the light colours as failing.
- Medium: the stray-colour check passed every rule naming VOWL, not only the sheet, so a VOWL node's border and the key's
  swatches kept a near-black edge on the dark ground, and an annotation link drew dark ink on a dark ground. The check
  now passes only the sheet and the heat map; those rules use VOWL tokens with a light edge in dark.
- Medium: high contrast in dark was scanned on one view; it is now scanned on every view, on the local page and the host.
- Medium: the planted pair tested the arithmetic, not the check; `failing_pairs` is now the check, and the plants are fed
  to it.
- Medium: the record claimed 0.28.0 before the version moved; it moves in this change.
- Low, kept for later: the scan does not read SVG text, generated content, hover or focus states; a chosen theme against
  the device may follow the first paint; the three theme buttons could be a radio group; a second tab does not see a
  choice made in the first until it reloads. High contrast's darker ink in light now reaches the heat map's numbers and
  the diagram's zoom buttons through `--sheet-ink`, as it did before.

**Verdict.** Released as 0.28.0 at 20:12 UTC on 19 December 2026; ProntoView's own site served it by 20:14, its
`release.json` naming the script built from the merge (SHA-256 `35971a8d…`). The signal the hypothesis named was read
from the live site, the published Calderbank view, in Chromium, with the scan of `tests/browser/contrast.cjs`: on a
dark device the page opened dark, offered Device, Light and Dark, and every one of 1,135 visible pieces of text on its
eight views, the menu and the Build your own panel met WCAG 2.2 AA, and 1,128 did with high contrast on; on a light
device the same views read exactly as before. The kill condition was not met. The hypothesis holds for what can be
read; whether people who prefer dark use ProntoView more cannot be read, since ProntoView records nothing about its
users, and is left open.

**The next Scope.** Two changes follow. The diagrams keep their light sheet in dark, the boundary this change drew;
a dark sheet whose colours keep VOWL's and UML's meanings is the next change to the look. And the scan reads neither
SVG text nor hover and focus states, which is where the review found both high findings; a scan that does is the next
change to the oracle.
