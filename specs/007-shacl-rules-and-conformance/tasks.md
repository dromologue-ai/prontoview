# Tasks: SHACL rules, shown, defined and checked

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_rules.py`: every shape listed, every rule said (change 015)
- [x] T002 [US2] The rule form in a real browser, and `add_rule` the same (change 015)
- [x] T003 [US3] Items checked, every core rule's failure said (change 018)
- [x] T004 [US3] Agreement with pySHACL and between page and server (change 020)

## Phase 2: behaviour

- [x] T005 [US1] [US2] Rules view and Add a rule (change 015)
- [x] T006 [US3] `conform.py` and `conform.ts` (change 018)
- [x] T007 [US3] `sh:node`, `sh:and`, `sh:or`, `sh:not`, `sh:xone`, `sh:closed`, comparisons, severities (change 020)

## Phase 3: specification and release

- [x] T008 This folder, split out of `specs/002-first-release` (change 031)

## Open

- [ ] SPARQL-based constraints are shown with their query but not checked.
