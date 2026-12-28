# Tasks: editing

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] `tests/test_server.py` operation and field refusals (change 002)
- [x] T002 [US1] Forms filled from Pronto's inputs (change 007)
- [x] T003 [US2] `tests/test_editing.py` with planted bad changes (change 008)
- [x] T004 [US3] `tests/test_sources.py::test_new_files_are_made_only_in_a_workspace_and_never_over_another` (change 012)
- [x] T005 [US4] `tests/test_drafts.py` (change 016)

## Phase 2: behaviour

- [x] T006 [US1] Edits through Pronto's authoring interface (changes 002, 003)
- [x] T007 [US2] The file writer, history and undo in `src/prontoview/editing.py` (change 008)
- [x] T008 [US3] `--workspace`, `prontoview new`, Add a term (change 012)
- [x] T009 [US4] Drafts in the browser, Create and Open a file (change 016)

## Phase 3: specification and release

- [x] T010 This folder, split out of `specs/002-first-release` (change 031)

## Editing items through their owner (change 030)

Every task here was done in change 030; the IDs T101 to T120 are its own.

### Specify

- [x] T101 Write the stories, edge cases and success criteria in `spec.md`
- [x] T102 Add I-01 to I-09 and their acceptance rows to the specification (now this folder)
- [x] T103 [P] Define the interface and its schema in `docs/data-authoring.md` and `docs/data-authoring.schema.json`

### Oracle first

- [x] T104 Fixture ontology with two classes and the five kinds of rule, data mapped onto it, and a stand-in service with apply, propose and refuse modes (`tests/test_items.py`)
- [x] T105 Tests for the fields (edit and add), a field the shapes do not state, and plain statements (I-01)
- [x] T106 [P] Tests for the planted defects, blocked through the server and over MCP with nothing sent, and for a warning that does not block (I-02)
- [x] T107 [P] Tests for the same bytes from the page's path and from MCP over standard input and output, against the schema, with a planted bad request (I-03, I-07)
- [x] T108 [P] Tests for each outcome, an unreadable answer and an unreachable service, and no file written when a service is named (I-04)
- [x] T109 [P] Tests for one's own Turtle file (change, add, undo, stale) and for N-Quads refused and graphs sent (I-05, I-06)
- [x] T110 [P] Tests for the hosted and published views and the unchanged security policy, and for unsafe service addresses (I-08)
- [x] T111 The browser test, by keyboard, including a tampered page and markup in a service's reason (`tests/browser/items.cjs`)
- [x] T112 [P] Bench test and a planted budget (I-09)

### Build

- [x] T113 `conform.py`: keep each property shape's name, description and order
- [x] T114 `items.py`: fields, form, change set, overlay check, request, service client, answer reader
- [x] T115 `server.py`: owner, form, change, pending; `api/item` and `api/forget` on the local server only
- [x] T116 [P] `mcp_server.py` and `cli.py`: the four tools and `--authoring NAME=URL`
- [x] T117 `client/src/items.ts` and its place in `main.ts`; styles; build
- [x] T118 [P] `bench.py`: form and check timings and budgets

### Ship

- [x] T119 Documents: `docs/using.md`, `docs/agents.md`, `README.md`
- [x] T120 Run the suite, the build check and the bench; commit with the change record; bump to 0.14.0; push to `main`; confirm `ci` and the release

## Change 038: references with a placeholder, and sources rebuilt by their owner

- [x] T121 Tests first: `tests/test_references.py` (I-10, I-11), each with a planted defect
- [x] T122 `items.py`: read `sh:or` alternatives of classes and stated values as one reference field
- [x] T123 `client/src/items.ts`: search the items of every class named, and offer each stated value
- [x] T124 `server.py`: look at a source's files at most once a second and read it again when they change

## Change 059: links and details in words

- [x] T125 `client/src/main.ts`: Link it to another class and Give it a detail on a class the person can change (V-43), tested in `tests/test_guide.py`

## Change 087: every edit kept

- [x] T126 `client/src/keep.ts`: drafts in the browser's database, each write told only once kept, a failure said (V-55), tested in `tests/test_drafts.py`

## Change 088: OWL files and JSON-LD in the browser

- [x] T127 `client/src/formats.ts`: RDF/XML and JSON-LD read in the browser by a script loaded when needed (V-56), tested in `tests/test_drafts.py`

## Change 089: a start page

- [x] T128 `client/src/start.ts`: the start page, files dropped, and Edit a copy (V-57), tested in `tests/test_official_site.py`

## Open

- [ ] Create new Pronto records from the page (forms edit existing ones today).
- [ ] Validated RDF Patch for general ontologies, with compare and changesets (design stage 4).
