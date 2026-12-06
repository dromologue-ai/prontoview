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

## The page

- P-01: Search is a combobox: typing lists matches, the arrow keys move through them and Enter opens one, and the list's state is exposed to assistive technology.
- P-02: The hierarchy is a tree that loads a page of children at a time and is navigated with the arrow keys, Enter and Space.
- P-03: The focus view is drawn with WebGL, or a 2D canvas where WebGL is unavailable. Every node is a button laid over the drawing. No two labels overlap: above and below the focus, more than four terms are dealt into staggered rows, and each label is cut to the room beside it, with its full text in the twin (added by change 011).
- P-04: The text twin lists exactly the nodes of the picture, by side, and either can be shown; the two are built from one list.
- P-05: The detail panel shows the term's statements, shapes and provenance, and every named value opens that term.
- P-06: For a Pronto record in an editable source, the panel offers a form for each operation whose classes, as the contract names them, include one of the record's types. Each form is filled with the inputs Pronto gives for the record (contract 1.2.0, `GET /v1/records`), so sending it unchanged leaves the record as it was; ProntoView holds no copy of Pronto's field rules. Where Pronto says a form cannot keep the record, the form says why. Pronto's answer is shown in Pronto's words (changed by change 007).
- P-07: A high-contrast setting is offered.

## The map and the budgets

- M-01: The map shows one level of the hierarchy as tiles, each sized by the number of terms under it (a term with several parents counted under each; a cycle cut where it closes), and counts by namespace the terms outside every hierarchy.
- M-02: Opening a tile shows the level inside it, with a trail back to the whole source and a way to focus on the opened term.
- M-03: Tiles are drawn with WebGL; panning and zooming change only the view transform. A label is drawn only where it fits; every tile is listed in the map's text twin.
- M-04: The map draws up to 50,000 tiles at one level.
- B-01: `prontoview bench SOURCE` measures the first index build, opening an indexed source, the 95th percentile of navigation steps and of searches, and serving memory, and exits non-zero when any exceeds the design's budget.
- B-02: The budgets are those of the design: open within 2 seconds, navigation within 100 ms and search within 200 ms at the 95th percentile, a first index within 10 minutes, and serving memory within 2 GB, at 10 million statements.
- B-03: The map's frame rate with 50,000 tiles is measured in a browser on every run of the page tests.

## Releases and hosting

- R-01: Every push runs the tests, the browser tests, the conformance kit and the budgets, and fails if the committed client build differs from a fresh one.
- R-02: A daily job reads Pronto's published releases and, when one carries a viewer contract newer than the pin, opens a pull request with the new pin and the kit's result. Drafts and pre-releases are ignored.
- R-03: A version tag publishes the wheel, the read-only web build, the kit's report and `SHA256SUMS`, after the whole suite and the kit pass.
- R-04: The web build is reproducible, carries no token and lists only read-only API paths. A host answers them with `prontoview.hosted.ReadOnlyViewer`, which offers no edit.
- R-05: After publishing, the release sends Pronto a `viewer-released` repository dispatch event with the version, the web build's address and digest, and the contract version.
- R-06 (added by change 010): The hosted viewer on the Pronto site is ProntoView's acceptance test. Daily, by hand and after each release, a browser opens it and checks that the page answers, that scripts come only from the site, that every source is read-only and no edit path or form exists, that the Calderbank demo is offered, that a search moves the focus to a term other than the one it started on, whose picture and text twin agree and whose labels do not overlap (strengthened by change 011), that no source text becomes markup, and that the console shows no errors.

## Editing a file of your own

Added by change 008, at the owner's request of 6 December 2026: users load and edit their own ontologies in ProntoView, on their own machine.

