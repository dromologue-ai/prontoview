# Tasks: edit the data mapped onto an ontology, through the data's own owner

Plan: [plan.md](plan.md). `[P]` marks a task that can run beside the one before it. Every task is done in change 030.

## Specify

- [x] T001 Write the stories, edge cases and success criteria in `spec.md`
- [x] T002 Add I-01 to I-09 and their acceptance rows to `specs/002-first-release/spec.md`
- [x] T003 [P] Define the interface and its schema in `docs/data-authoring.md` and `docs/data-authoring.schema.json`

## Oracle first

- [x] T004 Fixture ontology with two classes and the five kinds of rule, data mapped onto it, and a stand-in service with apply, propose and refuse modes (`tests/test_items.py`)
- [x] T005 Tests for the fields (edit and add), a field the shapes do not state, and plain statements (I-01)
- [x] T006 [P] Tests for the planted defects, blocked through the server and over MCP with nothing sent, and for a warning that does not block (I-02)
- [x] T007 [P] Tests for the same bytes from the page's path and from MCP over standard input and output, against the schema, with a planted bad request (I-03, I-07)
- [x] T008 [P] Tests for each outcome, an unreadable answer and an unreachable service, and no file written when a service is named (I-04)
- [x] T009 [P] Tests for one's own Turtle file (change, add, undo, stale) and for N-Quads refused and graphs sent (I-05, I-06)
- [x] T010 [P] Tests for the hosted and published views and the unchanged security policy, and for unsafe service addresses (I-08)
- [x] T011 The browser test, by keyboard, including a tampered page and markup in a service's reason (`tests/browser/items.cjs`)
- [x] T012 [P] Bench test and a planted budget (I-09)

## Build

- [x] T013 `conform.py`: keep each property shape's name, description and order
- [x] T014 `items.py`: fields, form, change set, overlay check, request, service client, answer reader
- [x] T015 `server.py`: owner, form, change, pending; `api/item` and `api/forget` on the local server only
- [x] T016 [P] `mcp_server.py` and `cli.py`: the four tools and `--authoring NAME=URL`
- [x] T017 `client/src/items.ts` and its place in `main.ts`; styles; build
- [x] T018 [P] `bench.py`: form and check timings and budgets

## Ship

- [x] T019 Documents: `docs/using.md`, `docs/agents.md`, `README.md`
- [x] T020 Run the suite, the build check and the bench; commit with the change record; bump to 0.14.0; push to `main`; confirm `ci` and the release
