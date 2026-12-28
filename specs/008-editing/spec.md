# Feature specification: editing

**Folder**: `specs/008-editing/` | **Status**: Active | **Changes**: 002, 003, 007, 008, 012, 016, 030, 036, 059, 095

ProntoView edits four kinds of thing, each through its proper owner; a file in somebody else's GitHub repository is edited
as a copy with the same forms and proposed to its owner (spec 014). An **implementer's record** is changed only
through the implementer's authoring interface, with an operation its vocabulary declaration lists (spec 003), so the
implementer's checks decide. A **file of your own** (Turtle, TriG, N-Triples, N-Quads or JSON-LD) is changed by
ProntoView itself, in place, when the person starts it with `--edit` or `--workspace`. A **draft** lives only in the
browser's own storage, on any host, and is never sent anywhere. An **item** of mapped data (spec 006) is changed through
its own owner: a data authoring service the person or host names, or, with none, the person's own file.

## User scenarios and testing

### User story 1: change an implementer's record through its authoring service (priority P1)

**Acceptance scenarios**:

1. **Given** an editable records source, **when** a form for one of the record's operations opens, **then** it is filled
   with the implementer's inputs, and sending it unchanged leaves the record as it was.
2. **Given** an operation or field the declaration does not list, or a plain ontology, **then** it is refused.
3. **Given** the implementer refuses, **then** the refusal is shown in its words and nothing changes.

### User story 2: edit my own ontology file (priority P1)

**Acceptance scenarios**:

1. **Given** `serve FILE --edit`, **when** a person adds a label and a subclass, removes a statement and undoes, **then**
   the change is written into the file each time and the rest of it stays as it was.
2. **Given** a stale revision or a planted bad change, **then** it is refused and the file is unchanged.
3. **Given** no `--edit`, or `--read-only`, **then** no file is opened for editing.

### User story 3: start a vocabulary from nothing (priority P2)

**Acceptance scenarios**:

1. **Given** `--workspace DIR`, **when** a person creates a vocabulary, **then** a new file is made there, never over
   another and only with a safe name, and terms are added from the table.

### User story 4: try things on a read-only host (priority P2)

**Acceptance scenarios**:

1. **Given** a read-only host, **when** a visitor creates, edits, undoes, downloads, reloads and deletes drafts, **then**
   the drafts behave as sources do and the host receives no request but GETs.

### Edge cases

- Undoing a change gives back the same bytes.
- An empty change, a malformed IRI or a statement already there is refused.

## Requirements

