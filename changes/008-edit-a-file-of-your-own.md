# 008 Edit a file of your own

Tier: standard. 6 December 2026. Spec 002-first-release (E-01 to E-05 added). The owner asked on 6 December 2026 that users load and edit their own ontologies in ProntoView, and that every edit also be possible over MCP (change 009).

## Scope
Makes true: a person can open their own Turtle or N-Triples ontology with `prontoview serve FILE --edit`. In the page they can remove statements, add statements and new terms, and undo, and each change is checked, written to the file and kept in a history. The same session methods will serve the MCP server.
Would be wrong if: a refused change alters the file; two changes overwrite each other; a file changes without `--edit` or in a read-only session; saving the same content gives different bytes; undo loses a later change; or a change reaches the server without the same-origin and token checks.
Builds on: changes 002 and 003 (the session, the server's controls, the detail panel), change 007 (Pronto records still edit through Pronto).
Extends: `src/prontoview/editing.py` (new), `Session.change`, `undo`, `changes`, `operate`, `record` (the logic moved out of the HTTP handler so the MCP server shares it), `/api/change`, `/api/undo`, `/api/changes`, `prontoview serve --edit`, `index.default_cache`; in the page, Remove buttons, the Add a statement and Add a new term forms, and Undo.

## Oracle
`tests/test_editing.py` (11 tests: write back, stable bytes, six planted bad changes, stale revision, server controls, read-only) and `tests/test_page.py::test_a_file_of_ones_own_is_edited_in_the_page_and_undone` (a real browser; the file is read back).

## Ship
Whole suite: 47 passed, 2 skipped (the large fixture, which CI supplies).
Verdict: local editing of any Turtle or N-Triples ontology. Left open: SHACL validation of a change against the file's own shapes; editing statements about blank nodes; RDF/XML and other formats; incremental reindexing for very large files (each change reindexes the file).
