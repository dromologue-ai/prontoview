# Tasks: the local server, sources and the index

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_server.py`: token, Host, Origin, CSP, static folder, HTTPS for a remote service (change 002)
- [x] T002 [US2] `tests/test_views.py`: search, tree, focus groups, detail (change 002)
- [x] T003 [US3] `tests/test_views.py`: index reuse, unparseable source, cycle (changes 002, 004)
- [x] T004 `tests/test_bench.py` with a planted budget (change 004)

## Phase 2: behaviour

- [x] T005 [US1] The loopback server and session in `src/prontoview/server.py` (change 002)
- [x] T006 [US2] [US3] The index and views in `src/prontoview/index.py` and `views.py` (change 002)
- [x] T007 `prontoview bench` in `src/prontoview/bench.py` (change 004)
- [x] T008 Each source says what it is; search by synonyms and definitions fixed (change 012)
- [x] T009 Layers in the index, version 5 (change 018; see spec 006)

## Phase 3: specification and release

- [x] T010 This folder, split out of `specs/002-first-release` (change 031)

- [x] T011 A cap on how far a compressed source unpacks, and no JSON-LD context fetched by `validate` (change 033)

## Open

- [ ] Index building peaks near 1 GB in Oxigraph's bulk loader: load in smaller batches for small laptops.
- [ ] Run the budgets on the Gene Ontology and the NCBI taxonomy in CI, beside the large fixture.
- [ ] Remote sources (a SPARQL endpoint, TrustGraph, the Pronto hub), design stage 5.
