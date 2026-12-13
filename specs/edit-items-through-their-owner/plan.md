# Implementation plan: edit the data mapped onto an ontology, through the data's own owner

Specification: [spec.md](spec.md). Requirements: I-01 to I-09 in [specs/002-first-release/spec.md](../002-first-release/spec.md#editing-items-through-their-owner). Change record: [changes/030](../../changes/030-edit-items-through-their-owner.md).

## Technical context

Python 3.11 server (`src/prontoview`) on pyoxigraph 0.5.13, a TypeScript client (`client/src`) built with esbuild into `src/prontoview/static/app.js`, an MCP server on standard input and output, tests with pytest 8.4.2 and Playwright 1.55.0 under Node 22. No new dependency: the tests' JSON Schema check uses jsonschema, already locked as a dependency of the pinned MCP SDK.

## Constitution check

ProntoView's constitution is [AGENTS.md](../../AGENTS.md).

| Principle | How this plan meets it |
|---|---|
| Specifications precede implementation | The stories, I-01 to I-09 and the acceptance rows were written before the code, in the same commit |
| A refusal or planted defect each check catches | A removed required value, a value outside a list, two values where one is allowed, a reference to the wrong class, a field the shapes do not state, a plain statement standing in for a field, an unsafe service address, an unreadable answer, an unreachable service, a request missing its revision, a tampered page |
| Edits to Pronto records go through Pronto's authoring interface | Unchanged: item edits never touch a Pronto source (a Pronto source has no item owner) |
| Text twin, WCAG 2.2 AA | The form is ordinary labelled controls; errors are tied to their inputs with `aria-describedby` and `aria-invalid`, and summarised in an alert that takes focus; outcomes go to a live region. New colour pairs are added to the AA check in both looks |
| Measured, never predicted | `prontoview bench` measures form building and checking (I-09) on the benchmark sources in continuous integration |
| Source content is data, never markup | Every field label, value, rule message and service answer is set with `textContent`; a test plants markup in a service's reason |
| Pin dependencies | None added |

## Design

- **Fields from the rules.** `items.fields` reads the shapes through `conform.Rules`, the same reader V-16 uses, and merges property shapes by path. `conform.py` now also keeps each property shape's `sh:name`, `sh:description` and `sh:order`, which are not rules and change no check.
- **Checking a change without writing it.** `items.Overlay` wraps the index's store with the statements a change adds and removes. A shallow copy of the source's `Rules` reads through it, so the check is the V-16 check on the item as it would be, with no copy of the data and no write.
- **One code path.** The page's form and MCP's tools both call `Session.item_change`, which builds the change set, checks it, writes the request with sorted keys and no spaces, and sends it to the owner. The page first calls it with `check_only`, so the rule's words appear before anything leaves; the server checks again when it sends.
- **The owner.** `Session.item_owner` decides: a named service wins; else the person's own `.ttl` or `.nt` file opened with `--edit`; else, for an `.nq` or `.trig` file with `--edit`, a refusal that says why; else no edit. A read-only session has none, and ignores any service.
- **Pending changes** are kept in the cache folder (`pending/`), keyed by the source file's path, so they survive a restart, until the person forgets them.
- **The interface** is a JSON request and answer defined in `docs/data-authoring.md` and `docs/data-authoring.schema.json`. The service's address is validated like Pronto's authoring service: loopback http or https, no credentials, no redirects.

## Files

New: `src/prontoview/items.py`, `client/src/items.ts`, `docs/data-authoring.md`, `docs/data-authoring.schema.json`, `tests/test_items.py`, `tests/browser/items.cjs`. Changed: `src/prontoview/server.py` (owner, form, change, pending, `api/item`, `api/forget`), `src/prontoview/conform.py` (name, description and order of a property shape), `src/prontoview/mcp_server.py` (`item_form`, `edit_item`, `add_item`, `forget_pending`), `src/prontoview/cli.py` (`--authoring NAME=URL`), `src/prontoview/bench.py` (I-09), `client/src/api.ts`, `client/src/main.ts`, `src/prontoview/static/app.css`, `docs/using.md`, `docs/agents.md`, `README.md`.
