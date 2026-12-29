# Tasks: the ontology builder, the wizard and the shipped skills

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] The lock test with a planted change; the copy equals the skill's (change 020)
- [x] T002 [US3] Archetype form and review in a real browser (change 020)
- [x] T003 [US2] The wizard's steps, eight planted bad answers, text kept as text (change 022)
- [x] T004 [US4] Skills shipped, zips stable, Agent Skills keys (change 024)

## Phase 2: behaviour

- [x] T005 [US1] `builder/`, `prontoview kit` and `validate` (change 020)
- [x] T006 [US1] Kit 1.1.0 (change 021); kit at Skill-O 1.0 (change 029)
- [x] T007 [US2] `wizard_start`, `wizard_answer`, `wizard_status`, `view_in_browser`, `prontoview wizard` (change 022)
- [x] T008 [US4] `skills/`, `prontoview skills --install` and `--zip`, release assets (change 024)
- [x] T011 Kit 1.2.0: `arc:inGroup` and `arc:GroupIsAConcept`, and the skill's section on groupings (O-11, change 047)
- [x] T012 Kit 1.3.0: `arc:inGroup` under `dcterms:subject`, `arc:ClassHasAPlaceInTheTaxonomy`, and the skill's taxonomy step (O-12, change 049)
- [x] T013 `classify.json`, `prontoview classify`, the MCP tool `classify_hierarchy`, and the skill's "Concept or class?" and "From a hierarchy" (O-13, change 049)
- [x] T014 The wizard's taxonomy step (O-14, change 050), and skill-o pinned at 1.1.0
- [x] T015 Links proposed as links by the hierarchy classifier (O-15, change 051)
- [x] T016 skill-o pinned at 1.2.0 and the build skill's packaging step names Skill-O 1.2 and RDFS entailment (O-17, change 057)
- [x] T017 The six ontology skills replace build-an-ontology, locked with the kit and tested on a made-up project; skill-o pinned at 1.4.0 (O-09, O-17, O-18, change 074)
- [x] T018 The six skills text only, and checked against the latest published before every release (O-18, O-19, change 075)
- [x] T019 The six skills taken at their latest: 1.2.0 of five of them (O-18, O-19, change 081)
- [x] T020 Two of the six skills taken at 1.2.1, as a release must (O-18, change 082)
- [x] T021 Four of the six skills taken at their latest, and ci checks a change that follows a version not yet released (O-18, O-19, change 102)

## Phase 3: specification and release

- [x] T009 This folder, split out of `specs/002-first-release` (change 031)

- [x] T011 Modelling in colour offered, not required: the skill's choice of way, the wizard's `way` and `things` steps, a class with no archetype (O-16, change 055)

## Open

- [ ] Ingest documents and propose a draft ontology for review, as the skill does, from the page.
- [x] T010 the kit's home moved here with `tools/builder_kit.py` (O-01); skill-o pinned and `prontoview skill-o` (O-10) (change 034)
