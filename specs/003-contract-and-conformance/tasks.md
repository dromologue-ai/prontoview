# Tasks: the Pronto contract and its conformance kit

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_contract.py`: the pin, a changed archive, a file against the manifest (change 001)
- [x] T002 [US2] `tests/test_contract.py::test_a_record_outside_the_contracts_vocabulary_is_shown_read_only` (change 001)
- [x] T003 [US3] `tests/test_conformance.py` with planted wrong expectation, refusal and pack refusal (changes 002, 007)

## Phase 2: behaviour

- [x] T004 [US1] Lock, digest and manifest checks in `src/prontoview/contract.py` (change 001)
- [x] T005 [US3] The kit runner and `prontoview conformance` in `src/prontoview/conformance.py` (change 002)
- [x] T006 [US3] Packs judged by Pronto's `POST /v1/packs/check`; forms from `GET /v1/records` (change 007)
- [x] T007 [US1] Pin contract 1.2.1 from Pronto's published release (change 013)

## Phase 3: specification and release

- [x] T008 The kit and the large fixture in `.github/workflows/ci.yml` (change 005)
- [x] T009 This folder, split out of `specs/002-first-release` with every ID kept (change 031)

## Open

- [ ] A contract with a new major version: support it in a minor release where possible, otherwise show its records
  read-only (already C-03), within seven days of Pronto's release.
- [x] T010 the contract's source held here and built by `tools/contract_build.py` (C-04); the large fixture written by `prontoview large` (C-05); the kit's edits left to the implementer (K-03, K-05) (change 034)
