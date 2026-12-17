# Feature specification: views, layout and the look

**Folder**: `specs/005-views-and-layout/` | **Status**: Active | **Changes**: 003, 004, 011, 012, 014, 016, 023, 025, 049, 051, 052

The **page** is ProntoView's browser client. It never draws the whole graph: every view starts from one term, the
**focus**, or one level of the hierarchy, and opens outward on request. It offers four views of every source: the
**picture** (the focus with its relations drawn round it), the **table** (every term with its definition and synonyms),
the **map** (one level of the hierarchy as tiles sized by what lies under them) and the **text twin** (the picture as an
accessible list). This area holds how those views look and behave.

## User scenarios and testing

### User story 1: find a term and read what is around it (priority P1)

A person types into search, opens a term, and reads its parents, children and relations in the picture or, with a
screen reader, in the text twin.

**Independent test**: in a real browser, search with the keyboard, open a term, compare the picture with the twin,
open the tree with the arrow keys.

**Acceptance scenarios**:

1. **Given** the page, **when** a person types and presses the arrow keys and Enter, **then** the combobox moves through
   matches and opens one, and its state is exposed to assistive technology.
2. **Given** a focused term, **when** the twin is shown, **then** it lists exactly the picture's nodes by side.
3. **Given** ten parents and eleven children with long labels, **when** they are drawn, **then** no two labels overlap.

### User story 2: arrange the picture by hand (priority P2)

**Acceptance scenarios**:

1. **Given** the picture, **when** a term is dragged or moved with Alt and an arrow, **then** it stays where it is put,
   nothing overlaps, a drag does not open it, and Reset layout puts it back.

### User story 3: see a whole source at a glance (priority P2)

**Acceptance scenarios**:

1. **Given** a source, **when** the map is opened, **then** each tile is sized by the terms under it, terms outside
   every hierarchy are counted by namespace, a tile opens into its level with a trail back, and every tile is in the
   map's twin.
2. **Given** 50,000 tiles, **when** the map is panned, **then** the frame rate is measured and reported.

### User story 4: read a vocabulary as a table (priority P2)

**Acceptance scenarios**:

1. **Given** a vocabulary, **when** it is opened, **then** it opens as a table of terms, definitions and synonyms in label
   order, filterable, and a name opens the term in the picture.
2. **Given** a vocabulary whose broader and narrower links cover half its concepts, **then** it is a taxonomy and opens as
   the picture of its tree.

### User story 5: a page anyone can read (priority P1)

**Acceptance scenarios**:

1. **Given** any text and ground pair, normal or high contrast, **when** its ratio is computed, **then** it meets WCAG
   2.2 AA; a planted failing pair is caught.

### User story 6: see the taxonomy of any source (priority P1)

Every source is shown as a taxonomy of its terms, its concepts and its classes (change 049).

**Acceptance scenarios**:

1. **Given** a source with SKOS concepts and classes placed in them, **when** the Taxonomy view is opened, **then** it lists
   each concept with its broader concepts, its schemes and the classes in it, directly or through a superclass, and the
   classes in no concept; the tree reads scheme, concept and class as one hierarchy, saying which each is.
2. **Given** a class, **when** it is opened, **then** its panel says which concepts it falls into, and through which
   superclass.
3. **Given** a source with no concepts, **when** the Taxonomy view is opened, **then** it lists the source's distinct
   terms, each under its broader term, and in a file of one's own each can be described and given synonyms.

### Edge cases

- No WebGL: the picture and the map fall back to a 2D canvas.
- A window too small for every label: crowded labels are cut, with the full text in the title and the twin.
- A document or other item whose `dcterms:subject` names a concept: it is not placed in the taxonomy, since only a class is.
- Labels that read the same once split into words and case folded (`BookingLine`, `booking_line`): one inferred term. A
  plural is not folded: `Booking` and `Bookings` are two terms.

## Requirements

