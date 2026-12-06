# 004 The map and the measured budgets

Tier: standard. 6 December 2026. Specs: 001-design (the map, budgets), 002-first-release (M-01 to M-04, B-01 to B-03).

## Scope
Makes true: the page offers a map of the whole source as nested clusters, one hierarchy level at a time, each tile sized by the terms under it, drawn with WebGL and panned and zoomed without rebuilding; labels appear only where they fit; every tile is in the map's text twin. `prontoview bench` measures the design's budgets on a source and fails when one is exceeded.
Would be wrong if: a cluster's size is not the count under it; a hierarchy cycle hangs the index; terms outside every hierarchy vanish from the map; a budget check cannot fail.
Builds on: changes 002 and 003.
Extends: `terms.size` in the index (index version 3), `views.map_view`, `/api/map`, `client/src/map.ts`, `src/prontoview/bench.py`, `prontoview bench`.

## Oracle
`tests/test_views.py` (map sizes, outside counts, a hierarchy cycle), `tests/test_page.py` (the map opens a cluster, the twin lists every labelled tile, and the frame rate with 50,000 tiles is measured), `tests/test_bench.py` (budgets on the example and, where given, the large fixture; a planted zero budget is reported).
The first frame-rate run gave 33 frames a second with 50,000 tiles on Chromium's software renderer, because every frame rebuilt the vertex buffer. Moving pan and zoom into two shader uniforms gave 59, the browser's frame cap.

## Specify
Added M-01 to M-04 and B-01 to B-03.

## Ship
Measured in this session on the 1.2-million-statement fixture: first index 23 s, reopening and overview 0.57 s, navigation 95th percentile 0.5 ms, search 95th percentile 34 ms, serving memory 49 MB. Building the index peaks near 1 GB, almost all of it Oxigraph's bulk loader; the design budgets serving memory, not building, but a laptop with less memory than that needs a smaller bulk load, which is open work. The budgets are set for 10 million statements; the Gene Ontology and NCBI taxonomy runs are not yet in continuous integration.
Verdict: settled at the fixture's size. Next: continuous integration, the contract update job and the release workflow.
