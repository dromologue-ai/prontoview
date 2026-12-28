# 096 The introduction gives the perspectives

Tier: small. 28 December 2026. Spec 012-releases-and-ci (R-14 modified).

## Scope

**Problem.** The viewer opens an ontology on its concepts and shows it in five perspectives (change 094), but the
introduction, which most people read first, named only things, links, details and rules. A reader went from the guide to a
page whose first view it had not explained.

**Hypothesis.** If the introduction names the concept among an ontology's parts, and gives the five perspectives in the
viewer's order and words, then a reader meets nothing in the viewer that the guide did not prepare them for.

**Would be wrong if**: the guide and the viewer could give different perspectives, or a different order, without a check
failing.

**Builds on**: changes 068 (the introduction) and 094 (the concepts come first).

## Oracle

`tests/test_official_site.py::test_the_introduction_gives_the_viewers_perspectives` reads the perspectives from the viewer's
own source and holds the guide's table to them. The planted defects are a perspective left out and two in the wrong order.

## Specify

R-14, with its row of evidence.

## Ship

`docs/introduction.md` alone; no code changes, so no release is made for it. The guide reaches the site with the next
release, and is read on GitHub until then.
