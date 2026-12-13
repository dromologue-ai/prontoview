# Feature specification: the local server, sources and the index

**Folder**: `specs/004-server-and-index/` | **Status**: Active | **Changes**: 002, 004, 012, 018, 033

A **source** is what ProntoView opens: RDF files, a folder of them or a Pronto framework folder. The **index** is what
ProntoView builds from a source once, on disk, so that very large sources open fast: an Oxigraph store of the statements,
a SQLite full-text index of labels, synonyms, local names and definitions, the hierarchy, each term's degree and layer,
keyed by the source's content digest. The **local server** answers the page's questions a window at a time from the index,
on the loopback address only.

## User scenarios and testing

### User story 1: open any ontology, safely, on my own machine (priority P1)

A person runs `prontoview serve FILE` and opens the address it prints. Nothing on the network can read or change their
files.

**Independent test**: call the API without the token, from a foreign host and from a foreign origin, and see each refused.

**Acceptance scenarios**:

1. **Given** a running server, **when** a request comes without the session token, **then** it is refused.
2. **Given** a request whose `Host` or, for a change, `Origin` is not the server's own, **when** it arrives, **then** it
   is refused.
3. **Given** any answer, **when** it is read, **then** it carries a content security policy allowing scripts only from
   the server, and a path outside the static folder is not served.
4. **Given** an authoring service off this machine, **when** it is configured over plain HTTP, **then** it is refused.

### User story 2: find any term in a very large source (priority P1)

**Independent test**: search a fixture by label prefix, synonym and definition; open the tree and a crowded focus.

**Acceptance scenarios**:

1. **Given** an indexed source, **when** a person types part of a label, synonym or definition, **then** matches come back
   ranked by match and then by centrality, the exact label first.
2. **Given** a term with more than ten related terms, **when** it is focused, **then** each relation is one group, opened
   into at most ten ranges at most three levels deep, then a page of members in natural order.

### User story 3: reopen in seconds (priority P1)

**Acceptance scenarios**:

1. **Given** an unchanged source, **when** it is reopened, **then** its index is reused; **given** a changed one, **then**
   it is rebuilt.
2. **Given** a source that does not parse, **when** it is opened, **then** no index is left behind.
3. **Given** a hierarchy with a cycle, **when** it is indexed, **then** indexing ends.

### Edge cases

- Many requests at once are all answered.
- A source with no header takes its title from the host or command line, or none.

## Requirements

