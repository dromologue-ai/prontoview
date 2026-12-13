# Implementation plan: ontology and data layers, and mapping

**Spec**: [spec.md](spec.md) | **Changes**: 018

## Summary

The owner's ruling of 7 December 2026: the ontology is only structure and rules, and the viewer keeps it apart from
data. Every term gets a layer when the index is built; a data source can be read with another source's ontology.

## Technical context

**Language and version**: Python 3.11+ and TypeScript 5.9
**Primary dependencies**: pyoxigraph 0.5.13; n3 2.13.12 for drafts in the browser
**Storage**: the layer in the index; a browser draft's mapping in the browser's storage
**Testing**: pytest; Playwright on a read-only stand-in host
**Target platform**: local server, hosts, the browser
**Performance goals**: opening within 2 seconds (spec 004)
**Constraints**: hosts use only existing read-only paths (`layer=`, `class=` on `api/search`)
**Scale**: the Calderbank data, 35,714 statements, served by Pronto

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | V-14 and V-15 each have tests with refusals |
| II. Pronto through its contract | The library is data on Pronto's ontology; Pronto's access rules decide what a reader sees |
| III. Local first | A visitor's mapping in the page stays in their browser |
| IV. Source text is data | Unchanged |
| V. Text twin | The layer switch and counts are text |
| VI. Measured | The large fixture's open time, after this change, is measured |
| VII. Read-only hosts | No new host path; a visitor's mapping sends only GETs |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | Proprietary data stays out of this repository |
| X. Released from main | v0.6.0 |

## Project structure

- Owns: layer logic in `src/prontoview/index.py` and `views.py` (`mapping`), `client/src/local.ts` mapping,
  `tests/test_layers.py`, `tests/browser/layers.cjs`.
- Extends: `Session(about=...)`, `--map`, MCP `map_data` and `data_on_ontology` (spec 010).

## Design

- A term is ontology if it is a class, property, shape, header, scheme or concept, or used as a type or predicate;
  everything else with statements of its own is data. A separate ontology file per source was refused: people's files
  mix both, and the split must hold for any file.

## Complexity tracking

None.
