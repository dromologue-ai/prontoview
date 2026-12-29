# Tasks: continuous integration, releases and the specification checks

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US3] `tests/test_tools.py::test_the_update_job_proposes_only_a_newer_published_contract` (change 005)
- [x] T002 [US2] `tests/test_release_workflow.py` with five planted faults (change 026)
- [x] T003 [US4] `tests/test_spec_tools.py` with planted faults for the trace and the gate (change 031)

## Phase 2: behaviour

- [x] T004 [US1] [US2] `ci.yml`, `release.yml`, `contract-update.yml` (change 005); release by hand (change 006)
- [x] T005 [US2] Release on its own (change 026)
- [x] T006 [US4] `tools/spec_trace.py`, `tools/spec_gate.py` and their steps in `ci.yml` (change 031)

## Phase 3: specification and release

- [x] T007 The constitution, the templates, the register and folders 003 to 012 (change 031)

- [x] T008 [US1] [US2] Hardened workflows, a reviewed path to `main`, contributor documents and Dependabot (change 032)

- [x] T010 Dependabot's updates merge on their own once ci passes; the gate passes its pin moves; release 0.17.0 adopts the waiting updates (R-11, R-12) (change 037)

- [x] T011 The README and package keywords name ProntoView's standards so a search finds it (R-13) (change 058)
- [x] T012 ProntoView's own site, written, published and checked by each release (R-14) (change 061)
- [x] T013 OpenSSF Scorecard on every pull request, held to a baseline by `tools/scorecard_gate.py` (R-15) (change 070)
- [x] T014 What Scorecard found: the release's checkout, Playwright by hash, CodeQL, the security policy; the gate holds main's own checks (R-15, R-16) (change 071)
- [x] T015 The README's pictures taken by `tools/readme_pictures.py` in light and dark, and held to the look they show (R-17) (change 072)
- [x] T016 SAST is held on `main` at `main`'s own measure, on a pull request at the configuration's (R-15) (change 073)
- [x] T017 Each example on the site is one source with its records in it; the records sources are gone (R-14) (change 076)
- [x] T018 Every page of the site carries the mark, a menu and the tab's icon; a Downloads page lists every file with its size and digest (R-14) (change 077)
- [x] T019 The site takes its sibling's look, in light and dark (R-14) (change 079)


## Change 080: failures that recurred

- [x] T020 `dependabot-merge` names the setting a refused approval needs; `tests/test_workflows.py` (R-12) (change 080)

## Change 085: a simpler example

- [x] T021 The site's viewer opens the Dromologue practices in place of Calderbank (R-14) (change 085)
- [x] T021a The site's viewer opens the Dromologue ontology, the framework alone, in place of the practices (R-14) (change 101)

## Change 086: found and counted

- [x] T022 The site's pages carry what search engines read, a sitemap, and analytics with consent (R-18) (change 086)
- [x] T023 The front page offers the editor first, at `editor/` (R-19) (change 089)
- [x] T024 One version of uv and of Node in every workflow, both the latest (R-20) (change 091)
- [x] T025 The site at an address of its own, with visitors' work brought across (R-21) (change 092)
- [x] T026 The site at prontoview.ai, with visitors' work brought across at the press of a button (R-21, R-22) (change 099)

## Open

- [ ] Publish to PyPI (today the install is from Git).
- [x] T009 CI and the release reach nothing in Pronto; the contract and large fixture published with each release; the daily contract job and the dispatch to Pronto retired (R-01, R-02, R-03, R-05) (change 034)
