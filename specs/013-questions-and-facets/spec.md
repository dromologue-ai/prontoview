# Feature specification: questions, how their answers are drawn, and facets

**Folder**: `specs/013-questions-and-facets/` | **Status**: Active | **Changes**: 040, 041, 082

A source can say what it is for. A **question** is a SPARQL query the source carries, with words a person reads: a
SHACL Advanced Features SPARQL executable, which is any node with `sh:select`. ProntoView lists a source's questions,
answers each over the source and shows the answer as a table. A question may say how its answer is **drawn**, as a heat
map or a diagram, and every drawing keeps its table and a text form. A **facet** is a concept that classes are placed
under, so a large ontology can be read a part at a time, and a **start point** is a term the source names as the place to
begin. Every one of these is stated in an open vocabulary (SHACL, Dublin Core terms, SKOS and VoID), so any source can use
them and none is tied to one publisher.

## User scenarios and testing

### User story 1: ask the questions a source was made to answer (priority P1)

A person opens a source and sees the questions it declares, each with its words and what it is about. Choosing one
answers it over the source's data and shows a table whose cells name terms by label and open them.

**Why this priority**: an ontology states what can be said; its questions say what it is for. Without them a person has
to write SPARQL to learn anything the picture does not show.

**Independent test**: a source with questions lists them; choosing one shows its table; a question that reaches another
service, changes data or is not a select is refused and says why.

**Acceptance scenarios**:

1. **Given** a source with questions, **when** the person opens Questions, **then** each is listed with its words and
   what it is about, and choosing one shows its answer with labels.
2. **Given** a question that asks another service or deletes statements, **when** it is chosen, **then** it is not run
   and the page says why.

### User story 2: see an answer drawn (priority P2)

A question whose answer is a grid of numbers is drawn as a heat map, and one whose answer is a set of arrows is drawn as
a diagram. A person who cannot see the drawing reads the same answer as a table and, for a diagram, as a list of arrows.

**Independent test**: the heat map's numbers are text in the drawing and the table; the diagram lists every arrow.

### User story 3: start in the right place (priority P2)

A large ontology names its facets and where to start. The page lists the facets with their classes and opens the first
start point as the first focus.

### Edge cases

- A question with no words is listed by the last part of its address; one whose query is not valid SPARQL is listed, and its answer says so.
- An answer longer than 1,000 rows is cut and says so.
- A concept no class is placed under is not a facet; a start point the source says nothing about is dropped.
- A keyword inside a string, an address or a variable name is not mistaken for one.

## Requirements

- Q-01 (added by change 040): Every node of a source with `sh:select` is a question. Its words are its `rdfs:label`,
  `skos:prefLabel` or `sh:name`; its comment says more; `dcterms:subject` or `sh:targetClass` name what it is about. A
  source lists at most 500 questions, in the order of their words.
- Q-02 (added by change 040): A question is answered read-only over the source, with the prefixes it declares
  (`sh:prefixes` and `sh:declare`). Each cell is a term, named by its label and opening it, or a value shown as text.
  An answer gives at most 1,000 rows and says when it was cut.
- Q-03 (added by change 040): A question that uses SERVICE, that would change data (INSERT, DELETE, LOAD, CLEAR, CREATE,
  DROP, COPY, MOVE, ADD) or that is not a SELECT is never run; it is listed, and its answer says why. Strings, addresses,
  comments, variables and prefixed names are set aside before the keywords are looked for.
- Q-04 (added by change 041): A question's `dcterms:type` says how its answer is drawn: "table" (the default), "heat map"
  (a row, a column and a number) or "diagram" (from, to and an optional label). Any other word is read as "table". Every
  drawing is shown with its table, and an answer with too few columns for its drawing
  says so and is shown as its table, and an answer with no rows says so and draws nothing.
- Q-05 (added by change 041): A heat map writes each number as text in its cell, shades each of five steps in colours that
  meet WCAG 2.2 AA with their text, and names itself to assistive technology. A diagram lays its terms out in layers from
  where arrows start, and lists every arrow as text ("Ask to Triage"); each term opens it.
- Q-06 (added by change 041): A class or property that names a question with `rdfs:seeAlso`, or that a question is about,
  offers the question in its detail panel, and an item offers the questions about each of its classes. Choosing one opens
  it in the Questions view.
- Q-07 (added by change 040): A class placed under a SKOS concept with `dcterms:subject` is listed under that concept, its
  facet; facets are ordered by `sh:order`, then label, and each lists its classes with the number of their items. A class
  under a facet opens the table of its items. A concept no class is placed under is not a facet.
- Q-08 (added by change 040): A header (`owl:Ontology`, `skos:ConceptScheme` or `void:Dataset`) names where to start with
  `void:exampleResource`. Start points are listed above the facets, and the first one the source says something about is
  the first focus when no address names one (spec 005 V-18).
- Q-09 (added by change 082): An answer takes the place of the list of questions, with **All questions** above it to go
  back. Its heading is in the window and takes the focus; going back puts the focus on the question it answered. The
  browser's back button returns to the list too.

Hosts answer questions, a question and facets through the read-only paths `api/questions`, `api/question` and
`api/facets`; a published site carries them worked out at publishing time (spec 011 H-01).

### Key entities

- **Question**: its address, words, comment, what it is about, its drawing and its query.
- **Answer**: the columns, the rows, whether it was cut, and the drawing it fits.
- **Facet**: a concept, its order and its classes.

## Success criteria

- SC-01: a question that could reach out or change anything is never run, shown by planted questions of each kind.
- SC-02: every drawing has a text form a screen reader reads, checked in a real browser.

## Acceptance

| Requirement | Evidence |
|---|---|
| Q-01 | `tests/test_readings.py::test_the_questions_a_source_declares_are_listed_with_what_they_are_about` |
| Q-02 | `tests/test_readings.py::test_a_question_is_answered_over_the_data_with_labels` and `::test_an_answer_is_cut_at_its_row_limit_and_says_so` (a planted limit of one row) |
| Q-03 | `tests/test_readings.py::test_a_question_that_reaches_out_changes_things_or_is_not_a_select_is_not_run` (planted SERVICE, DELETE and ASK questions) and `::test_a_keyword_inside_a_string_or_address_is_not_mistaken_for_one`; `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the refusal shown in the page) |
| Q-04, Q-05 | `tests/test_readings.py::test_a_question_is_answered_over_the_data_with_labels`; `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the heat map's numbers as text, the diagram's arrows listed, each with its table) |
| Q-06 | `tests/test_readings.py::test_a_term_offers_the_questions_about_it_and_an_unknown_question_is_not_found` (an item of a class with no question is offered none); `tests/test_extensions.py::test_the_page_offers_every_new_reading` |
| Q-07 | `tests/test_readings.py::test_facets_list_their_classes_in_order_with_their_items` and `::test_a_concept_no_class_is_placed_under_is_not_a_facet_and_a_start_point_that_is_not_there_is_dropped`; `tests/test_extensions.py::test_the_page_offers_every_new_reading` (a class under a facet opens its table) |
| Q-08 | `tests/test_readings.py::test_a_concept_no_class_is_placed_under_is_not_a_facet_and_a_start_point_that_is_not_there_is_dropped` (a planted start point with no statements); `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the first start point is the first focus) |
| Q-09 | `tests/test_data_reading.py::test_an_answer_takes_the_lists_place_with_its_heading_in_the_window_and_the_focus` (the last of thirteen questions, at both sizes, in both readings); `tests/test_extensions.py::test_the_page_offers_every_new_reading` (back to the list, then to the answer before) |
