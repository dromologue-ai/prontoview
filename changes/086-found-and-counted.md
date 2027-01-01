# 086 The site found and counted

Tier: small. 28 December 2026. Spec 012-releases-and-ci (R-18 added). Released as 0.37.0.

## Scope

**Problem.** ProntoView's site was in no sitemap, named no preferred address although the same pages also answer at
GitHub Pages' own address, and showed no picture when shared. Its title did not say that a visitor can edit an ontology
online. Nobody could tell whether the site was visited.

**Hypothesis.** If each page says what it is and where it lives, and visits are counted as the rest of dromologue.ai
counts them, then search engines can offer the editor to people looking for one, and its owner can see whether they come.

**In.** A title, description, preferred address and sharing details on every page; a sitemap; Google Analytics on the
site's own pages with the visitor's consent. **Out.** The viewer: people open private work in it, so it carries no
analytics. The robots.txt that names the sitemap belongs to the host's own site.

**Would be wrong if**: a visitor were counted before accepting where the law asks for consent; a copy of the site
elsewhere counted its visitors here; or the viewer sent anything to anybody.

**Builds on**: change 061 (the site), change 079 (its look). **Extends**: `tools/official_site.py`.

## Oracle

In `tests/test_official_site.py`: every page is read for its title, description and address (planted: an address left
out, the GitHub Pages address, a shared title), and the sitemap is compared with the pages written. A real browser opens
the site at dromologue.ai and at another address, declines, accepts and chooses again, and then opens the viewer. The
release check finds a planted old script and a missing sitemap.

## Specify

R-18, its register row and its acceptance row.

## Ship

`tools/site/analytics.js` and `tools/site/share.png` are copied into the site, and `release.json` holds their digests and
the sitemap's. The question is kept under the name dromologue.ai already uses, so a visitor who has answered there is not
asked again. The version moves to 0.37.0 in the package, the skills pack, the page and the install lines.

**Verdict.** Read on 30 December 2026; released as 0.37.0 at 11:44 UTC on 28 December. What the change had to guard
against has not happened: the release's 540 tests passed, the check of the live site passed after the release, and the
39 tests of `tests/test_official_site.py` pass again on the main branch at 0.48.0, so nobody is counted before
accepting, a copy elsewhere counts nobody, and the viewer sends nothing. Whether search engines now offer the editor,
and how many people come, is not settled: two days are too few, and those figures are in the search engines' and the
analytics service's own reports, which no check here reads. The next Scope, if one is wanted, starts from those
reports.
