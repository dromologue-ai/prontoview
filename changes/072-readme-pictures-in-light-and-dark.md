# 072 The README's pictures, in light and dark, held to the look they show

Tier: small. 19 December 2026. Spec 012-releases-and-ci (R-17 added). Released as 0.28.2.

## Scope

**Problem.** The README's three pictures were taken by hand in change 024 and never again. Since then the page gained
a plum masthead, perspectives apart from visualisations, VOWL diagrams, a menu in place of the row of buttons, a data
summary and a dark theme, and the contract moved from 1.2.1 to 2.0.0. A visitor to the repository saw a page that no
longer exists, and nothing noticed: no check tied the pictures to the page they claim to show. A reader whose GitHub is
dark was also shown only the light page, though the page now has a dark theme of its own.

**Hypothesis.** If one command takes every picture from the page as it is, in light and in dark, and a check fails
whenever the page's look changes after the pictures were taken, then the README always shows the current page, and a
reader sees it in the theme they read GitHub in.

**In.** `tools/readme_pictures.py` and its browser script `tools/readme_pictures.cjs`: build the Riverside Community
Pantry rota from the wizard's own step examples, serve it exactly as the wizard tells a person to, and take three views
in light and in dark at twice the density; `docs/images/pictures.json`, recording what they were taken from; the
README's three pictures as `<picture>` elements that offer the dark one to a dark reader; the check, run in CI by the
suite. **Out.** The guides' pictures on the site (no guide has one today); comparing pictures pixel by pixel in CI,
which would fail on any change of font rendering without the page having changed; a picture of the VOWL diagram on a
dark sheet, which the page does not draw (change 069).

**Success.** The README shows the 0.28.2 page in light and dark; the check passes on this change and fails on the build
before it; each planted fault is named. **Kill.** If GitHub did not honour the `<picture>` element's dark source in a
README, the dark pictures would be dropped and the record would say so. GitHub documents it, and it is in use widely.

**Constraints**: every picture has a text equivalent (principle V); source content is data, and the pictures show the
fictional pantry rota only, never client data; the tool needs nothing beyond what CI already has (Node with Playwright,
as the browser tests use).

**Practices.**

| Practice | On? | Signal |
|---|---|---|
| Conversation before the hypothesis | reduced | the request names the outcome: "update the pictures on the github site" |
| Approaches compared | on | three ways to keep pictures current are plausible |
| Second reader of the plan | off | reversible, no security or personal data, under a day |
| Vertical slices | off | one slice: the tool, the check and the README |
| Calls recorded, not stalls | on | built by an agent, unattended |
| Review by somebody who did not build it | on, before release | always |

**Calls recorded.** "The pictures on the github site" was read as the README's pictures on the repository's GitHub
page; ProntoView's own site shows none. The three views keep the subjects and the words of change 024's pictures,
taken from today's page: the Links perspective on Shift in VOWL, the rules of Shift and Volunteer in plain words, and
the sample records checked against the rules. Each picture is 1400 by 1260 CSS pixels, taller than before, because
the diagram now fills the height of the window below the views.

## Oracle

**Plan.** Three ways to keep the pictures current were compared. Taking them in CI on every release and committing
them needs a workflow that can write to the repository, which R-10 refuses. Comparing a fresh picture with the
committed one pixel by pixel fails on font rendering and anti-aliasing that differ between machines, so it would be
weakened or ignored. Recording the digest of the stylesheet and markup the pictures were taken from, and failing when
either changes, catches exactly the fault that happened (the look moved on and the pictures did not), runs in
a moment with no browser, and leaves the taking to one command. That way was chosen. The look is the page's stylesheet,
markup and script; the script names the release it belongs to, so that number is set aside before it is hashed, and a
release alone calls for no new pictures.

**Tests, written before the README changed.**

- `tests/test_readme_pictures.py::test_the_readme_shows_each_picture_in_light_and_dark_as_taken`: the check passes,
  and the README shows the three pictures, each with its dark one and its words.
