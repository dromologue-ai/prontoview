# Feature specification: graph files

**Folder**: `specs/017-graph-files/` | **Status**: Active | **Changes**: 095

A **graph file** holds things and what is said of them: each **thing** (a node) has classes, **properties**, whose values
are text, numbers or dates, and **relationships**, which lead to other things. ProntoView opens one, draws it, lets a
person find and follow its things, change them, and save the file with everything they did not change still there. A
**named graph** is a set of statements in a file that has an address of its own. A thing **with no name** is one the file
gives no address (RDF calls it a blank node), such as an address inside a person.

Only open standards are read and written. No graph database is needed or named.

## User scenarios and testing

### User story 1: see a graph and find a way through it (priority P1)

A person opens a file of data. They see its things and the relationships between them, find one by its name, and follow
a relationship to the next.

**Independent test**: the same small graph, laid out by hand in five formats, opened in a real browser.

**Acceptance scenarios**:

1. **Given** a graph file, **when** it opens, **then** the page shows its graph, with the words beside it saying
   everything that is drawn.
2. **Given** a thing in the graph, **when** the person presses Enter on it or on a relationship in its details, **then**
   the page moves to the thing at the other end.
3. **Given** a thing with no name, **then** it can be opened and followed as any other.

### User story 2: change a graph and keep the rest (priority P1)

**Independent test**: the file is read back statement by statement, and line by line, after the browser has worked it.

**Acceptance scenarios**:

1. **Given** a file opened with `--edit`, **when** a person changes a property, adds one, adds a thing, relates two things
   and removes a thing, **then** the file opened again says all of that, and each remark, space and short name that the
   changes do not concern is where it was.
2. **Given** a file opened in the browser alone, **when** it is changed the same way, **then** it can be downloaded in any
   of the five formats that can hold it, and each says the same.
3. **Given** a thing other things lead to, **when** the person asks to remove it, **then** the page says what goes with it
   before it does so.

### User story 3: hold a graph to its ontology (priority P2)

**Acceptance scenarios**:

1. **Given** a graph that names an ontology that is also open, **then** it is read against that ontology without being
   told to.
2. **Given** such a graph, **when** a change leaves a thing without something its rules require, or uses a property the
   ontology does not define, **then** the change is saved and the page says which thing does not comply and why.

### Edge cases

- A statement in two named graphs is drawn once and removed from the one it was removed in.
- A list keeps its order. A thing that a list names cannot be removed until the list is changed.
- A change to a format that holds no named graphs, naming one, is refused.
- A JSON-LD file whose `@context` is elsewhere is refused, because nothing a file names is fetched.

## Requirements

- GF-01: A graph file may be Turtle, TriG, N-Triples, N-Quads or JSON-LD, each a recommendation of the W3C, for reading,
  changing and saving. The same graph opens as the same things, classes, properties and relationships whichever it is in.
- GF-02: RDF/XML and N3 are read and not written. No format of one product is read or written, and nothing here needs a
  graph database.
- GF-03: A thing with no name is a thing: it can be found, opened, drawn, followed and changed. ProntoView calls it by
  its place in the file (`b1`, `b2`), and says so where a change moves that place.
- GF-04: A file's named graphs are kept apart. A statement in one says which, a thing's details name it, and a new
  statement goes into the graph of the thing it is about unless the person chooses another.
- GF-05: The Graph view draws the data: a box for each thing with its name and its class, an arrow for each relationship
  with its name, and nothing twice. It starts from the thing in focus and draws no more than can be read, folding the rest
  away. It has the words beside it, the keyboard use and the zoom that the ontology's drawings have (V-49 to V-51, V-59).
  A source that is data opens on it.
- GF-06: In a file that can be changed, a thing's details offer Change and Remove beside each statement, and forms to add
  a property, to relate it to another thing and to add another thing, all in words. They offer the properties and classes
  that the data uses or the ontology defines, and accept a new one. A value that is not of its kind, such as a date that
  is no date, is refused in the form.
- GF-07: Removing a thing removes what is said of it, what leads to it, and the things with no name that nothing else leads
  to. The page counts these first and asks for a second press. Every change can be undone.
- GF-08: A change is written into the file's own text. Every byte it does not concern stays: remarks, spacing, order and
  short names. The result is read back and compared with what was asked before it replaces the file. Where the text of a
  Turtle, TriG or N-Quads file cannot be followed, the whole file is written again in a plain layout with every statement
  kept, and the page says so. A JSON-LD file is never written again whole: such a change is refused.