- S-01: The server listens on the loopback address only. Every API request needs the session token, given once in the address the command prints and then held in an HttpOnly, same-site cookie.
- S-02: A request whose `Host` is not the server's own address is refused. A change must also carry the server's own `Origin` and the token in a header.
- S-03: Every answer carries a content security policy that allows scripts only from the server itself, with no inline script. Source text is sent as JSON data and the client puts it on the page only as text.
- S-04: A source is RDF files in Turtle, N-Triples, N-Quads, TriG, RDF/XML, JSON-LD or N3 (optionally gzip-compressed), a folder of them, or a Pronto framework folder. Its index is built once per content digest and reused while the content is unchanged; a source that does not parse leaves no index.
- S-05: Search is type-ahead over labels, synonyms, local names and definitions, ranked by match and then by how central the term is.
- S-06: The tree starts at the terms with children and no parent and opens a page at a time, with each child's own count.
- S-07: The focus view shows the term with its parents, children, outgoing and incoming relations, one group per relation. A group of more than ten opens into at most ten ranges named by their first and last labels, at most three levels deep, and then lists its members a page at a time.
- S-08: The detail panel shows every statement about the term, the shapes that target its types (the contract's and the source's own) and its provenance.
- S-10 (added by change 033): A gzip-compressed source may unpack to at most 4 GiB, or the number of bytes in `PRONTOVIEW_MAX_UNPACKED`. A source past the limit is refused with the setting named, and leaves no index behind.
- S-11 (added by change 033): No file makes ProntoView reach another machine. A JSON-LD file that names a context or an import by address is refused by `validate` before the file is read, because the validator's reader would fetch it; the index's own reader fetches nothing.
- V-01: Each source says what it is: its title and description, from the header it declares (an `owl:Ontology` or `skos:ConceptScheme`) or from the host or command line, which win; and its kind. A source that declares SKOS concepts or a concept scheme and no class is a vocabulary; anything else is an ontology. A host or `--about NAME=KIND` may say otherwise.
- V-08: Search finds terms by their synonyms and definitions as well as their labels (corrected by change 012: before it, each term's definition was indexed where its synonyms belonged).
- B-01: `prontoview bench SOURCE` measures the first index build, opening an indexed source, the 95th percentile of navigation steps and of searches, and serving memory, and exits non-zero when any exceeds the design's budget.
- B-02: The budgets are those of the design: open within 2 seconds, navigation within 100 ms and search within 200 ms at the 95th percentile, a first index within 10 minutes, and serving memory within 2 GB, at 10 million statements.

### Key entities

- **Source**: a name, its files, its kind (ontology, taxonomy, vocabulary or data), title and description.
- **Index** (version 5): statements, full-text rows, hierarchy, degrees and each term's layer, under the content digest.
- **Session**: the open sources, the token, and for editing, the writers (spec 008).

## Success criteria

- SC-01: the large fixture opens within 2 seconds and navigates within 100 ms and searches within 200 ms at the 95th
  percentile, measured in CI on every push.
- SC-02: every refusal of user story 1 is shown by a test.

## Acceptance

| Requirement | Evidence |
|---|---|
| S-01 | `tests/test_server.py::test_the_api_needs_the_session_token` and `::test_many_requests_at_once_are_answered` |
| S-02 | `tests/test_server.py::test_a_foreign_host_or_origin_is_refused` and `::test_an_authoring_service_off_this_machine_must_use_https` |
| S-03 | `tests/test_server.py::test_every_answer_carries_a_strict_content_security_policy` and `::test_static_files_stay_inside_the_static_folder` |
| S-04 | `tests/test_views.py::test_an_unchanged_source_reuses_its_index_and_a_changed_one_is_rebuilt`, `::test_a_source_that_does_not_parse_leaves_no_index` and `::test_a_hierarchy_cycle_does_not_hang_the_index` |
| S-05 | `tests/test_views.py::test_search_finds_by_label_prefix_and_ranks_the_exact_label_first` |
| S-06 | `tests/test_views.py::test_the_tree_starts_at_the_disciplines_and_opens_a_page_at_a_time` |
| S-07 | `tests/test_views.py::test_the_focus_view_groups_relations_and_reads_literals_as_text`, `::test_a_group_larger_than_ten_opens_into_at_most_ten_ranges_and_never_more_than_three_levels` and `::test_members_are_in_natural_order` |
| S-08 | `tests/test_views.py::test_the_detail_panel_shows_shapes_and_provenance` |
| S-10 | `tests/test_input_limits.py::test_a_compressed_source_that_unpacks_past_the_limit_is_refused_and_leaves_nothing` and `::test_the_default_limit_leaves_room_for_the_benchmark` |
| S-11 | `tests/test_input_limits.py::test_a_json_ld_file_with_a_remote_context_is_refused_before_anything_is_fetched` (rdflib shown to fetch from a local listener, then nothing fetched) and `::test_every_place_a_context_can_be_fetched_from_is_found` |
| V-01 | `tests/test_sources.py::test_a_source_says_whether_it_is_an_ontology_or_a_vocabulary`, with bad kinds refused |
| V-08 | `tests/test_sources.py::test_the_table_lists_terms_in_order_with_definitions_and_synonyms` |
| B-01, B-02 | `tests/test_bench.py::test_the_example_is_within_every_budget`, `::test_a_budget_that_cannot_be_met_is_reported` (a planted budget caught) and `::test_the_large_fixture_is_within_every_budget`; `.github/workflows/ci.yml` runs `prontoview bench` on the large fixture |
