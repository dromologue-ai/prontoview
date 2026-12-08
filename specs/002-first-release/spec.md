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
- P-03: The focus view is drawn with WebGL, or a 2D canvas where WebGL is unavailable. Every node is a button laid over the drawing. The layout is radial: the focus at the centre and every other term evenly round it, parents from the top, outgoing relations to the right, children below and incoming relations to the left, in one ring or two. No two labels overlap: labels that would touch push each other apart, and where the picture is too small a crowded label is cut shorter, with its full text in its title and in the twin (changed by changes 011 and 012).
- P-08 (added by change 012): A person can move any term in the picture by dragging it, or by pressing Alt with an arrow key; the moved term stays where it is put, the others make room so nothing overlaps, a drag never opens the term, and Reset layout puts every term back.
- P-04: The text twin lists exactly the nodes of the picture, by side, and either can be shown; the two are built from one list.
- P-05: The detail panel shows the term's statements, shapes and provenance, and every named value opens that term.
- P-06: For a Pronto record in an editable source, the panel offers a form for each operation whose classes, as the contract names them, include one of the record's types. Each form is filled with the inputs Pronto gives for the record (contract 1.2.0, `GET /v1/records`), so sending it unchanged leaves the record as it was; ProntoView holds no copy of Pronto's field rules. Where Pronto says a form cannot keep the record, the form says why. Pronto's answer is shown in Pronto's words (changed by change 007).
- P-07: A high-contrast setting is offered.
- P-09 (added by change 012, changed by change 014): The page wears the Pronto site's look: its dark ink ground, warm paper-white type, gold for the one action and the marks, Newsreader for headings and reading text, IBM Plex Sans for controls and IBM Plex Mono for eyebrows. The three typefaces ship with ProntoView under the SIL Open Font Licence, so the page looks the same on every machine and loads nothing from elsewhere. A host that serves the web build must allow `font-src 'self'` and serve `.woff2` files.

## Sources and their views

Added by change 012, at the owner's request of 6 December 2026.