- GF-09: A file names its ontology with `owl:imports`, `dcterms:conformsTo` or `sh:shapesGraph`. When an open source is that
  ontology, by its address or its version's, the graph is mapped onto it (V-15), unless the person or the host has said
  otherwise. When none is, the page names the ontology and says that nothing is checked. Nothing is fetched.
- GF-10: After a change to a graph with an ontology, the answer names each thing the change touched that does not comply:
  each rule it does not meet, and each class and property the ontology does not define. The change is kept, since a graph
  is often put right one step at a time.
- GF-11: A graph file opened in the browser alone has the same view, forms, checks and undo, and nothing of it is sent to
  the host. It is downloaded in the form it came in or in another of the five that can hold it. A download is the graph
  whole in a plain layout: it keeps every statement, and not the remarks or spacing of the file it came from. A graph saved
  in an account (spec 016) is Turtle, or TriG where it has named graphs.
- GF-12: A model harness changes a graph file through `change_file`, with the same checks, naming a statement's graph and a
  thing with no name as the page does.

## Success criteria

- SC-01: For each of the five formats, a file opened, changed, saved and opened again holds the change and every other
  statement, and every line the change does not concern is as it was.
- SC-02: No sequence of random changes to random files saves a file that says something other than what was asked.

## Acceptance

| Requirement | Evidence |
|---|---|
| GF-01 | `tests/test_graph_files.py::test_every_format_opens_as_the_same_graph`, `::test_every_format_of_the_specification_is_covered` |
| GF-02 | `tests/test_graph_files.py::test_a_form_that_is_only_read_is_never_written`, `::test_a_remote_context_is_not_fetched` (planted: a context elsewhere) |
| GF-03 | `tests/test_graph_files.py::test_a_thing_with_no_name_is_a_node_that_can_be_opened_and_followed`, `::test_a_thing_with_no_name_is_edited_where_it_stands_and_followed_when_its_place_changes`, `::test_a_things_new_place_is_told_when_an_edit_renames_it` |
| GF-04 | `tests/test_graph_files.py::test_a_file_that_cannot_hold_graphs_refuses_one_and_a_wrong_graph_removes_nothing` (planted: both), `::test_an_item_form_changes_a_graph_file_in_the_items_own_graph` |
| GF-05 | `tests/test_graph_files.py::test_the_graph_has_each_item_its_classes_and_each_relationship_once`, `tests/test_graph_page.py::test_a_graph_file_is_worked_on_the_page_and_saved_with_the_rest_as_it_was` (followed by keyboard; the words compared with the drawing) |
| GF-06 | `tests/test_graph_page.py::test_a_graph_file_is_worked_on_the_page_and_saved_with_the_rest_as_it_was` (planted: a date that is no date), `::test_a_hosted_graph_is_only_read_and_a_draft_is_checked_against_the_ontology_it_names` (no form on a host), `tests/test_graph_files.py::test_the_forms_offer_what_the_data_uses_and_the_ontology_defines` |
| GF-07 | `tests/test_graph_files.py::test_a_node_is_added_and_removed_with_what_leads_to_it`, `tests/test_graph_page.py::test_a_graph_file_is_worked_on_the_page_and_saved_with_the_rest_as_it_was` (counted, removed, undone) |
| GF-08 | `tests/test_graph_files.py::test_an_edit_is_there_when_the_file_is_opened_again_and_every_other_byte_is_as_it_was`, `::test_random_changes_to_random_files_say_what_was_asked`, `::test_the_walk_of_the_text_gives_the_statements_in_the_parsers_own_order`, `::test_a_change_that_the_text_does_not_say_is_never_saved` (planted: a writer that says something else), `::test_a_remark_before_what_is_removed_stays`, `tests/test_graph_page.py::test_a_graph_file_is_worked_on_the_page_and_saved_with_the_rest_as_it_was` (planted: one statement more, one fewer) |
| GF-09 | `tests/test_graph_files.py::test_a_graph_is_mapped_onto_the_ontology_it_names_and_an_edit_that_breaks_it_is_told`, `tests/test_graph_page.py::test_a_hosted_graph_is_only_read_and_a_draft_is_checked_against_the_ontology_it_names` |
| GF-10 | `tests/test_graph_files.py::test_a_graph_is_mapped_onto_the_ontology_it_names_and_an_edit_that_breaks_it_is_told` (planted: a name taken away, a property not defined) |
| GF-11 | `tests/test_graph_page.py::test_a_draft_is_worked_in_the_browser_and_downloaded_in_each_format`, `::test_the_page_answers_for_a_draft_as_the_server_answers_for_the_file` |
| GF-12 | `tests/test_graph_files.py::test_a_harness_changes_a_graph_as_the_page_does` (planted: a statement with a part that is not known) |