- `::test_each_planted_fault_is_found`, on a copy of the repository: a picture with no dark one (as the README had), the
  light and dark swapped (each reader sees the other's page, read from the brightness of the page's ground in the
  picture itself), a picture with no words, a picture that does not exist, the stylesheet changed after the pictures
  were taken, a picture replaced by hand, and no record; each is named.
- `::test_the_record_names_every_picture_shown_and_the_whole_look`.
- `::test_the_tool_takes_every_picture_from_the_wizards_rota`: in Chromium, the tool takes all six into a folder of
  its own, each the right size, the light ones light and the dark ones dark, and writes no record there.

Seen red on the build before this change: the check named the missing record, the three missing dark pictures and the
three pictures of the old size.

## Specify

Spec 012: R-17 added, with its row in the acceptance table; task T015 done; the register gains R-17.

## Ship

`tools/readme_pictures.py take` rebuilt all six pictures from the 0.28.2 page and wrote `docs/images/pictures.json`.
The README's pictures are `<picture>` elements with a dark source. When a change touches `app.css` or `index.html`,
the suite fails until `python3 tools/readme_pictures.py take` is run and its pictures committed.

Released as 0.28.2: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill and the Build your own guide move to it, and the page is rebuilt.

**Lessons.**

- The first pictures were cut short: a full-page picture cannot be taller than the page, and the page is 1273 CSS
  pixels tall at a 1000-pixel window. The size check named it; the pictures are now 1260 pixels tall.
- A check that holds pictures to the look must hold all of the look. The first version held only the stylesheet,
  because the colours live there, though the words and layout the pictures show are drawn by the script.
- Change 071, merged first, moved CI's Playwright from the global packages to the browser tests' own lockfile, named
  by `NODE_PATH`. The tool looked only in the global packages, so in CI its browser test would have run a Playwright
  that is not there. It now takes `NODE_PATH` first, and its test passes the Playwright the other browser tests found.
- A picture taken just after a click showed the button hovered and focused. The tool now moves the pointer away and
  clears the focus before each picture.

**Review.** Before release the change was read by a reviewer who did not build it, given the diff, the record and the
repository's rules, who ran the checks and looked at all six pictures. Each finding was fixed at its cause, with a
planted fault that the check now names:

- High: the look held only the stylesheet and markup, but most of what the pictures show (the menu, the perspectives,
  the data summary, the words on buttons) is drawn by the page's script. A client change would have passed the check,
  which is most of the drift this change was made for. The script is now part of the look, with its release number set
  aside; planted, a changed script is named and a release alone passes.
- Medium: a picture written in another form (attributes in another order, a bare `<img>`) matched neither pattern and
  was passed over in silence. Any picture the check cannot read is now named.
- Medium: R-17 said a picture must be "the one the tool took", but the check can only show it is the one the record
  names. R-17 now says so, and that the pictures come from the wizard's rota is held by the tool's own browser test.
- Low: a record holding none of the look passed; an unreadable picture crashed the check; a server that never printed
  its address could hang the tool. Each is now named or stopped after a minute.
- Kept as they are: the right-hand panel runs past the bottom edge of two pictures, as it does on the page; the rules
  picture lists the archetype shapes the wizard adds, such as CourseUsual, which is what a person sees.

**Verdict, and the next Scope.** Read on 21 December 2026, two days after 0.28.2 was released at 20:57 UTC on 19
December from merge `91e6267`. The signal the hypothesis named was read from the repository's page and its history. GitHub
renders each of the three `<picture>` elements on the repository's page with its dark source in place, so the kill
condition did not arise and the dark pictures stay. The check did what it was made for: five later changes (074, 075,
076, 077 and the merge of 078) changed the page's script, and each one retook the pictures and committed a new
`docs/images/pictures.json` in the same commit, as the check requires. On `main` at `2bd6782` the check
passes and `ci` is green, and no failure has been recorded against 0.28.2. The hypothesis held. It leaves one thing
open: the verdict was written two days late, because "to be read after release" named no day and nothing that would
come back to read it. From now on a verdict that waits on later signal names the day it will be read.
