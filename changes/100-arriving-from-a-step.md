# 100 Arriving from a step of another page

Tier: medium. 29 December 2026. Specs 005-views-and-layout (V-65 new) and 011-hosted-and-published-views (V-66 to V-68 new).
Released as 0.47.0.

## Scope

**Problem.** A site explains a process step by step on its own page and links each step to the item in ProntoView it touched,
using the addresses of change 039. A step often touches several things at once, and an address could name one. The reader was
then sent back to the site's front page, not to the step they had left. And the view could not stand beside the step, because
no page may frame it.

**Hypothesis.** If an address can name several items and the way back, and a host can let its own pages frame a compact form of
the view, then a reader sees all a step touched without losing their place, and no other site gains any hold over them.

**Would be wrong if**: an item named was missing from the drawing or its words, or one the source does not hold hid the others;
a way back led to another site or ran script, however it was written; a page of another site could show the view, or the
host's own could without being allowed; the compact form could not be worked by keyboard; or an address that uses none of this
opened otherwise than before.

**Builds on**: change 039 (every view has an address), change 067 (the link back to the site) and change 098 (a drawing made
again keeps the keyboard's place).

## Oracle

`tests/test_arrival.py`, which runs `tests/browser/arrival.cjs` against a host that allows framing and one that does not, a site
of another origin, two published sites and the local server. Planted: an item forty steps from the others; items that do not
exist, one of them holding markup; more items than are read; 27 return links that could leave the site or run script; a frame
of the site's own inside another site's page; a sandboxed frame; and settings that would open framing to other sites.

## Specify

The four requirements with their evidence, tasks and register rows, and two new parts of `docs/hosting.md`: linking from your
own pages, and showing the view inside your own page.

## Ship

`arrival.ts` reads and judges what an address says of how the reader came. The drawing takes the items named (`with`) and places
them before it fills the rest, in the reading code and in the browser's copy of it. `ReadOnlyViewer` gives the headers to send.

**A published site now refuses frames.** The local server always did, by a header. A published site is plain files on somebody
else's server, and until this release any page could frame it. It now looks for itself and refuses, unless it was published with
`--framing same-origin`. Someone who frames a published site today needs that option, and pages of the same origin.

Lessons, each now held by a test:

- **In the drawing is not in sight.** Every item was drawn and marked, and one lay under the zoom buttons and another under the
  strip at the drawing's foot. The first view now keeps marked items clear of both, and the test measures it.
- **The page nearest is not the only page round a frame.** A site's own page may itself be framed by another site, so every page
  outward is asked, as a browser does for the header.