- E-01: Started with `--edit`, ProntoView lets the page change the Turtle (.ttl) and N-Triples (.nt) files given as sources. Without `--edit`, or with `--read-only`, it changes no file, and the hosted web build never does.
- E-02: A change adds and removes whole statements whose subject and predicate are IRIs, against the revision it was read at (the SHA-256 of the file). A stale revision, a statement to remove that is not there, a statement to add that is already there, a malformed IRI or value, or an empty change is refused, and the file is left as it was.
- E-03: The file is written back atomically in one normal form: Turtle with its own prefixes, statements in the order read, new ones after the last statement about the same subject, blank nodes named in order of first use, so saving the same content twice gives the same bytes. The first change keeps a copy of the file as it was.
- E-04: Every change is kept in a history with its note, and the last change can be undone while the file is as it left it.
- E-05: The page offers, for a term in an editable file, removal of each statement, a form to add a statement, a form to add a new term (with its label, type, and parent class or broader term), and undo. Changes go through the server's same-origin and session-token checks.


- K-01: For every fixture of the kit, the facts read back from ProntoView's own views (triples, class counts, the practice hierarchy, the first practice's relations, shapes and provenance, the ontology's version and imports) equal the kit's.
- K-02: For the large fixture, its N-Triples match the kit's digest, and the triples, class counts, the practices in `d017` and the relations of `d017-p042` equal the kit's.
- K-03: Every edit of the kit, sent through ProntoView's server to Pronto's authoring service holding its fixture, gives the kit's outcome, refusals word for word; a refused edit leaves the revision unchanged and an accepted one is shown at the new revision.
- K-04: Whether a library pack loads, and why not, is Pronto's decision. With a Pronto checkout, every kit pack is checked through Pronto's authoring interface (contract 1.2.0, `POST /v1/packs/check`) and must give the kit's expectation, refusals word for word. Without one, green packs are shown from their manifests and red ones are reported as pending (changed by change 007).
- K-05: `prontoview conformance` runs the kit and exits non-zero on any failure or skipped part.

## Acceptance

| Requirement | Evidence |
|---|---|
| P-01 to P-05 | `tests/test_page.py`; for P-03, `test_labels_never_overlap_around_a_crowded_focus` (ten parents and eleven children with long labels), which fails on the build before change 011 |
| P-06 | `tests/test_page.py::test_a_pronto_record_is_edited_from_the_inputs_pronto_gives` (a real browser against Pronto's local service: the form holds the record's values, saving it unchanged is accepted and leaves the record as it was) and `tests/test_server.py::test_a_form_is_filled_from_prontos_inputs_and_saving_them_changes_nothing`, with an IRI naming no record answered as not found |
| M-01, M-04 | `tests/test_views.py` |
| M-02, M-03, B-03 | `tests/test_page.py` |
| B-01, B-02 | `tests/test_bench.py`, with a planted budget caught |
| R-02, R-04 | `tests/test_tools.py`, `tests/test_server.py` |
| R-01, R-03, R-05 | The workflows in `.github/workflows/`, exercised by the first push with the secrets and the first tag |
| C-01, C-02, C-03 | `tests/test_contract.py` |
| S-01, S-02, S-03, S-09 | `tests/test_server.py` |
| S-04 to S-08 | `tests/test_views.py` |
| E-01 to E-04 | `tests/test_editing.py`, with planted bad changes refused and the file unchanged |
| E-05 | `tests/test_page.py::test_a_file_of_ones_own_is_edited_in_the_page_and_undone` (a real browser: add a label, add a subclass, remove, undo; the file is read back) |
| M-01 to M-05 | `tests/test_mcp.py`, driven by the official MCP client (Python SDK 2.3.0) over standard input and output: a file read, changed, refused when stale or wrong, and undone; no change without `--edit`; a Pronto record changed through Pronto's service and a refusal in Pronto's words |
| R-06 | `tests/test_site.py`: the check passes on a stand-in host and catches a wrong password, a loose script policy and a planted form; `.github/workflows/site.yml` runs it on the live site |
| K-01, K-04 | `tests/test_conformance.py`, with a planted wrong expectation and a planted wrong pack refusal caught; with Pronto, no pack is pending |
| K-02 | `tests/test_conformance.py`, where the large fixture is given |
| K-03 | `tests/test_conformance.py`, where a Pronto checkout is given, with a planted wrong refusal caught |
