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
a way back led to another site or ran script, however it was written; a page of another site could show a host's view,
or the host's own could without being allowed; a published site that sets no limit went blank where it is framed today; the
compact form could not be worked by keyboard; or an address that uses none of this opened otherwise than before.

**Builds on**: change 039 (every view has an address), change 067 (the link back to the site) and change 098 (a drawing made
again keeps the keyboard's place).

## Oracle

`tests/test_arrival.py`, which runs `tests/browser/arrival.cjs` against a host that allows framing and one that does not, a site
of another origin, published sites with each limit and with none, and the local server. Planted: an item forty steps from the others; items that do not
exist, one of them holding markup; more items than are read; 27 return links that could leave the site or run script; a frame
of the site's own inside another site's page; a sandboxed frame; and settings that would open framing to other sites.

## Specify

The four requirements with their evidence, tasks and register rows, and two new parts of `docs/hosting.md`: linking from your
own pages, and showing the view inside your own page.

## Ship

`arrival.ts` reads and judges what an address says of how the reader came. The drawing takes the items named (`with`) and places
them before it fills the rest, in the reading code and in the browser's copy of it. `ReadOnlyViewer` gives the headers to send.

**A published site keeps its default.** A published site is plain files on somebody else's server, with no header to refuse a
frame, and any page may frame it. That stays so, because sites that rely on it would otherwise go blank on an upgrade. A
publisher may now set a limit, `--framing none` or `--framing same-origin`, which the page keeps itself.

Lessons, each now held by a test:

- **In the drawing is not in sight.** Every item was drawn and marked, and one lay under the zoom buttons and another under the
  strip at the drawing's foot. The first view now keeps marked items clear of both, and the test measures it.
- **The page nearest is not the only page round a frame.** A site's own page may itself be framed by another site, so every page
  outward is asked, as a browser does for the header.
- **A test's own server is held to the rules too.** The code scan refused the site these tests put up, because it made file paths
  and a header out of the address asked for. It now lists its files first and only looks an address up, and a test asks it for
  files outside its folder.

**Verdict.** Read on 31 December 2026; released in 0.48.0 at 16:46 UTC on 29 December, because 0.47.0 was never published
(change 102). The hypothesis held as far as its tests reach. The release's 760 tests passed before it was published, and
the 13 tests of `tests/test_arrival.py` pass again on the main branch at 0.48.0: every item named is in sight, a way back
leads nowhere else, and only the pages a host allows may frame its view. None of the things that would have shown the
change wrong has been seen, and no issue has been reported. No site's use of these addresses has been observed yet; the
first one to use them is the next thing to learn from.
