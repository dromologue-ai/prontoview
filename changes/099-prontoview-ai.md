# 099 The site at prontoview.ai

Tier: medium. 29 December 2026. Spec 012-releases-and-ci (R-22 added; R-21 rewritten; R-14 and R-18 modified). Released as 0.46.0.

## Scope

**Problem.** ProntoView has a domain of its own, `prontoview.ai`, and the owner asked on 29 December 2026 that the site move
there from `prontoview.dromologue.ai` and that every link lead there.

**Hypothesis.** If every page, link and check names the new address, and a visitor with work at an old address is shown it
and brings it across with one press, then the site moves and nobody loses work.

**Would be wrong if**: a draft made at either old address could not be found at the new one; one already at the new address
was written over; another site could read a visitor's drafts, or put its own there; a key to an account left the address it
was given to; or a visitor with nothing to bring was stopped on the way.

**Builds on**: changes 092 (the move before this one), 087 (drafts in the browser's database) and 090 (saving, whose client
document follows the site's address).

## Oracle

`tests/browser/moving.cjs`, judged by `tests/test_official_site.py`, with the three addresses answered from the built site
and the faults that R-22's evidence lists.

## Specify

R-22, its register row and evidence. R-21 now says only what the first address's handover page does. R-14's check of the live
site and R-18's preferred address name the new address.

## Ship

`SITE` in `tools/official_site.py` and the links that repeat it. Change 092 asked the old address for a visitor's work from a
hidden frame. That worked because the two addresses were parts of one site. `prontoview.ai` is another site, and
browsers keep a separate, empty store for a frame of another site, so the same page would have answered that there was
nothing to bring. Two windows the person can see each read their own store, and may pass a message to each other. So
`tools/site/moving/` is one page for both ends, and `came.js` leads to it from the editor's start page.

The old address keeps serving its copy until this release is out, then serves `moving/` in place of `editor/` and
`viewer/` and forwards the rest. The first address's handover page keeps naming the second, since only that one can ask.

People who had signed in sign in again; what they saved is in their account.

Lesson: a way to carry work that depends on two addresses being one site ends when either changes its domain. A test now
fails if the handover page is made to name an address that no browser would let ask it.

**Verdict.** Read on 31 December 2026; released as 0.46.0 at 11:29 UTC on 29 December. The hypothesis held as far as its
tests reach. The release's 750 tests passed before it was published, its check of https://prontoview.ai/ then found no
problem, and so did the same check for 0.48.0. The 39 tests of `tests/test_official_site.py`, the move between addresses
among them, pass again on the main branch at 0.48.0. None of the things that would have shown the change wrong has been
seen, and no issue has been reported. Whether a visitor has brought work across from an old address is not known, since
nothing counts it.
