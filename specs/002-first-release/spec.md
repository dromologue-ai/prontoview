# ProntoView: first release

Status: in progress, 6 December 2026. This specification states what the first release does, requirement by requirement, with the evidence for each. The design it follows is [specs/001-design](../001-design/spec.md).

## Contract

- C-01: ProntoView names one Pronto viewer contract version and the SHA-256 digest of its archive in `contract/lock.json`, and reads Pronto's vocabulary, shapes, operation table, authoring interface and conformance kit only from that archive.
- C-02: Before reading the contract, ProntoView checks the archive against the lock and every file against the archive's manifest, and refuses a contract that fails either check.
- C-03: A Pronto record written against a vocabulary major version the contract does not cover is shown read-only, with the reason.

## Server and index

- S-01: The server listens on the loopback address only. Every API request needs the session token, given once in the address the command prints and then held in an HttpOnly, same-site cookie.
- S-02: A request whose `Host` is not the server's own address is refused. A change must also carry the server's own `Origin` and the token in a header.
- S-03: Every answer carries a content security policy that allows scripts only from the server itself, with no inline script. Source text is sent as JSON data and the client puts it on the page only as text.
- S-04: A source is RDF files in Turtle, N-Triples, N-Quads, TriG, RDF/XML, JSON-LD or N3 (optionally gzip-compressed), a folder of them, or a Pronto framework folder. Its index is built once per content digest and reused while the content is unchanged; a source that does not parse leaves no index.
- S-05: Search is type-ahead over labels, synonyms, local names and definitions, ranked by match and then by how central the term is.
- S-06: The tree starts at the terms with children and no parent and opens a page at a time, with each child's own count.
- S-07: The focus view shows the term with its parents, children, outgoing and incoming relations, one group per relation. A group of more than ten opens into at most ten ranges named by their first and last labels, at most three levels deep, and then lists its members a page at a time.
- S-08: The detail panel shows every statement about the term, the shapes that target its types (the contract's and the source's own) and its provenance.
- S-09: Edits are accepted only for a Pronto source with an authoring service configured. Each names an operation from the contract's operation table and only the fields its input schema lists, and is sent to the authoring interface's operations path; Pronto's answer, refusal included, is passed back unchanged, and an accepted edit reopens the source at the new revision.

## Conformance

- K-01: For every fixture of the kit, the facts read back from ProntoView's own views (triples, class counts, the practice hierarchy, the first practice's relations, shapes and provenance, the ontology's version and imports) equal the kit's.
- K-02: For the large fixture, its N-Triples match the kit's digest, and the triples, class counts, the practices in `d017` and the relations of `d017-p042` equal the kit's.
- K-03: Every edit of the kit, sent through ProntoView's server to Pronto's authoring service holding its fixture, gives the kit's outcome, refusals word for word; a refused edit leaves the revision unchanged and an accepted one is shown at the new revision.
- K-04: The green library packs are shown with the kit's identity, kind and size. Whether a red pack loads is Pronto's decision, reported as pending until the contract offers a way to ask for it.
- K-05: `prontoview conformance` runs the kit and exits non-zero on any failure or skipped part.

## Acceptance

| Requirement | Evidence |
|---|---|
| C-01, C-02, C-03 | `tests/test_contract.py` |
| S-01, S-02, S-03, S-09 | `tests/test_server.py` |
| S-04 to S-08 | `tests/test_views.py` |
| K-01, K-04 | `tests/test_conformance.py`, with a planted wrong expectation caught |
| K-02 | `tests/test_conformance.py`, where the large fixture is given |
| K-03 | `tests/test_conformance.py`, where a Pronto checkout is given, with a planted wrong refusal caught |