- P-01: Search is a combobox: typing lists matches, the arrow keys move through them and Enter opens one, and the list's state is exposed to assistive technology.
- P-02: The hierarchy is a tree that loads a page of children at a time and is navigated with the arrow keys, Enter and Space.
- P-03: The focus view is drawn with WebGL, or a 2D canvas where WebGL is unavailable. Every node is a button laid over the drawing. The layout is radial: the focus at the centre and every other term evenly round it, parents from the top, outgoing relations to the right, children below and incoming relations to the left, in one ring or two. No two labels overlap: labels that would touch push each other apart, and where the picture is too small a crowded label is cut shorter, with its full text in its title and in the twin (changed by changes 011 and 012).
- P-04: The text twin lists exactly the nodes of the picture, by side, and either can be shown; the two are built from one list.
- P-05: The detail panel shows the term's statements, shapes and provenance, and every named value opens that term.
- P-07: A high-contrast setting is offered.
- P-08 (added by change 012): A person can move any term in the picture by dragging it, or by pressing Alt with an arrow key; the moved term stays where it is put, the others make room so nothing overlaps, a drag never opens the term, and Reset layout puts every term back.
- P-09 (added by change 012, changed by changes 014 and 023): The page wears the Dromopronto site's look: a white workspace with thin warm-grey lines, the site's burnt orange (#c2410c) for the masthead, the one action and what is selected, plum (#4a2660) for labels and rules, IBM Plex Sans for headings, reading text and controls, and IBM Plex Mono for identifiers. Every text and ground pair, and every pair in high contrast, meets WCAG 2.2 AA. The three typefaces ship with ProntoView under the SIL Open Font Licence, so the page looks the same on every machine and loads nothing from elsewhere. A host that serves the web build must allow `font-src 'self'` and serve `.woff2` files.
- V-02: The page shows the source's kind, title and description above everything else, and the source picker groups ontologies and vocabularies apart.
- V-03: Four views are offered for every source: the picture, a table, the map and the picture as text. A vocabulary opens as the table, an ontology as the picture.
- V-04: The table lists every named term in label order, a page at a time, with its definition and its synonyms, and can be filtered; a name opens the term in the picture. Hosts answer it through the read-only `api/search` path with `table=1`, so a host needs no new path.
- V-13 (added by change 016): A vocabulary with at least two broader or narrower links covering at least half its concepts is a taxonomy, shown first as the picture of its tree; `create_file`, `prontoview new` and the page make a taxonomy as a concept scheme. The detail panel of an editable term offers Add a narrower term (a vocabulary or taxonomy) or Add a subclass (a class), prefilled with the term.
- V-18 (added by change 039): Every view has an address. The source, the layer, the view, the focus, the class and the words of the table, the question and the source compared with are written after `#` in the page's address, so a person can bookmark it, reload it or send it, and it opens that view. A source is named by its name alone, on a published site as on a laptop. With no address the first view is the source's first start point (spec 013 Q-08), or its usual starting term, unless the person has opened a term while the source was opening (changed by change 046). An answer for a focus asked earlier never replaces one asked later, and the detail panel says it is busy (`aria-busy`) from the moment a focus is asked until the last one asked is shown (changed by change 048).
- V-19 (added by change 039): Back and forward move through what a person looked at: a new focus, view, layer, class table or question adds a step, and refining the same view, such as typing in the table's filter, replaces the step.
- V-20 (added by change 039): The page writes only the part of its address after `#`, which a browser never sends to a server, and never writes the session token into it.
- V-21 (added by change 042): A crowded relation (more than ten members) whose members belong to two or more classes opens by class first, largest first, with one group for the members of no class; a class of more than ten members opens into ranges of labels as before. A crowded relation of one class is split by ranges of labels only. Hosts answer it through `api/groups` with `class=`.
- V-22 (added by change 043): A term's pictures (`foaf:depiction`, `foaf:img`, `schema:image`) and documents (`foaf:page`, `schema:subjectOf`, `dcat:downloadURL`) are listed in its detail panel. A picture beside the source is shown with its name as its text alternative; a document beside it is offered to open; an address on the web is only a link, opened by the person and never fetched by ProntoView; one that is missing, outside the source's folders or of a kind ProntoView does not show is named and not shown.
- V-23 (added by change 043): ProntoView reads a linked file only when a term of the source names it, it lies in a folder the source or its ontology is read from, it is a picture or document of a kind listed in `readings.py`, and it is no larger than 8 MB. Anything else is refused: a file no term names is not found, and one on the web or outside those folders is refused.
- V-24 (added by change 043): Publishing copies each picture and document beside a source into the site, up to 64 MB in all, and names it by its place in the site, so no folder of the publisher's computer reaches the site.
- M-01: The map shows one level of the hierarchy as tiles, each sized by the number of terms under it (a term with several parents counted under each; a cycle cut where it closes), and counts by namespace the terms outside every hierarchy.
- M-02: Opening a tile shows the level inside it, with a trail back to the whole source and a way to focus on the opened term.
- M-03: Tiles are drawn with WebGL; panning and zooming change only the view transform. A label is drawn only where it fits; every tile is listed in the map's text twin.
- M-04: The map draws up to 50,000 tiles at one level.
- B-03: The map's frame rate with 50,000 tiles is measured in a browser on every run of the page tests.

- V-28 (added by change 049): The hierarchy follows, beside the broader, narrower, subclass and sub-property links, `skos:topConceptOf` and `skos:hasTopConcept` (scheme over concept), `skos:member` (collection over member), `arc:inGroup` (concept over class) and `dcterms:subject` where its subject is a class (concept over class). The tree says in words whether each entry is a scheme, a concept, a collection or a class.
- V-29 (added by change 049): The Taxonomy view, answered at `api/taxonomy` by the local server, the read-only web build and the page for drafts and published sites alike, lists a source's concepts, a page of 200 at a time, each with its broader concepts, its schemes and the classes that fall into it directly or through a superclass; and the topmost classes that fall into no concept, with counts of schemes, concepts, classes and placed classes.
- V-30 (added by change 049): The detail panel of a class lists the concepts it falls into, naming the superclass through which it falls into each it inherits; that of a concept lists the classes in it.
- V-31 (added by change 049, changed by change 051): A source that declares no concept is given a taxonomy inferred from the named terms of its ontology layer: one term for each set of labels that read the same once split into words and case folded, named by its first use (a class, then a concept) and placed under the broader term of that use. In a file of one's own or a draft, each term can be described and given synonyms, written as its `skos:definition` and `skos:altLabel` in one checked, undoable change that touches nothing else.
- V-32 (added by change 051): A link (an `owl:ObjectProperty`, `owl:DatatypeProperty` or `rdf:Property`) is never a term of the taxonomy and is never merged with a class or concept whose label reads the same. It is shown with the classes it connects: out of the class its `rdfs:domain` names, to the class its `rdfs:range` names, and into that class from the first; in the inferred terms, the classes of each concept and the classes in no concept. A link that names neither a domain nor a range is listed apart as connecting no class.
- V-33 (added by change 052): A large taxonomy is browsed by letter and by words. The taxonomy counts its concepts, or its inferred terms, under the initial each is filed by (the first letter without accents, in capitals, else #); a chosen letter, or words, keep only the concepts, terms and lone classes that match. A taxonomy larger than one page opens at its first letter, and without a chosen letter its rows are filed under a heading for each letter.
- V-34 (added by change 052): The list of sources names, under each ontology, taxonomy and vocabulary, its taxonomy, its concepts and its classes, each opening the view that shows it: the Taxonomy view, or the table of only its concepts or only its classes (`owl:Class` and `rdfs:Class` alike). The list says which part is shown.
- V-35 (added by change 052): In a file of one's own or a draft, a link is named where it is shown, in the taxonomy beside its classes and in its own detail panel: its `rdfs:label` is replaced in one checked, undoable change that touches nothing else of it.

### Key entities

- **View**: one of picture, table, taxonomy, map, text twin, rules (spec 007), each built from one list the server gives.
- **Layout**: the positions of the picture's nodes, with any a person has moved.

## Success criteria

- SC-01: no two labels overlap on any tested view, at two window sizes, before and after a drag.
- SC-02: every colour pair meets WCAG 2.2 AA, checked on every push.
- SC-03: the map's frame rate with 50,000 tiles is measured on every run of the page tests.

## Acceptance

| Requirement | Evidence |
|---|---|
| P-01, P-02, P-04, P-05 | `tests/test_page.py::test_search_picture_twin_and_tree_work_in_a_browser` (a real browser, keyboard only) |
| P-03 | `tests/test_page.py::test_labels_never_overlap_around_a_crowded_focus`, which fails on the build before change 011, and `::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`, on which the build before change 012 shows three overlaps |
| P-07 | `tests/test_look.py::test_high_contrast_stays_dark_on_light` |
| P-08 | `tests/test_page.py::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`: a drag lands where it is dropped and does not open the term, Alt and an arrow move it 16 pixels, Reset puts it back |
| P-09 | `tests/test_look.py::test_the_look_is_plum_led_on_white_with_the_sites_orange`, `::test_every_text_and_ground_pair_meets_aa` and `::test_the_check_catches_a_failing_pair` (a planted failing pair) |
| V-02, V-03 | `tests/test_page.py::test_a_vocabulary_is_made_in_the_page_and_filled_from_its_table`; `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects` for a host's vocabulary |
| V-04 | `tests/test_sources.py::test_the_table_lists_terms_in_order_with_definitions_and_synonyms` and `::test_a_host_is_answered_with_the_table_and_its_own_words_and_a_link_home` |
| V-13 | `tests/test_sources.py::test_a_vocabulary_arranged_from_broad_to_narrow_is_a_taxonomy` (one broader link stays a vocabulary); `tests/test_drafts.py::test_a_visitor_creates_edits_keeps_and_downloads_drafts_and_the_host_receives_no_write` |
| V-18, V-19, V-20 | `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the first view's address names its source and first start point and no token; a question's address opens it; going back returns to the last question) and `::test_a_term_opened_while_a_source_opens_keeps_the_focus` (a planted slow opening) and `::test_a_focus_answered_late_does_not_draw_over_a_later_one` (a planted slow answer) |
| V-21 | `tests/test_readings.py::test_a_crowded_relation_of_several_classes_is_grouped_by_class_first` (a relation of one class is still split by label); `tests/test_extensions.py::test_the_page_offers_every_new_reading` |
| V-22 | `tests/test_readings.py::test_a_term_lists_its_pictures_and_documents_and_where_each_can_be_read` (a missing picture and one outside the folder are not shown); `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the picture shown, the document opened, the web address only a link) |
| V-23 | `tests/test_readings.py::test_a_file_beside_the_source_is_read_and_nothing_else_is` (a file no term names, one outside the folder, one on the web and one missing, each refused) and `::test_a_file_too_large_to_show_is_refused` |
| V-24 | `tests/test_publish.py::test_a_published_site_carries_its_readings_and_no_local_path`; `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the published site's picture) |
| M-01, M-04 | `tests/test_views.py::test_the_map_sizes_each_cluster_by_what_lies_under_it_and_counts_what_lies_outside` |
| M-02, M-03, B-03 | `tests/test_page.py::test_the_map_opens_clusters_and_reports_its_frame_rate` |
| V-28 | `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them` (a document's `dcterms:subject` is not placed); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the tree says "scheme") |
| V-29 | `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them`; `::test_without_its_grouping_links_the_classes_fall_into_no_concept` (the planted defect); `::test_a_host_answers_the_taxonomy_read_only`; `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (a draft read alike in the browser) |
| V-30 | `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them` (through a superclass; an unplaced class and a document have none); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` |
| V-31 | `tests/test_taxonomy.py::test_a_source_without_concepts_is_given_a_taxonomy_of_its_distinct_terms` (labels that differ stay two terms); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (described and given synonyms, written to the file) |
| V-32 | `tests/test_taxonomy.py::test_links_are_shown_with_the_classes_they_connect` (the planted link without domain and range belongs to no class); `::test_a_source_without_concepts_is_given_a_taxonomy_of_its_distinct_terms` (a link that reads like a class is not merged into it); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the same in a draft) |
| V-33 | `tests/test_taxonomy.py::test_a_large_taxonomy_is_browsed_by_letter_and_by_words` (a letter that files nothing shows nothing); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the letters in the page) |
| V-34 | `tests/test_taxonomy.py::test_the_concepts_and_the_classes_of_an_ontology_are_listed_on_their_own` (an unknown class still refused); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (each part opens its view) |
| V-35 | `tests/test_taxonomy.py::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the link's label replaced, its domain kept) |
