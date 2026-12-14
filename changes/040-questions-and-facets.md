# 040 Questions a source declares, facets and start points

Tier: medium. 14 December 2026. Released with changes 038, 039 and 041 to 045 as 0.18.0. Spec 013-questions-and-facets (new; Q-01 to Q-03, Q-07 and Q-08).

## Scope

Makes true that a source can say what it is for, and that ProntoView answers it: the questions it was made to answer, the parts it is read in, and where to start. Each is stated in an open vocabulary, so any source can use them.

1. **Questions** (Q-01 to Q-03). Every node with `sh:select` is a question, with its words, its comment and what it is about. ProntoView lists them, runs each read-only over the source with the prefixes it declares, and shows the answer as a table whose cells name terms by label. A question that uses SERVICE, would change data or is not a SELECT is never run, and its answer says why. Answers are cut at 1,000 rows and say so.
2. **Facets and start points** (Q-07, Q-08). A class placed under a concept with `dcterms:subject` is listed under it, in `sh:order`, with the number of its items; a header names where to start with `void:exampleResource`, and the first start point is the first focus.

Hosts answer through three new read-only paths, `api/questions`, `api/question` and `api/facets`. A published site carries the questions, their answers and the facets worked out at publishing time in `readings/NAME.json`.

Would be wrong if: a question reached another service or changed anything, a keyword inside a string or variable name were mistaken for one, a concept no class is under were listed as a facet, or a start point the source says nothing about were offered.

Builds on: change 018 (ontology and data layers). Extends: `src/prontoview/server.py`, `hosted.py`, `publish.py`, `client/src/main.ts`, `client/src/local.ts`. New: `src/prontoview/readings.py`, `client/src/readings.ts`.

## Oracle

`tests/test_readings.py`: questions listed and answered; planted SERVICE, DELETE and ASK questions refused; a keyword in a string or address not mistaken; a planted one-row limit cuts an answer and says so; facets in order with their items; a planted concept with no class and a start point with no statements dropped; a host and the local server answer each path. `tests/test_extensions.py` shows them in a real browser and on a published site.

## Specify

New folder `specs/013-questions-and-facets` with spec, plan and tasks; the register.

## Ship

Released in 0.18.0.
