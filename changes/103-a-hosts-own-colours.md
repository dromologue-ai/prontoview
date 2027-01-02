# 103 A host's own colours

Tier: medium. 1 January 2027. Spec 011-hosted-and-published-views (V-69 to V-71 new) and 005-views-and-layout (P-10
and P-11 changed). Released as 0.49.0.

## Scope

**Problem.** A site that shows ProntoView inside its own pages has a look of its own, and the view keeps ProntoView's plum bar
and its orange and plum tints whatever stands round it. The only way to change them was to restyle the page from outside,
which breaks without warning when the stylesheet changes.

**Hypothesis.** If a host can name the few colours a look is made of, and ProntoView works out the rest and refuses what could
not be read, then the view sits in any site, every text on it still meets WCAG 2.2 AA, and nothing that carries meaning moves.

**Would be wrong if**: a page with no look differed from the one before, but for its dark drawings, now white; a look was taken in which some text, in some view,
could not be read; a colour of a notation or a status mark changed; some surface kept ProntoView's own orange or plum; a
person could no longer have the light page, the dark page or high contrast; or something other than a colour reached the page.

**Builds on**: change 069 (every colour of the page is a token with a light and a dark value) and change 100 (a host's own
pages may frame the view).

## Oracle

`tests/test_host_look.py`. It works out the colours of four thousand looks drawn at random: each is refused, or every pair of
text and ground in it meets AA. It then runs `tests/browser/look.cjs` on a dark look and a light one, on a host that runs the
reading code and on a published site, each on a device that asks for the other scheme. Planted: text, accent, panel and ground
that cannot be read; one grey just under the line and one just over; a scheme that is not the colours' own; values that are
not colours, on the host's side and in the page; a heading too dark for its ground; and a page with no look, on which
the search for ProntoView's own colours must find them.

## Specify

The three requirements with their evidence, tasks and register rows; P-10 says what a host's look does to the person's choice
of theme; and a part of `docs/hosting.md`, "Giving the page your own colours".

## Ship

`look.py` checks a look and works out a value for each token it changes. `ReadOnlyViewer(look=...)` gives it with the answer
about the session, and `ReadOnlyViewer.page` is the page with the look in it. `prontoview publish --look PART=VALUE` writes it
in the page. `theme.ts` puts the values on the page, where the scheme in force is the host's and high contrast is off.

**One accent.** ProntoView draws its actions in orange and its labels in plum. A look has one accent, which takes both places.

**The person's choice stands.** A look is made for one scheme. A person who chooses the other, or high contrast, has
ProntoView's own colours for it, because a host's colours cannot be trusted to be read there.

**Whatever is drawn is drawn on white.** The diagrams always were, because VOWL 2 and UML fix their colours against it. The
picture of the data, the map and the drawings of answers were dark in the dark theme; they are now white in every theme and
every look, so a reader sees one sheet whichever drawing they choose. Inside a drawing every token takes its light value. In a
look the accent there is the host's, deepened as far as white needs.

Lessons, each now held by a test:

- **A pair can hide behind a shared colour.** The data layer's focus wrote its name in the colour meant for text on the accent.
  Both were white, so no check could tell them apart until an accent needed black. It has a token of its own now.
- **A colour can be the only edge.** With a bar as dark as the page, the bar had no edge and the pressed perspective, drawn in
  the bar's colour, could not be told from the others. A look gives the bar a line and what is pressed the accent.

**Verdict.** Read on 2 January 2027; released as 0.49.0 at 01:07 UTC on 1 January. The hypothesis held as far as its tests
reach. The release's 789 tests passed before it was published, its check of https://prontoview.ai/ found no problem, and
the 29 tests of `tests/test_host_look.py` pass again on the main branch at 0.49.0: of the looks drawn at random each is
refused or can be read, the dark look and the light one show none of ProntoView's own orange or plum, and a person can
still choose the other scheme or high contrast. None of the things that would have shown the change wrong has been seen,
and no issue has been reported. No site's use of a look of its own has been observed yet; the first one is the next thing
to learn from.
