# Implementation plan: editing

**Spec**: [spec.md](spec.md) | **Changes**: 002, 003, 007, 008, 012, 016, 030

## Summary

Every edit goes through its owner: Pronto for Pronto records, ProntoView's own writer for the person's files, the
browser for drafts. Each refuses whole changes rather than half-applying them.

## Technical context

**Language and version**: Python 3.11+ and TypeScript 5.9
**Primary dependencies**: pyoxigraph 0.5.14 (parse and serialise); n3 2.13.12 for drafts
**Storage**: the person's file, written atomically; a history and the first copy in the cache; drafts in the browser's own database (IndexedDB, V-55)
**Testing**: pytest, Playwright, Pronto's local authoring service
**Target platform**: the user's machine; drafts on any host
**Performance goals**: an edit reopens the source within the open budget
**Constraints**: Pronto's files are never written here; a hosted build never edits
**Scale**: a person's own files

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each refusal has a planted case |
| II. Pronto through its contract | Pronto records only through `POST /v1/operations/{operation}`; fields only from the contract |
| III. Local first | Edits need `--edit` or a workspace, the token, the Origin and the header |
| IV. Source text is data | Values are written as RDF terms, never pasted as Turtle |
| V. Text twin | Every form is a form, reachable by keyboard |
| VI. Measured | Not affected |
| VII. Read-only hosts | Drafts send no request but GETs |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | Unchanged |
| X. Released from main | Unchanged |

## Project structure

- Owns: `src/prontoview/editing.py`, `client/src/local.ts`, `client/src/keep.ts`, `client/src/formats.ts`, `tests/test_editing.py`, `tests/test_drafts.py`,
  `tests/browser/edit.cjs`, `fileedit.cjs`, `drafts.cjs`.
- Extends: `src/prontoview/server.py` (change paths), `src/prontoview/cli.py` (`--edit`, `--workspace`, `new`).

## Design

- Whole statements against a revision, rather than RDF Patch with blank-node handling, because a person's file must
  round-trip byte for byte; the full RDF Patch design (stage 4) remains open.
- A change cut into the file's own text (change 094), so that nothing else in the file moves. The one normal form it was
  always written in before (the file's own prefixes, statements in read order, blank nodes named in first-use order) is
  kept for a text that cannot be followed.

## Editing items through their owner (change 030)

### Design

- **Fields from the rules.** `items.fields` reads the shapes through `conform.Rules`, the same reader V-16 uses, and merges property shapes by path. `conform.py` now also keeps each property shape's `sh:name`, `sh:description` and `sh:order`, which are not rules and change no check.
- **Checking a change without writing it.** `items.Overlay` wraps the index's store with the statements a change adds and removes. A shallow copy of the source's `Rules` reads through it, so the check is the V-16 check on the item as it would be, with no copy of the data and no write.
- **One code path.** The page's form and MCP's tools both call `Session.item_change`, which builds the change set, checks it, writes the request with sorted keys and no spaces, and sends it to the owner. The page first calls it with `check_only`, so the rule's words appear before anything leaves; the server checks again when it sends.
- **The owner.** `Session.item_owner` decides: a named service wins; else the person's own `.ttl` or `.nt` file opened with `--edit`; else, for an `.nq` or `.trig` file with `--edit`, a refusal that says why; else no edit. A read-only session has none, and ignores any service.
- **Pending changes** are kept in the cache folder (`pending/`), keyed by the source file's path, so they survive a restart, until the person forgets them.
- **The interface** is a JSON request and answer defined in `docs/data-authoring.md` and `docs/data-authoring.schema.json`. The service's address is validated like Pronto's authoring service: loopback http or https, no credentials, no redirects.

### Constitution check (change 030)

Written against the rules in AGENTS.md before the constitution was written down; each row maps to principles I, II, V, VI, IV and IX.

| Principle | How this plan meets it |
|---|---|
| Specifications precede implementation | The stories, I-01 to I-09 and the acceptance rows were written before the code, in the same commit |
| A refusal or planted defect each check catches | A removed required value, a value outside a list, two values where one is allowed, a reference to the wrong class, a field the shapes do not state, a plain statement standing in for a field, an unsafe service address, an unreadable answer, an unreachable service, a request missing its revision, a tampered page |
| Edits to Pronto records go through Pronto's authoring interface | Unchanged: item edits never touch a Pronto source (a Pronto source has no item owner) |
| Text twin, WCAG 2.2 AA | The form is ordinary labelled controls; errors are tied to their inputs with `aria-describedby` and `aria-invalid`, and summarised in an alert that takes focus; outcomes go to a live region. New colour pairs are added to the AA check in both looks |
| Measured, never predicted | `prontoview bench` measures form building and checking (I-09) on the benchmark sources in continuous integration |
| Source content is data, never markup | Every field label, value, rule message and service answer is set with `textContent`; a test plants markup in a service's reason |
| Pin dependencies | None added |

### Files

New: `src/prontoview/items.py`, `client/src/items.ts`, `docs/data-authoring.md`, `docs/data-authoring.schema.json`, `tests/test_items.py`, `tests/browser/items.cjs`. Changed: `src/prontoview/server.py` (owner, form, change, pending, `api/item`, `api/forget`), `src/prontoview/conform.py` (name, description and order of a property shape), `src/prontoview/mcp_server.py` (`item_form`, `edit_item`, `add_item`, `forget_pending`), `src/prontoview/cli.py` (`--authoring NAME=URL`), `src/prontoview/bench.py` (I-09), `client/src/api.ts`, `client/src/main.ts`, `src/prontoview/static/app.css`, `docs/using.md`, `docs/agents.md`, `README.md`.

## Complexity tracking

None.
