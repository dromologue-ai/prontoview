# 003 The browser client

Tier: first. 6 December 2026. Specs: 001-design (ways in, reading a term, editing graphically, accessibility), 002-first-release (P-01 to P-07).

## Scope
Makes true: the page offers search as a keyboard combobox, the hierarchy as a lazy tree navigated with the arrow keys, the focus view drawn with WebGL with a text twin built from the same nodes, the detail panel, and, for a Pronto source with an authoring service, an edit form for each operation the contract lists for the record's kind, filled from the record and sent to Pronto, whose answer is shown in its own words.
Would be wrong if: the picture and the twin list different nodes; any source text reaches the page as markup; a refusal is reworded or lost; the page logs an error in normal use; the tree cannot be used without a mouse.
Builds on: change 002 (the server and its API).
Extends: `client/` (TypeScript, built with esbuild into `src/prontoview/static/app.js`), `src/prontoview/static/`, the server's page with the session token in a meta element, thread-local database connections, natural label order.

## Oracle
`tests/test_page.py` drives the page in Chromium: search by keyboard, picture and twin in step, the tree by keyboard, no console errors, and a planted label holding an `<img onerror>` element shown as text with no element created. `tests/test_server.py::test_many_requests_at_once_are_answered` failed first (one shared SQLite connection across threads gave `bad parameter or other API misuse`) and passes with one connection per thread. `tests/test_views.py::test_members_are_in_natural_order` puts Test 2 before Test 10.
Checked by hand in this session against Pronto's local authoring service holding the worked example: a save refused with "Unknown measure: invented-measure", then accepted as a new revision, which the view showed at once.

## Specify
Added P-01 to P-07 in `specs/002-first-release/spec.md`.

## Ship
Verdict: the client works end to end. Left open, both for Pronto to settle in the contract: the operation table does not say which vocabulary class each operation kind edits (the client keeps one small mapping until it does), nor how a record's stored fields map to an operation's inputs (fields the client cannot fill are named on the form before saving). Next: the map and the measured budgets.
