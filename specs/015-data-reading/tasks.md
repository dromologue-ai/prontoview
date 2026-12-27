# Tasks: the data reading

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 Measure release 0.32.0 at both sizes: the first screen, the table, an item, an answer, the layout (change 082)
- [x] T002 [US1] [US2] [US3] `tests/garden.py`, `tests/test_data_reading.py` and `tests/browser/data.cjs` (change 082)

## Phase 2: behaviour

- [x] T003 [US1] The option in `cli.py`, `publish.py` and `server.py`; the facets page in `client/src/data.ts` (change 082)
- [x] T004 [US2] `data.py` `table()`, its twin in `tabular.ts`, and the table with its sort and filters (change 082)
- [x] T005 [US3] `data.py` `page()`, its twin, and the item's page (change 082)
- [x] T006 [US4] An answer in the list's place (spec 013 Q-09, change 082)
- [x] T007 The data reading measured by `bench.py` and `tests/test_published_size.py` (change 082)

## Open

- [ ] A column that reads its links from both ends, as the item's page does.
