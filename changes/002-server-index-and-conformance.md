# 002 The server, the index and the conformance kit

Tier: first. 6 December 2026. Specs: 001-design (architecture, making large ontologies easy, security), 002-first-release (S-01 to S-09, K-01 to K-05).

## Scope
Makes true: ProntoView opens RDF files or a Pronto framework folder, indexes them once per content digest (Oxigraph for the statements, SQLite for terms, links, the hierarchy, shapes and full-text search), and answers search, the tree, the focus view with grouped relations and the detail panel over a loopback server with a session token. It passes the pinned contract's conformance kit: the facts of every fixture, the large fixture of 1,200,408 triples, and every kit edit sent through ProntoView's server to Pronto's authoring interface.
Would be wrong if: a kit fact or edit outcome differs; a refused edit changes the revision; a group shows more than ten entries or nests more than three levels; the API answers without the token, from a foreign host or origin; a plain ontology accepts an edit; or an edit names a field its operation does not take.
Builds on: change 001; Pronto change 056 (operations through the authoring interface).
Extends: `src/prontoview/index.py`, `views.py`, `server.py`, `conformance.py`, `cli.py`.

## Oracle
`tests/test_views.py`, `tests/test_server.py`, `tests/test_conformance.py`. Each control carries its refusal: a planted wrong fixture expectation and a planted wrong refusal are both caught; a source that does not parse leaves no index; requests without the token, from a foreign host or origin, or to a path outside `static/` are refused.

## Specify
Added S-01 to S-09 and K-01 to K-05 in `specs/002-first-release/spec.md`.

## Ship
Measured on the 1.2M-triple fixture in this session (not yet in continuous integration): first index 21 s, reopen 11 ms, search 22 ms, focus 1 to 48 ms (the 48 ms case is the class with 50,000 members), children 1 ms, roots 44 ms, peak memory while building 960 MB.
Open: whether a red library pack loads is Pronto's decision, and the contract gives a viewer no way to ask for it; the kit's fifteen red packs are reported as pending, not judged. Pronto needs a pack-check path in the authoring interface for these to pass.
Verdict: the kit passes with that one gap. Next: the browser client.