- S-09 (changed by change 036): Edits are accepted only for a records source (`--records`) with an authoring service configured. Each names an operation from the operation table the implementer's vocabulary declaration lists and only the fields its input schema lists, and is sent to the authoring interface's operations path; the implementer's answer, refusal included, is passed back unchanged, and an accepted edit reopens the source at the new revision.
- P-06 (changed by changes 007 and 036): For a record in an editable records source, the panel offers a form for each declared operation whose classes include one of the record's types. Each form is filled with the inputs the implementer gives for the record (`GET /v1/records`), so sending it unchanged leaves the record as it was; ProntoView holds no copy of the implementer's field rules. Where the implementer says a form cannot keep the record, the form says why. The implementer's answer is shown in its own words.
- E-01 (changed by change 095): Started with `--edit`, ProntoView lets the page change the Turtle (.ttl), TriG (.trig), N-Triples (.nt), N-Quads (.nq) and JSON-LD (.jsonld, .json) files given as sources. Without `--edit`, or with `--read-only`, it changes no file, and the hosted web build never does.
- E-02 (changed by change 095): A change adds and removes whole statements, each with its graph where the file has named graphs, whose predicate is an IRI and whose subject is an IRI or a thing the file gives no name, against the revision it was read at (the SHA-256 of the file). A stale revision, a statement to remove that is not there, a statement to add that is already there, a malformed IRI or value, or an empty change is refused, and the file is left as it was.
- E-03 (changed by change 095): The change is written into the file's own text, so that every byte it does not concern stays (GF-08), and saved atomically. Where that text cannot be followed, the file is written in one normal form instead and the answer says so: its own prefixes, statements in the order read, new ones after the last statement about the same subject, blank nodes named in order of first use, so writing the same content twice gives the same bytes. The first change keeps a copy of the file as it was.
- E-04: Every change is kept in a history with its note, and the last change can be undone while the file is as it left it, which gives back the bytes there were.
- E-05: The page offers, for a term in an editable file, removal of each statement, a form to add a statement, a form to add a new term (with its label, type, and parent class or broader term), and undo. Changes go through the server's same-origin and session-token checks.
- V-05: Started with `--workspace DIR`, ProntoView opens every Turtle file in the folder for editing and lets the page and the MCP server (`create_file`) make a new, empty ontology or vocabulary there, named with letters, digits, hyphens and underscores only and never over an existing file. `prontoview new FILE` does the same from the command line.
- V-06: In an editable file, the table and an empty source offer a form to add a term with its name, definition, synonyms and broader term or superclass: a SKOS concept in the vocabulary's scheme, or an OWL class.
- V-12 (added by change 016): The page offers Create everywhere, on a hosted site as well as locally: a vocabulary, a taxonomy, an ontology or a graph (spec 017 GF-13), with its title, namespace and description. With a workspace it is a file there by default; otherwise it is a draft kept in the browser's own storage, listed with the sources, answering every view and form as a source does (table, picture, tree, map, text, rules, Add a term, Add a rule, undo) and never sent to the server or the host; it is sent elsewhere only where the person signs in and saves it (spec 016). Open a file reads a file from the person's computer into a draft, in the forms V-56 names. A draft can be downloaded, as Turtle or in another format that can hold it (GF-11), and deleted, after a second press. On a read-only host, creating, editing, downloading and deleting send the host no request but GETs.
- V-43 (added by change 059): A class of an ontology that the person can change (a draft, or a file opened with editing) offers two forms in words, without identifiers: **Link it to another class**, which takes what the link says and the class it leads to, and adds an `owl:ObjectProperty` with that label, this class as its `rdfs:domain` and that class as its `rdfs:range`, making the class too when the ontology has none of that name (matched without regard to case); and **Give it a detail**, which takes a name and a kind (text, a number, a whole number, a date, yes or no, a web address) and adds an `owl:DatatypeProperty` with this class as its domain and the matching XML Schema datatype as its range. Identifiers are made from the names in the ontology's namespace. Each is one change, undone as any other.
- V-55 (added by change 087): A draft is kept in a database in the browser, whole, with what each of its last 50 changes
  did, so its size and the number of edits are bounded by the browser's own allowance and not by a store of 5 MB. The page
  says that a file is opened, a draft made or a change saved only once the browser has kept it; when it could not, the
  page says so and why, and what was kept before stays as it was. A change made against a draft that another tab has
  changed is refused, never written over it. Drafts kept by an earlier release are moved, with their history. Where the
  browser offers no such store, drafts work until the page closes and the page says that they are not kept.
- V-56 (added by change 088): A file opened in the browser may be Turtle, N-Triples, N-Quads, TriG, RDF/XML (`.owl`,
  `.rdf`) or JSON-LD, and becomes the same statements the server would read from it. Which one it is comes from the file
  itself where its name does not settle it. The reader of RDF/XML and JSON-LD is a script of its own on the page's host,
  asked for only when such a file is opened. Nothing a file names is fetched, and an XML short name made from others is
  refused. A file that is not read, or is cut short, is refused whole, in words that say why.
- V-57 (added by change 089): Where its host asks for one (`prontoview publish --start`), the page opens on a start page
  and not on a source: make a new one, open a file by choosing it or dropping it, carry on with any draft kept in this
  browser, or view an example or take a copy of it to change. A source opened from there has its own place in the
  browser's history, so Back returns to the start page, and **Start page** in the menu does too. A file that is not read
  is refused there, in words. On every page, a file dropped on it opens as one chosen does, a published source offers
  **Edit a copy**, which leaves the original as it was, and a draft's **Download** is in the menu (it stood beside it until change 093), in the format the person picks (GF-11).

### Key entities

- **Revision**: the SHA-256 of a file as read; a change names the revision it was made against.
- **Change**: whole statements to add and remove, with a note; kept in a history beside the cache.
- **Draft**: a source held in the browser's storage, answering every view as a source does.

## Editing items through their owner

Added by change 030, at the owner's request of 13 December 2026, 11:25: "Feature request: edit the data mapped onto an
ontology, through the data's own owner." Folded into this folder from `specs/edit-items-through-their-owner` by change 031.

### Terms

