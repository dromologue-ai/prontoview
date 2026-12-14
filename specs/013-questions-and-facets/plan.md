# Implementation plan: questions, how their answers are drawn, and facets

**Spec**: [spec.md](spec.md) | **Changes**: 040, 041

## Summary

Read what a source says about its own use, in open vocabularies, and answer it with the index ProntoView already keeps:
questions are run on the source's pyoxigraph store, read-only, after a check of the query's text.

## Technical context

**Language and version**: Python 3.11+ and TypeScript 5.9
**Primary dependencies**: pyoxigraph 0.5.13; no new dependency
**Storage**: none; a published site writes each source's readings beside it as `readings/NAME.json`
**Testing**: pytest; Playwright for the drawings and the published site
**Target platform**: local server, hosts, published sites
**Performance goals**: an answer is cut at 1,000 rows, so it is shown within the focus budget (spec 004)
**Constraints**: the page's content security policy allows no inline style, so drawings use attributes and classes
**Scale**: at most 500 questions a source

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Q-01 to Q-08 each have tests, with planted questions that must be refused |
| II. The contract is ours | No contract change; every term read here is an open standard's |
| III. Local first and closed by default | No question reaches another service: SERVICE is refused before a query runs |
| IV. Source text is data | Words, comments and cells are shown as text; a query is never shown as markup |
| V. Text twin | Every drawing has its table, a heat map its numbers as text, a diagram its list of arrows |
| VI. Measured | The row and question limits are tested; answers on a published site are worked out at publishing time |
| VII. Read-only hosts | Three read-only paths; no write |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | No new dependency |
| X. Released from main | 0.18.0 |

## Project structure

- Owns: `src/prontoview/readings.py` (questions and facets), `client/src/readings.ts` (tables, heat map, diagram, facet
  panel), `tests/test_readings.py`, `tests/test_extensions.py`, `tests/browser/extensions.cjs`.
- Extends: `server.py` and `hosted.py` (three read-only paths), `publish.py` (readings written beside each source),
  `client/src/main.ts` (the Questions view) and `client/src/local.ts` (answers on a published site).

## Design

- The check reads the query with strings, addresses, comments, variables and prefixed names set aside, so `?service`
  or `"SERVICE desk"` is not read as SERVICE. Parsing with a full SPARQL parser was refused: pyoxigraph parses only to
  run, and a second parser would be a new dependency for one check.
- A published site cannot run SPARQL in the browser without a large engine, so publishing answers every question and
  writes the answers beside the source.

## Complexity tracking

None.