- V-01: Each source says what it is: its title and description, from the header it declares (an `owl:Ontology` or `skos:ConceptScheme`) or from the host or command line, which win; and its kind. A source that declares SKOS concepts or a concept scheme and no class is a vocabulary; anything else is an ontology. A host or `--about NAME=KIND` may say otherwise.
- V-02: The page shows the source's kind, title and description above everything else, and the source picker groups ontologies and vocabularies apart.
- V-03: Four views are offered for every source: the picture, a table, the map and the picture as text. A vocabulary opens as the table, an ontology as the picture.
- V-04: The table lists every named term in label order, a page at a time, with its definition and its synonyms, and can be filtered; a name opens the term in the picture. Hosts answer it through the read-only `api/search` path with `table=1`, so a host needs no new path.
- V-05: Started with `--workspace DIR`, ProntoView opens every Turtle file in the folder for editing and lets the page and the MCP server (`create_file`) make a new, empty ontology or vocabulary there, named with letters, digits, hyphens and underscores only and never over an existing file. `prontoview new FILE` does the same from the command line.
- V-06: In an editable file, the table and an empty source offer a form to add a term with its name, definition, synonyms and broader term or superclass: a SKOS concept in the vocabulary's scheme, or an OWL class.
- V-07: A host gives the page a link back to its own site (by default the page one level above the viewer); the page shows it in the masthead. Only a relative or http(s) address becomes a link.
- V-09 (added by change 014): A host may describe its own site to the page: its brand, its product, the site's sections and the pages of the section the viewer sits in, marking the current one (`ReadOnlyViewer(frame=...)`, `Session(frame=...)`). The page draws them as the site's masthead, so the viewer sits inside the site's navigation. Without a frame the masthead names ProntoView. Only a relative or http(s) address becomes a link, and nothing the host passes becomes markup.
- V-10 (added by change 015): Every source shows its rules. The Rules view lists the SHACL node shapes it declares, in label order with the classes each targets, and opens each to say its rules in plain words; a term's detail shows the rules of every shape that is the term, targets it, or targets one of its types, with the contract's own shapes for a Pronto record. Each constraint SHACL Core defines is said in words, nested shapes (`sh:or`, `sh:and`, `sh:xone`, `sh:not`, `sh:node`, qualified shapes) as nested lists, property paths in words and query constraints with their query. A constraint the page has no words for is shown by its name, so none is hidden. Hosts answer this through the read-only `api/overview` and `api/term` paths.
- V-11 (added by change 015): In an editable file, a class or a shape offers a form to define a rule: the property, required or not, at most one value or not, what each value is (text, number, whole number, date, yes or no, web address, a thing of a class, one of a list), a pattern and a message. It is written as a named property shape on the class's shape, made and named after the class when there is none, with the list of allowed values made of named cells, so no blank node is written and every rule can be removed and undone. The MCP server's `add_rule` makes the same statements as the form.
- V-12 (added by change 016): The page offers Create everywhere, on a hosted site as well as locally: a vocabulary, a taxonomy or an ontology, with its title, namespace and description. With a workspace it is a file there by default; otherwise it is a draft kept in the browser's own storage, listed with the sources, answering every view and form as a source does (table, picture, tree, map, text, rules, Add a term, Add a rule, undo) and never sent to the server or the host. Open a file reads a Turtle or N-Triples file from the person's computer into a draft. A draft can be downloaded as Turtle and deleted, after a second press. On a read-only host, creating, editing, downloading and deleting send the host no request but GETs.
- V-13 (added by change 016): A vocabulary with at least two broader or narrower links covering at least half its concepts is a taxonomy, shown first as the picture of its tree; `create_file`, `prontoview new` and the page make a taxonomy as a concept scheme. The detail panel of an editable term offers Add a narrower term (a vocabulary or taxonomy) or Add a subclass (a class), prefilled with the term.
- V-14 (added by change 018): Every source is read as two layers, and the page says which a term is in. The ontology is the structure and the rules: classes, properties, shapes, headers, concept schemes and their concepts, and every term the data uses as a type or a property. The data is everything else with statements of its own: the items that instantiate the ontology. When a source holds data, the page offers a switch between the two, with the count of each; the tree, the table and the map show one layer at a time; search finds both and marks the data; and a term's detail opens with its layer and, for an item, the classes it belongs to. A source whose ontology layer holds nothing but its header is data, and opens on its data.
- V-15 (added by change 018): A data source can be mapped onto an ontology source: by a host or `Session(about={'data': {'ontology': 'name'}})`, with `--map DATA=ONTOLOGY` on the command line, with the MCP server's `map_data`, and in the page with Map a data file, which reads a Turtle, N-Triples, N-Quads or TriG file into a draft of data mapped onto the open source, whether that is a source on the server or a draft. The mapped data is read with the ontology: every term the ontology describes is in the ontology layer. The page shows the items by class with their counts, marks each class and property the data uses that the ontology does not define, and lists the items of one class in the table, with their class.
- V-16 (added by change 018): Each item of data is checked against the SHACL rules that apply to it: those of every shape that targets one of its classes, or a class above one of them, or is itself such a class. The core of SHACL is checked (counts, class, datatype, node kind, allowed values, required value, pattern, length and numeric bounds, on a property or its inverse); any other rule is named as not checked. An item's detail says whether it meets every rule that applies, or which it does not, in plain words. The page and the MCP server's `check_data` check the whole data: how many items meet every rule, how many have no rule, how many do not, the commonest problems and the first items that fail. A draft is checked in the browser with the same rules in the same words as the server. Hosts answer all of this through the read-only `api/overview`, `api/term` and `api/search` paths (`layer`, `class` and `check=1`), so a host needs no new path.
- V-08: Search finds terms by their synonyms and definitions as well as their labels (corrected by change 012: before it, each term's definition was indexed where its synonyms belonged).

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
- R-06 (added by change 010): The hosted viewer on the Pronto site is ProntoView's acceptance test. Daily, by hand and after each release, a browser opens it and checks that the page answers, that scripts come only from the site, that every source is read-only and no edit path or form exists, that the Calderbank demo is offered, that a search moves the focus to a term other than the one it started on, whose picture and text twin agree and whose labels do not overlap (strengthened by change 011), that no source text becomes markup, and that the console shows no errors. From change 012 it also checks that the Calderbank demo is labelled as a fictional example, that the page links back to the site, that no two labels overlap on the starting view or after a term is dragged, and that every vocabulary opens as a table of terms and definitions. From change 014 it also checks the site's dark ground, that the site's three typefaces load from the site, that the site's navigation surrounds the viewer with the current section marked, and that no link on the page runs script. From change 015 it checks that the demo's rules are listed and said in words, and from change 016 that a visitor can create a vocabulary and add a term while the site receives no write. From change 019 the page is held to the checks of the release it serves, found by matching the served app.js against each release, because a release reaches the site only at Pronto's next deploy.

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
| P-01 to P-05 | `tests/test_page.py`; for P-03, `test_labels_never_overlap_around_a_crowded_focus` (ten parents and eleven children with long labels), which fails on the build before change 011, and `test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap` (a first view as crowded as the Calderbank demo's, at two window sizes), on which the build before change 012 shows three overlaps |
| P-08 | `tests/test_page.py::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`: a drag lands where it is dropped and does not open the term, Alt and an arrow move a term 16 pixels, nothing overlaps after either, Reset puts it back and a plain click still opens it |
| P-09 | Reviewed by eye against the site's own stylesheet; the page tests confirm it loads nothing from elsewhere |
| V-01, V-04, V-05, V-07, V-08 | `tests/test_sources.py`, with bad names, kinds, titles and namespaces refused and nothing written; `tests/test_mcp.py::test_a_harness_makes_a_vocabulary_adds_a_term_and_reads_it_as_a_table` |
| V-02, V-03, V-06 | `tests/test_page.py::test_a_vocabulary_is_made_in_the_page_and_filled_from_its_table` (a real browser: make a vocabulary, add a term with a definition and synonyms from its table, filter, open it); `tests/test_site.py` for a host's vocabulary |
| P-06 | `tests/test_page.py::test_a_pronto_record_is_edited_from_the_inputs_pronto_gives` (a real browser against Pronto's local service: the form holds the record's values, saving it unchanged is accepted and leaves the record as it was) and `tests/test_server.py::test_a_form_is_filled_from_prontos_inputs_and_saving_them_changes_nothing`, with an IRI naming no record answered as not found |
| M-01, M-04 | `tests/test_views.py` |
| V-09 | `tests/test_site.py`: the frame is drawn with its current section, a planted `javascript:` link becomes no link, and a host with no frame fails the site check |
| V-10 | `tests/test_rules.py::test_every_shape_is_listed_and_each_term_carries_the_rules_that_bear_on_it`; `::test_each_rule_is_said_in_plain_words_and_none_is_hidden` (every Core constraint of the fixture in words, a constraint with no words still shown by name); `tests/test_page.py` for a Pronto record's contract shape; `tests/test_site.py`, where a demo with no shapes fails the site check |
| V-12 | `tests/test_drafts.py` (a real browser on a read-only stand-in host: a taxonomy and an ontology created, terms, a narrower term and a rule added, a change undone, the ontology downloaded and read back, the drafts kept across a reload, a file opened, a draft deleted, and no request but GETs reaching the host); `tests/test_site.py`, where the site check creates a vocabulary and adds a term |
| V-13 | `tests/test_sources.py::test_a_vocabulary_arranged_from_broad_to_narrow_is_a_taxonomy` (one broader link stays a vocabulary); `tests/test_drafts.py` for a taxonomy made in the page |
| V-14, V-15, V-16 | `tests/test_layers.py`: a mixed file split into its layers, data alone read as data, an unknown layer refused; mapped data counted by class with an undefined class and property named, and the same data unmapped knowing none of the classes; items checked, with a switched-off shape judging nothing and every core rule's failure said; `--map` with a wrong name refused; and a real browser on a read-only stand-in host, where the host's mapping, the visitor's mapping onto the host's ontology and onto a draft of it give the same counts, warnings and check, and the host sees no request but GETs |
| V-11 | `tests/test_rules.py::test_a_rule_is_defined_on_a_class_in_the_page_shown_in_words_and_removed` (a real browser: a rule on a class with a shape and on one without, removed again; a read-only source offers no form; `add_rule` over MCP gives the same statements as the page) |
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
| R-06 | `tests/test_site.py`: the check passes on a stand-in host and catches a wrong password, a loose script policy, a planted form, and a host that neither labels its demo nor links home; `.github/workflows/site.yml` runs it on the live site; `tests/test_served_release.py` names the release a served build comes from, newest first, and names none for a planted build |
| K-01, K-04 | `tests/test_conformance.py`, with a planted wrong expectation and a planted wrong pack refusal caught; with Pronto, no pack is pending |
| K-02 | `tests/test_conformance.py`, where the large fixture is given |
| K-03 | `tests/test_conformance.py`, where a Pronto checkout is given, with a planted wrong refusal caught |
