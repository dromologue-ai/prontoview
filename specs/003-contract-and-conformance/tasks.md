# Tasks: the viewer contract and its conformance kit

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_contract.py`: the pin, a changed archive, a file against the manifest (change 001)
- [x] T002 [US2] A record outside the vocabulary is shown read-only (change 001; read from the declaration since change 036)
- [x] T003 [US3] `tests/test_conformance.py` with planted wrong expectation and refusal (changes 002, 007)

## Phase 2: behaviour

- [x] T004 [US1] Lock, digest and manifest checks in `src/prontoview/contract.py` (change 001)
- [x] T005 [US3] The kit runner and `prontoview conformance` in `src/prontoview/conformance.py` (change 002)
- [x] T006 [US3] Forms from `GET /v1/records` (change 007; pack checks withdrawn by change 036)
- [x] T007 [US1] Pin contract 1.2.1 (change 013)

## Phase 3: specification and release

- [x] T008 The kit and the large fixture in `.github/workflows/ci.yml` (change 005)
- [x] T009 This folder, split out of `specs/002-first-release` with every ID kept (change 031)

## Open

- [x] T010 the contract's source held here and built by `tools/contract_build.py` (C-04); the large fixture written by `prontoview large` (C-05); the kit's edits left to the implementer (K-03, K-05) (change 034)
- [x] T011 [US2] Contract 2.0.0: no implementer's vocabulary in the contract; the declaration format and its reader (C-06, C-07, C-08); the kit in the fictional Shelf vocabulary with planted bad declarations (K-06); an implementer's own edit cases run with `--service`, `--records` and `--edits` (K-03); pack checks withdrawn (K-04); the reference implementer in `tests/reference_service.py` (change 036)
