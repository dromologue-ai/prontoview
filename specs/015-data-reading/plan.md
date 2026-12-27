# Implementation plan: the data reading

**Spec**: [spec.md](spec.md) | **Change**: 082

## Summary

Two answers, the table of a class and the page of an item, worked out from the source's own shapes, labels and inverses,
and one pane of the page that shows them. The rest of the page is untouched and hidden while the pane is shown.

## Technical context

**Language and version**: Python 3.11+ and TypeScript 5.9
**Primary dependencies**: none added
**Storage**: none; a published site's `sources.json` says which sources open as data
**Testing**: pytest; Playwright at 1,400 by 900 and 390 by 844; `prontoview bench`
**Target platform**: local server, hosts, published sites
**Performance goals**: D-09
**Constraints**: the content security policy allows no inline style; hosts may allow only the API paths they know
**Scale**: measured on a class of 200,000 items (server) and a site of 200,000 statements (published)

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | D-01 to D-09 each have tests; the acceptance tests fail on 0.32.0 |
| II. The contract is ours | No contract change; every term read is an open standard's |
| III. Local first and closed by default | No new network reach |
| IV. Source text is data | Every name and value is set as text; a planted `<b>` stays text |
| V. Text twin | The reading is lists and tables, so it is its own text form |
| VI. Measured | Bench and the published-size test measure it |
| VII. Read-only hosts | No new path and no write; items are edited only where the ordinary page would |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | No new dependency |
| X. Released from main | 0.33.0 |

## Project structure

- Owns: `src/prontoview/data.py`, `client/src/data.ts` (the pane), `client/src/tabular.ts` (the same two answers for a
  published source), `tests/garden.py`, `tests/test_data_reading.py`, `tests/browser/data.cjs`.
- Extends: `cli.py`, `publish.py`, `server.py` (the option), `readings.py` (counts for every class, and the classes under
  no facet), `conform.py` (`sh:group`), `bench.py`, `client/src/main.ts`, `address.ts`, `local.ts`, `app.css`.

## Design

- No new API path. A host that lists the paths it serves would refuse one until it was changed, so the table is
  `api/search` with `columns=1` and the page is `api/term` with `page=1`.
- What is worked out about a class (its items, columns, links and sorted values) is kept with the index, which never
  changes once made, for the few classes last used. The first opening of a very large class pays for it once.
- The reading is written twice, in Python and TypeScript, because a published site has no server. A browser test reads
  thirteen pages both ways and compares every line.

## Complexity tracking

Two implementations of one reading, as spec 011 already accepts for published sites; held alike by D-08's test.