- **Item**: a named term in the data layer of a source (V-14), an instance of one or more of the ontology's classes.
- **Field**: one property shape that applies to an item, shown as one control in a form.
- **Change set**: the statements to add and the statements to remove, each with an IRI subject and predicate, stated against the revision of the source it was read at. In an N-Quads or TriG source each statement names its graph.
- **Revision**: the SHA-256 of the source file's bytes as ProntoView read it (E-02), or for a folder its index digest.
- **Data authoring service**: a program the person or host names that receives change sets for one data source and decides what happens to them. It answers applied, proposed or refused.
- **Owner**: whoever decides what happens to a change set: a data authoring service when one is named, otherwise the person's own file opened with `--edit`.

### User stories

#### Story 1: edit an item with a form built from the rules (priority P1)

A person looking at an item of their mapped data opens Edit and changes its values in a form whose fields are the property shapes that apply to the item, so they change the data in the ontology's terms without writing statements.

Why P1: every other story needs the form and the change set it makes.

Independent test: open an item of the fixture, compare the form's fields with the shapes, change one value, and read the change set the form makes.

Acceptance scenarios:

1. Given an item of a class with shapes, when the person opens Edit, then the form has exactly one field per property shape that applies (its label, its datatype or class, whether it is required, whether it takes at most one value, an allowed list as a choice, a reference to another item chosen by search among the items of the right class), each filled with the item's present values.
2. Given a property the item uses that no shape describes, when the form opens, then the statement is listed apart as a plain statement that can be removed, and a plain statement can be added, as E-05 does.
3. Given a class with shapes, when the person chooses Add an item, then the form is the same fields, empty, for a new item of that class.
4. Given a field the shapes do not state, when a change names it, then the change is refused.

#### Story 2: a change that breaks a rule never leaves (priority P1)

Before anything is sent, ProntoView checks the item as it would be after the change against every rule that applies, with the V-16 checker.

Independent test: plant a change that removes a required value and one that sets a value outside an allowed list; both are blocked with the rule's words and the owner receives nothing.

Acceptance scenarios:

1. Given a change that breaks a violation-level rule, when the person sends it, then it is blocked, the rule's words are shown beside the field and in a summary announced to a screen reader, and the owner receives nothing.
2. Given a change that breaks only a warning-level rule, when the person sends it, then the warning is shown and the change goes.
3. Given the same blocked change over MCP, when `edit_item` is called, then the answer is an error with the same rule's words, and the owner receives nothing.

#### Story 3: the change goes to the data's owner (priority P1)

A person whose data lives elsewhere (a database, another file format, an approval process) names a data authoring service for the source. ProntoView sends it the change set as documented JSON and shows its answer in its own words.

Independent test: a stand-in service in each of three modes, apply, propose and refuse.

Acceptance scenarios:

1. Given a service in apply mode, when a valid change is sent, then the service receives the documented JSON, the source is reopened, and the page shows the item at the new revision with the service's words.
2. Given a service in propose mode, when a valid change is sent, then the item lists the pending change with its reference and approver, and what the page shows of the data is unchanged.
3. Given a service in refuse mode, when a valid change is sent, then the reason is shown in the service's words and nothing changes: no pending entry, no history, no file change.
4. Given a service is named for a source, when a change is sent, then no file is written, even when the source is a Turtle file opened with `--edit`.
5. Given no service is named and the source is the person's own Turtle file opened with `--edit`, when a valid change is sent, then it is applied to the file as E-02 and E-03 apply one, with history and undo.

#### Story 4: named graphs are kept (priority P2)

Independent test: an N-Quads source with a service receives statements that name their graphs; an N-Quads source with no service is refused with the reason, and the file is unchanged.

Acceptance scenarios:

