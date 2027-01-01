# 092 An address of its own

Tier: medium. 28 December 2026. Spec 012-releases-and-ci (R-21 added; R-14 and R-18 modified). Released as 0.40.0.

## Scope

**Problem.** ProntoView's site was served as a part of another site, at `dromologue.ai/prontoview/`. The owner asked on
28 December 2026 that it have its own address, `prontoview.dromologue.ai`, and that every link lead there.

**Hypothesis.** If every page, link and check names the new address, and the editor brings across what a visitor's browser
kept at the old one, then the site moves and nobody loses work.

**Would be wrong if**: a draft made at the old address could not be found at the new one; one made at the new address was
written over; another site could read a visitor's drafts; a key to an account left the address it was given to; or a page
named the old address as its own.

**Builds on**: changes 061 (the site), 086 (preferred addresses, visits counted), 087 (drafts in the browser's database),
089 (the editor) and 090 (saving, whose client document follows the site's address).

## Oracle

`tests/browser/moved.cjs`, judged by `tests/test_official_site.py`, with both addresses answered from the built site and
the faults that R-21's evidence lists.

## Specify

R-21, its register row and evidence. `robots.txt`, which counts only at the top of an address, now names the sitemap. R-14's check of the live site and R-18's preferred address name the new address. The
choice about analytics is asked again, because a browser keeps it by address.

## Ship

`SITE` in `tools/official_site.py` and the links that repeat it. A browser keeps drafts by address, so a forward alone
would strand them: `tools/site/moved.js`, on the editor's page, asks `handover/` at the old address for them. The two
addresses are parts of one site to a browser, so it lets the old one read its own store while framed by the new one.

The old address keeps serving its copy until this release is out, then forwards everything but `handover/`. Until it does,
work made there is still brought across on the first visit to the new address.

Lessons: a test that looks for an address anywhere in a text would also pass on a longer, wrong one (CodeQL found it), so the
release test now compares the whole list of addresses that the release checks. And the browser test read the page as soon as the move was recorded, while the page was still about to load again to
show what it brought, and failed now and then. A test of something that ends in a reload waits for a load that began after
it. It then passed twenty runs of twenty.

**Verdict.** Read on 30 December 2026; released as 0.40.0 at 13:46 UTC on 28 December. The hypothesis held for this
move: the release's 570 tests passed, the check of the live site at the new address passed after the release, and none
of the faults that would have shown the change wrong was seen. The way it carried work across depended on the old and
new addresses being parts of one site, so it could not serve the next move, to another domain. Change 099 is the Scope
that came of this, and its test, which brings across what was made at both old addresses, passes on the main branch at
0.48.0.
