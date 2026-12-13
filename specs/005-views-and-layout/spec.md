# Feature specification: views, layout and the look

**Folder**: `specs/005-views-and-layout/` | **Status**: Active | **Changes**: 003, 004, 011, 012, 014, 016, 023, 025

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

### Edge cases

- No WebGL: the picture and the map fall back to a 2D canvas.
- A window too small for every label: crowded labels are cut, with the full text in the title and the twin.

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
- M-01: The map shows one level of the hierarchy as tiles, each sized by the number of terms under it (a term with several parents counted under each; a cycle cut where it closes), and counts by namespace the terms outside every hierarchy.
- M-02: Opening a tile shows the level inside it, with a trail back to the whole source and a way to focus on the opened term.
- M-03: Tiles are drawn with WebGL; panning and zooming change only the view transform. A label is drawn only where it fits; every tile is listed in the map's text twin.
- M-04: The map draws up to 50,000 tiles at one level.
- B-03: The map's frame rate with 50,000 tiles is measured in a browser on every run of the page tests.

### Key entities

- **View**: one of picture, table, map, text twin, rules (spec 007), each built from one list the server gives.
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
| M-01, M-04 | `tests/test_views.py::test_the_map_sizes_each_cluster_by_what_lies_under_it_and_counts_what_lies_outside` |
| M-02, M-03, B-03 | `tests/test_page.py::test_the_map_opens_clusters_and_reports_its_frame_rate` |