1. Given an N-Quads or TriG source with a service, when a change is sent, then every statement names the graph it is in (removals the graph they were read from, additions the graph of the item's type statement).
2. Given an N-Quads or TriG file with no service, when a change is sent, then it is refused with the reason and the file is not flattened.

#### Story 5: the same over MCP (priority P1)

Independent test: the same edit from the page and from `edit_item` reaches the stand-in service as the same bytes.

Acceptance scenarios:

1. Given the same edit, when it is made in the page and with `edit_item`, then the service receives byte-for-byte the same JSON.
2. `item_form` gives the fields the page shows; `add_item` makes a new item as Add an item does; each answer is the service's answer unchanged.

#### Story 6: no edit where there should be none (priority P1)

Acceptance scenarios:

1. Given the hosted web build or a published view, when any item or class is opened, then no Edit or Add an item is offered, no item path exists, and the content security policy is the one S-03 states.
2. Given a source with a service named in a published or hosted configuration, then the service is ignored and never called.
3. A service's address comes only from the person or host (`--authoring NAME=URL`, `Session(about={NAME: {'authoring': URL}})`), never from a source.

#### Edge cases (items)

- The source changed since the form was read: refused as stale, nothing sent.
- A change that adds and removes nothing: refused, nothing sent.
- A new item whose IRI is already used: refused.
- A service that cannot be reached, redirects, answers something unreadable or answers an outcome it does not name: shown as a refusal by ProntoView, not by the service, and nothing changes.
- A service answer longer than ProntoView shows: cut, and shown as text only.
- A property shape with an inverse path describes other items' statements: shown in the form as read-only, never changed from this item.
- A value that is a thing with no name: shown as a plain statement in an item's form, and changed as a graph is (GF-06).

### Requirements

- I-01: For an item of a source whose items can be edited (I-04, I-05), the detail panel offers Edit, and a class offers Add an item, in its detail panel and in the table of its items. The form has one field for each property shape that applies to the item's classes, found as V-16 finds them: its label (`sh:name`, else the property's label), its datatype or class, required or not (`sh:minCount`), at most one value or not (`sh:maxCount 1`), an allowed list (`sh:in`) shown as a choice, and a reference to another item (`sh:class`) chosen by search among the items of that class. Fields are ordered by `sh:order`, then label. A property shape on an inverse path is shown and not changed. Properties the item uses that no shape describes are listed as plain statements, removed and added as E-05 does. Nothing about a field is held in ProntoView: a change naming a property the shapes do not state as a field is refused.
- I-02: Before a change set leaves ProntoView, the item as it would be after the change is checked against every rule that applies, with the V-16 checker. A violation blocks the change and is said in the rule's words beside its field and in a summary that is announced; a warning is shown and does not block. The page asks the server to check before it sends, and the server checks again when it sends, so neither the page nor MCP can send a change that breaks a violation-level rule.
- I-03: The data authoring interface is ProntoView's own, versioned (`prontoview-data-authoring/1`) and documented in `docs/data-authoring.md` with a JSON Schema, `docs/data-authoring.schema.json`. A request is one JSON object, written with sorted keys and no spaces, naming the interface, the source, the revision, the item, whether the item is new, the person's note and the statements to add and to remove, each statement with its graph where the source has named graphs. The answer is one JSON object whose `outcome` is `applied` (with the new `revision`), `proposed` (with a `reference` and the `approver`) or `refused` (with the `reason`), each with an optional `message` in the service's words.
- I-04: A data source may name a data authoring service: `Session(about={NAME: {'authoring': URL}})` from a host-side session, or `--authoring NAME=URL` on the command line. Its address is an http address on the loopback address or an https one, without credentials, set only by the person or host and never read from a source; redirects are refused, and a bearer token is read from `PRONTOVIEW_DATA_TOKEN` when set. Where a service is named, every change set to that source goes to it and no file is written. An applied change reopens the source and shows the item at the new revision; a proposed change is listed against the item as pending, with its reference, approver and note, and changes nothing shown; a refused change leaves everything as it was. Each answer is shown in the service's own words, as text. A service that cannot be reached, or answers in a way the interface does not allow, is shown as ProntoView's refusal, and nothing changes.
- I-05: Where no service is named and the source is the person's own file opened with `--edit`, the change set is applied to the file as E-02 and E-03 apply a change, with its history and undo (E-04).
- I-06 (changed by change 095): A change set to an N-Quads or TriG source names the graph of each statement: a removal the graph it was read from, an addition the graph of the item's type statement (for a new item, the graph that holds most items of its class), or none for the default graph. The same holds when the change is written to the person's own file, whose graphs are never flattened.
- I-07: Over MCP, `item_form` gives the fields the page shows, and `edit_item` and `add_item` build and check the change set with the same code as the page and send it to the same owner, returning the owner's answer unchanged; `forget_pending` settles a pending change. The same edit made in the page and over MCP reaches the service as the same bytes.
- I-08: Item edits go only through the local server, with its session token and same-origin checks (S-01, S-02). The hosted web build, `ReadOnlyViewer` and a published view (`prontoview publish`) never offer Edit or Add an item, ignore any service they are given, list no item path, and keep the content security policy S-03 states.
- I-10 (added by change 038): A property shape whose values are stated as `sh:or` alternatives, each an item of a class (`sh:class`), a node shape that is itself such an `sh:or` (`sh:node`), or one stated value (`sh:hasValue`), is a reference field: it offers the items of every class named as choices, found by search, and each stated value, such as the word `unknown` kept until a reference is known, as one more choice. A chosen item is sent as its address and a stated value as itself. A shape with any other kind of alternative is read as before.
- I-11 (added by change 038): A source whose files change after it was opened, such as an export rebuilt by its owner a minute after an applied change, is read again at the next request that reads it, looked at no more than once a second, and data mapped onto a changed ontology is read again with it. A file that cannot be read as it now stands, such as one caught half written, leaves the last good reading in place until it can be read.
- I-09: `prontoview bench` measures the 95th percentile of building an item's form and of checking an item, on items with rules from the benchmark source, held to the navigation and search budgets (B-02: 100 ms and 200 ms).

