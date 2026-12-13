# Implementation plan: the local server, sources and the index

**Spec**: [spec.md](spec.md) | **Changes**: 002, 004, 012, 018

## Summary

Open any RDF source on the user's machine and answer the page a window at a time, fast at 10 million statements, with
nothing reachable from the network.

## Technical context

**Language and version**: Python 3.11+
**Primary dependencies**: pyoxigraph 0.5.13 (parsing and the on-disk store with SPARQL); SQLite FTS5 from the standard
library; `http.server` from the standard library for the loopback server
**Storage**: an index folder per content digest under the cache
**Testing**: pytest; `prontoview bench` on the large fixture in CI
**Target platform**: macOS, Linux and Windows laptops
**Performance goals**: the budgets of B-02
**Constraints**: loopback only; no third-party web framework; no inline script
**Scale**: 10 million statements

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | S, V-01, V-08 and B requirements each have tests with refusals |
| II. Pronto through its contract | The detail panel takes Pronto's shapes from the contract (S-08) |
| III. Local first | Loopback, session token, Host and Origin checks, HTTPS for a remote authoring service |
| IV. Source text is data | Answers are JSON; the CSP forbids inline script |
| V. Text twin | The server gives one list that the page draws and writes as text (spec 005) |
| VI. Measured | `prontoview bench` fails on any budget, in CI |
| VII. Read-only hosts | Hosts reuse these answers through `ReadOnlyViewer` (spec 011) |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | pyoxigraph pinned |
| X. Released from main | Index version 5; a new index version rebuilds old caches |

## Project structure

- Owns: `src/prontoview/index.py`, `src/prontoview/views.py`, `src/prontoview/server.py`, `src/prontoview/bench.py`,
  `tests/test_server.py`, `tests/test_views.py`, `tests/test_sources.py`, `tests/test_bench.py`.
- Extends: `src/prontoview/cli.py` (`serve`, `index`, `bench`).

## Design

- rdflib's in-memory graph was refused for the index: too slow and too large at the target scale. Oxigraph on disk
  plus SQLite full-text search meets the budgets; a move of index building to Rust waits for a measurement that needs it.
- The index is keyed by content digest, so an unchanged source is never rebuilt and a changed one never served stale.
- The data mapping is worked out when the index is built (change 018), which kept opening within 2 seconds.

## Complexity tracking

None.
