# 085 The practices as the example

Tier: small. 28 December 2026. Spec 012-releases-and-ci (R-14 changed). Released as 0.36.0.

## Scope

**Problem.** ProntoView's site opened first on Calderbank, a made-up firm with an ontology of some 3,800 terms and 35,714
statements of records. It showed that the viewer copes with size, but it was too complicated for a first look: a visitor
met thousands of terms from a firm that does not exist.

**Hypothesis.** If the viewer opens instead on the Dromologue practices, a small ontology whose records are nine
disciplines and 111 practices, then a visitor can read the whole example and see what an ontology is for.

**In.** The new example (`examples/practices/`), first in the viewer and on the Downloads page; Calderbank removed from
the site, its guides and this repository. **Out.** The tool library, which stays second; other sites that show a
Calderbank demo of their own, and the daily check of one of them (`tests/site/site.cjs`).

**Would be wrong if**: a statement were lost between the files and the site; a record broke the ontology's own rules; or
a visitor opened the example on a borrowed term rather than one of its own.

**Builds on**: changes 066 and 076 (one source for each example), and the start points of spec 013.

## Oracle

In `tests/test_official_site.py`: the published source holds every statement of its files, and its records meet its
rules (planted: the records left out, a practice with no discipline); no page, source or download of the site names
Calderbank; and in a real browser the viewer opens on the Discipline class, with 120 items behind the Data switch.

## Specify

R-14 names the new example. Its acceptance row names the new tests.

## Ship

The records carry each practice's title as its label and its statement as its definition, so that search finds a
practice by its words, and the ontology names Discipline as the place to start (`void:exampleResource`). Without that the
viewer opened on PROV's Activity, a borrowed class. The kit's archetypes are joined in because the ontology imports them:
without them the page reported the archetypes' `typeName` as a property nobody defined.

The benchmark ontologies that hold the performance budgets are made by `prontoview large`, not taken from Calderbank, so
no budget changes. The version moves to 0.36.0 in the package, the skills pack, the page and the install lines.

**Verdict.** Read on 30 December 2026; released as 0.36.0 at 11:27 UTC on 28 December. The hypothesis held in part.
The example was small enough to read whole, and none of the faults that would have shown the change wrong arose: the
release's 536 tests passed and so did its check of the live site. But it did not show plainly what an ontology is for,
because it mixed a framework of terms with one use of it, and a visitor could not tell the two apart. Change 101 is
the next Scope that came of this: from 0.48.0 the framework alone is the first example, and this one is removed.