### Key entities (items)

- Field: path, label, description, kind (text, number, whole, decimal, date, date and time, yes or no, web address, link, choice, any), datatype, class, required, single, choices, pattern, read-only, present values.
- Change set: source, revision, item, new or not, note, statements to add and to remove.
- Answer: outcome (applied, proposed, refused), with the new revision, the reference and approver, or the reason; the service's own message.
- Pending change: item, reference, approver, note, when, the change set.

### Success criteria (items)

- SC-I1: For the fixture's two classes, the form's fields equal the shapes' property shapes exactly, for edit and for add.
- SC-I2: Both planted defects are blocked in the page and over MCP, and the stand-in service's log is empty afterwards.
- SC-I3: The page's and MCP's request bodies for the same edit are equal byte for byte.
- SC-I4: In each mode the outcome is as Story 3 says, checked against the data file's bytes and the pending list.
- SC-I5: No Edit or Add an item in the hosted build or a published view; the content security policy string is unchanged.
- SC-I6: The form, its errors and its outcome are reachable and operable by keyboard alone, announced through a live region or an alert, and meet WCAG 2.2 AA in both looks.
- SC-I7: `prontoview bench` reports the 95th percentile time to build a form and to check an item.

### Assumptions

- The pre-send check runs in ProntoView's own checker (V-16, `conform.py`) on the local server, which the page calls before it sends and which the server runs again when it sends; a draft kept in the browser is not edited through an owner, so the browser's copy of the checker (`conform.ts`) is not needed here. The page shows the check's words before anything leaves ProntoView.
- The revision is ProntoView's: the SHA-256 of the export it read. A service may name its own revision in its answer; ProntoView shows it and reopens the source either way.
- A pending change is remembered on the person's machine, in ProntoView's cache, until the person marks it settled (Forget in the page, `forget_pending` over MCP); ProntoView does not ask the service whether it was approved.

## Success criteria

- SC-01: every planted bad change is refused with the file byte for byte unchanged.
- SC-02: no edit reaches a read-only host.

## Acceptance

