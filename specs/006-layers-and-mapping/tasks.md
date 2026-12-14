# Tasks: ontology and data layers, and mapping

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_layers.py::test_each_term_is_in_the_ontology_or_the_data` (change 018)
- [x] T002 [US2] Mapping counts and the command line's refusal (change 018)
- [x] T003 [US2] The browser on a read-only stand-in host (change 018)

## Phase 2: behaviour

- [x] T004 [US1] Index version 5 with each term's layer (change 018)
- [x] T005 [US2] `Session(about=...)`, `--map`, `map_data`, Map a data file (change 018)
- [x] T006 Mapping worked out at index time to keep the 2-second open (change 018)

## Phase 3: specification and release

- [x] T007 This folder, split out of `specs/002-first-release` (change 031)

## Change 044: two data sources compared, with their notes

- [x] T008 Tests first: `tests/test_readings.py` (V-25 to V-27), with an ontology and a missing source refused
- [x] T009 `readings.compare`, `Session.compare` and `api/compare`; `--note` and `--title`; the Compare view and the note above each item

## Open

- [ ] The mappings view of the design: proposed, approved and rejected mappings between a user's ontology and Pronto's.
