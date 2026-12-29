# Tasks: views, layout and the look

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_page.py::test_search_picture_twin_and_tree_work_in_a_browser` (change 003)
- [x] T002 [US3] `tests/test_views.py` map sizes and `tests/test_page.py` map frame rate (change 004)
- [x] T003 [US1] Crowded focus with no overlap (change 011)
- [x] T004 [US2] Radial view and dragging without overlap (change 012)
- [x] T005 [US5] `tests/test_look.py` contrast with a planted failing pair (changes 014, 023)

## Phase 2: behaviour

- [x] T006 [US1] Search, tree, picture, twin and detail in `client/src/` (change 003)
- [x] T007 [US3] The map in `client/src/map.ts` (change 004)
- [x] T008 [US1] Labels that never overlap (change 011)
- [x] T009 [US2] [US4] Radial layout, dragging, the table and kinds of source (change 012)
- [x] T010 [US5] The site look with bundled fonts (change 014), the Dromopronto look (change 023), plum look (change 025)
- [x] T011 [US4] Taxonomies (change 016)

## Phase 3: specification and release

- [x] T012 This folder, split out of `specs/002-first-release` (change 031)

## Changes 039, 042 and 043: addresses, grouping by class, pictures and documents

- [x] T013 Tests first: `tests/test_readings.py` (V-21 to V-23) and `tests/browser/extensions.cjs` (V-18 to V-24), each with a planted defect
- [x] T014 `client/src/address.ts` and its use in `main.ts`: write, read and follow the address (change 039)
- [x] T015 `views.py`: a crowded relation grouped by class first; `api/groups` takes `class=` (change 042)
- [x] T016 `readings.py`, `server.py`, `hosted.py`: a term's linked files and `api/file`; `publish.py` copies them (change 043)
- [x] T017 [US6] The taxonomy: hierarchy links, `api/taxonomy` and the Taxonomy view, a term's place, the inferred taxonomy with Describe (change 049)
- [x] T018 [US6] Links shown with the classes they connect (change 051); the letter index, the source list's parts and naming a link (change 052)
- [x] T019 [US7] A person's own marks: `personal.py`, `api/personal`, `client/src/personal.ts`, the moved terms kept, and the actions in one menu (change 053)
- [x] T021 [US9] Tests first: `tests/test_perspectives.py`, `tests/vowl/full.ttl` and `tests/browser/perspectives.cjs`; the older page tests moved to the diagram (change 060)
- [x] T022 [US9] Perspectives and visualisations: `diagram.py`, `views.py` sections and maps, `api/diagram`, `diagramOf` in `local.ts`, `client/src/diagram.ts` (VOWL and UML), `main.ts`, `address.ts`, `personal.py`, `personal.ts`, `app.css`; ODM in the standards list (change 060)
- [x] T023 [US9] Folding, tree and ring layouts, wrapped names, a readable first view and zoom about the chosen term: `client/src/diagram.ts`, `main.ts`, `app.css`; `tests/browser/fold.cjs`, `tests/vowl/deep.ttl` (change 062)
- [x] T024 [US7] Call a term's colour, tags and note annotations wherever the page names them, and Download my annotations in the menu: `client/src/personal.ts`, `main.ts`, `server.py`, `personal.py`; `tests/browser/personal-hosted.cjs` (change 063)
- [x] T026 [US9] The list of sources names each ontology family once; classes and concepts chosen by the table's filter: `client/src/main.ts`; `tests/browser/taxonomy.cjs`, `layers.cjs`, `vocab.cjs` (change 066)
- [x] T025 [US9] Zoom buttons on the picture, a taller pane, the first view on a term of the source's own, packed loose terms: `client/src/diagram.ts`, `main.ts`, `app.css` (change 064)
- [x] T020 [US8] The links apart from the hierarchy, every class shown, and the picture in the VOWL 2 notation: `notation.py`, `views.py`, `local.ts`, `ring.ts`, `main.ts`, `app.css` (change 056)
- [x] T027 [US5] A dark theme: tests first, `tests/test_look.py` and `tests/test_theme.py` with `tests/browser/theme.cjs`, each with a planted defect; then every colour of `app.css` a light and dark token, `client/src/theme.ts` and the Theme buttons in `main.ts` (change 069)
- [x] T028 [US8] The page's reading starts the hierarchy from the server's tops, parents the source only names included: `client/src/local.ts`; `tests/browser/tops.cjs` (V-52, change 076)
- [x] T029 The view ends at the foot of the window, and the start points open over the page: `client/src/main.ts`, `app.css` (V-53, V-54, change 082)
- [x] T030 One bar above the view, with what stood round it in panels: `client/src/menus.ts`, `main.ts`, `app.css`; `tests/browser/space.cjs`, `tests/test_space.py` (V-02, V-58, change 093)
- [x] T031 Scrolling, pinching and scroll bars on the diagram and the map: `client/src/gestures.ts`, `diagram.ts`, `map.ts` (V-59, change 093)
- [x] T032 The details beside the view only while wanted: `client/src/main.ts` (V-60, change 093)

## Change 100: arriving from a step of another page

- [x] T033 `client/src/arrival.ts`, `diagram.ts`, `local.ts` and `src/prontoview/diagram.py`: several items marked from one address; `tests/test_arrival.py` and `tests/browser/arrival.cjs` (V-65, change 100)

## Open

- [x] Remember a dragged layout between visits (change 053, V-39).
- [ ] Filter the picture, the table and the taxonomy by a person's own tag.
- [ ] The specialised practice, measure and provenance views of the design (stage 2).
- [ ] Compare two versions of a source (design stage 4).
- [ ] A dark sheet for the diagrams, in colours that keep VOWL's and UML's meanings (change 069 left them light).
- [x] The rest of VOWL 2: equivalent classes, arrowheads, set operators, disjointness and cardinalities (change 060).
- [ ] VOWL class sizes by number of members, `owl:oneOf` enumerations; ODM `«rdfsDomain»` and `«rdfsRange»` dependencies.
- [ ] Lines routed round shapes in UML, rather than straight.
- [x] Show the concepts of a source on their own, first in the order (change 094, V-61 to V-64).