| Requirement | Evidence |
|---|---|
| S-09 | `tests/test_server.py::test_a_plain_ontology_is_read_only_and_an_unknown_operation_or_field_is_refused` and `::test_an_accepted_edit_is_shown_at_the_new_revision` |
| P-06 | `tests/test_page.py::test_an_implementers_record_is_edited_from_the_inputs_it_gives` (a real browser against the reference implementer) and `tests/test_server.py::test_a_form_is_filled_from_the_implementers_inputs_and_saving_them_changes_nothing`, with an IRI naming no record answered as not found |
| E-01 | `tests/test_editing.py::test_the_server_edits_only_with_edit_and_only_from_its_own_page` and `::test_a_read_only_session_never_opens_a_file_for_editing` |
| E-02 | `tests/test_editing.py::test_a_planted_bad_change_is_refused_and_changes_nothing` and `::test_a_stale_revision_is_refused` |
| E-03 | `tests/test_editing.py::test_a_change_is_written_back_with_the_files_prefixes_and_can_be_undone` and `::test_the_rest_of_the_text_stays_and_saving_twice_gives_the_same_bytes` |
| E-04 | `tests/test_editing.py::test_a_change_is_written_back_with_the_files_prefixes_and_can_be_undone` |
| E-05 | `tests/test_page.py::test_a_file_of_ones_own_is_edited_in_the_page_and_undone` (a real browser; the file is read back) |
| V-05 | `tests/test_sources.py::test_new_files_are_made_only_in_a_workspace_and_never_over_another` (bad names, kinds, titles and namespaces refused, nothing written); `tests/test_mcp.py::test_a_harness_makes_a_vocabulary_adds_a_term_and_reads_it_as_a_table` |
| V-06 | `tests/test_page.py::test_a_vocabulary_is_made_in_the_page_and_filled_from_its_table` |
| V-12 | `tests/test_drafts.py::test_a_visitor_creates_edits_keeps_and_downloads_drafts_and_the_host_receives_no_write` (no request but GETs reaches the host); `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects` |
| V-43 | `tests/test_guide.py::test_a_visitor_finds_the_guide_and_builds_an_ontology_in_words` (a class linked to a class it names, made once and found again by name in another case, and given a date detail, all read back from the downloaded Turtle) |
| V-55 | `tests/test_drafts.py::test_every_edit_is_kept_whatever_the_size_and_a_failure_is_said` (3,000 classes edited twelve times, reloaded, edited in two tabs and undone; 10,000 classes opened; planted: a draft of the store before, a browser with no room, a browser with no store) |
| V-56 | `tests/test_drafts.py::test_owl_and_json_ld_files_open_whole_and_a_file_not_read_is_refused_in_words` (each form opened and its download compared, statement for statement, with the file; 10,000 classes in JSON-LD; planted: files cut short, broken, with nested or outside short names, with a context elsewhere, OWL/XML, a web page, and a reader that cannot be loaded) |
| V-57 | `tests/test_official_site.py::test_a_visitor_creates_opens_copies_and_comes_back` (a real browser: made, opened by choosing and by dropping, copied, left and carried on, deleted; planted: a file that is no ontology; at 360 pixels wide) |
| I-01 | `tests/test_items.py::test_the_form_has_exactly_the_fields_the_shapes_state`, `::test_a_field_the_shapes_do_not_state_is_refused` and `::test_the_page_edits_an_item_through_its_owner` (a real browser, by keyboard alone) |
| I-02 | `tests/test_items.py::test_a_change_that_breaks_a_rule_is_blocked_in_the_page_and_over_mcp_and_never_sent` (four planted breaches, the service receives nothing) and `::test_a_warning_is_shown_and_does_not_block` |
| I-03 | `tests/test_items.py::test_the_page_and_mcp_send_the_same_bytes_and_they_meet_the_schema` (a planted bad request fails the schema) |
| I-04 | `tests/test_items.py::test_apply_reopens_at_the_new_revision`, `::test_propose_lists_the_change_as_pending_and_changes_nothing`, `::test_refuse_leaves_no_trace`, `::test_an_answer_the_interface_does_not_allow_is_prontoviews_refusal`, `::test_a_named_service_means_no_file_is_written_even_with_edit` and `::test_a_service_address_that_is_not_safe_is_refused` |
| I-05 | `tests/test_items.py::test_with_no_service_ones_own_turtle_file_is_changed_and_undone` |
| I-06 | `tests/test_items.py::test_nquads_are_never_flattened_and_a_service_receives_each_statements_graph` |
| I-07 | `tests/test_items.py::test_the_page_and_mcp_send_the_same_bytes_and_they_meet_the_schema` and `::test_a_change_that_breaks_a_rule_is_blocked_in_the_page_and_over_mcp_and_never_sent`; `tests/test_mcp.py::test_the_tools_are_exactly_those_the_spec_names_with_honest_hints` |
| I-08 | `tests/test_items.py::test_hosted_and_published_views_offer_no_edit_and_never_call_a_service` (the security policy string unchanged) and `::test_a_service_address_that_is_not_safe_is_refused` |
| I-10 | `tests/test_references.py::test_a_reference_that_allows_a_placeholder_is_a_reference`, `::test_an_item_of_either_class_or_the_placeholder_is_accepted_and_anything_else_is_blocked` (an item of a third class and a stray word refused) and `::test_a_field_whose_choices_are_not_all_references_is_read_as_before` |
| I-11 | `tests/test_references.py::test_a_source_whose_files_changed_is_read_again_at_the_next_request`, `::test_a_file_caught_half_written_keeps_the_last_good_reading`, `::test_an_unchanged_source_is_not_read_again` and `::test_the_revision_follows_the_file` |
| I-09 | `tests/test_bench.py::test_the_example_is_within_every_budget` and `::test_a_form_or_check_budget_that_cannot_be_met_is_reported` (a planted budget) |
