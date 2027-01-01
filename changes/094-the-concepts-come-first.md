# 094 The concepts come first

Tier: medium. 28 December 2026. Spec 005-views-and-layout (V-61 to V-64 added; V-44 and V-50 modified). Released as 0.42.0.

## Scope

**Problem.** An ontology written as the ontology skills teach has its concepts first: the headings and areas its things are
gathered under, and its lists of values. The viewer was poor at showing them. They were drawn only with the classes among
them, folded away behind signs; their outline was in letter order, with no meanings; a value that only says which scheme it is
in stood loose; and an ontology opened on its classes, although people find their way in by its areas. The viewer also did not
know two things the skills write: the colours of `dmo:archetype`, and the bounded context `so:Context`, which it took for a
record.

**Hypothesis.** If the concepts are a perspective of their own, first in the order concepts, vocabulary, hierarchy, links and
rules, and an ontology that has areas opens on them, then the viewer reads in the order the skills build in, and a person sees
what an ontology covers before meeting any class.

**Would be wrong if**: a class were drawn among the concepts; a concept a source declares were missing from the drawing or the
outline; the page read a draft differently from the server; an address from before opened somewhere else; or a large scheme took
more than a second to list.

**Builds on**: changes 049 and 052 (the taxonomy), 060 (perspectives) and 062 (folding).

## Oracle

`tests/test_concepts.py` with `tests/browser/concepts.cjs`, on a made-up garden that holds the shapes easy to get wrong: values
with only `skos:inScheme`, an area under another ontology's heading, an area under two others, a ring with no top, and a
context. The planted defect is the vocabulary's drawing, whose classes the check of a drawing of concepts alone refuses. The
outline, map and drawing of a draft are held equal to the server's. The check of the live site holds a release from 0.42.0 to
opening on the concepts.

## Specify

V-61 (the perspective), V-62 (its outline), V-63 (the order, the first view, and what each perspective is for) and V-64 (what
the skills write), with their register rows and evidence.

## Ship

`src/prontoview/concepts.py` and its copy for the page, `client/src/concepts.ts`. No new path: `api/taxonomy` takes
`by=scheme`, and the overview says how many concepts have classes in them (`areas`). The Vocabulary's outline now gives meanings
and other names. Listing ten thousand concepts, five levels deep, is held under one second.

Lessons: the viewer and the skills had each been tested against their own fixtures, so neither showed that the skills wrote
colours and contexts the viewer could not read; the new fixture is written as the skills write. And a tree drawn from
its tops leaves out a ring, which has none: the drawing now enters it at its first term.

**Verdict.** Read on 30 December 2026; released as 0.42.0 at 18:33 UTC on 28 December. The hypothesis held. The
release's 591 tests passed, the check of the live site, which holds it to opening on the concepts, passed after the
release, and the 11 tests of `tests/test_concepts.py` pass again on the main branch at 0.48.0. The other half was seen
in use: the hosted page, whose ontology has no areas, still opens on its hierarchy as before. No issue has been
reported. The framework that change 101 made the first example shows its concepts in its first diagram.
