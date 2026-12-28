# Feature specification: an implementer's operations with no record chosen

**Folder**: `specs/018-implementer-operations/` | **Status**: Active | **Changes**: 097

An **implementer** serves the authoring interface of the viewer contract and declares the operations it accepts (spec 003).
Spec 008 gives the forms that change a record that is there. This area gives the rest: adding a **new record**, changing
the **source as a whole**, such as its name and version, and editing the implementer's **vocabulary** (its classes and
properties) and **taxonomy** (its concepts), synonyms included. ProntoView keeps none of these records: the implementer's
service checks each change and stores it, wherever the implementer runs it.

## User scenarios and testing

### User story 1: add a record (priority P1)

**Independent test**: a real browser adds a section and a book in it to the reference implementer, which is then asked what
it holds.

**Acceptance scenarios**:

1. **Given** a class that an operation adds records of, **when** a person opens **Add** beside it, or under **Change this
   source**, **then** the operation's form opens for a new record, with any values the implementer starts it from.
2. **Given** the implementer accepts it, **then** the new record comes into view.
3. **Given** the implementer refuses it, **then** the refusal is shown in its words, what was typed is kept and nothing
   changes.

### User story 2: change the source as a whole (priority P1)

**Acceptance scenarios**:

1. **Given** an operation that names no class, **then** it is offered on the source, filled with what the source holds now
   where the implementer says.
2. **Given** an implementer that does not say, **then** the form is empty and says so.

### User story 3: edit the vocabulary and the taxonomy (priority P1)

**Acceptance scenarios**:

1. **Given** operations on `owl:Class` and `skos:Concept`, **when** a person adds a class with two synonyms, **then** the
   class comes into view with a form that holds them, and a third synonym can be added there.

### Edge cases

- An implementer with no record yet and no starting inputs gives no revision to change from; the page says so.
- Someone else's change in between makes the form's revision stale: the implementer refuses, and nothing is overwritten.
- A second press while the first is on its way is not sent.
- A value a record holds that is no longer among the choices is still offered, so saving it unchanged changes nothing.

## Requirements

- OP-01: For each declared operation that adds a record, an editable records source offers an empty form headed with the
  class: beside that class, above the table, and under **Change this source**. It is sent with
  `new` as the implementer's starting inputs say, and true where it gives none.
- OP-02: An operation that names no class is offered under **Change this source**, reached from the menu and in **About**,
  where the operations are gathered as records, vocabulary and taxonomy.
- OP-03: A form with no record chosen starts from the implementer's answer to `GET /v1/operations/{operation}`, asked when
  the form is opened. An answer that does not match the operation's inputs is refused. Where the implementer answers 404
  the form is empty, at the revision its records are read at, and for the source as a whole it says that the present
  values are not known.
- OP-04: An input with choices offers those and no others, one or several as the input takes. Inputs, operations and
  choices are called what the implementer calls them, an input the declaration requires says so, and those come first.
- OP-05: An operation on the vocabulary or the taxonomy names the class of its terms. Its form is offered on a term of that
  class as on any record, filled from `GET /v1/records`.
- OP-06: After an accepted edit the source is shown at its new revision, on the record that was added where exactly one
  was, and every form starts again from there. A refusal is shown in the implementer's words and keeps what was typed.
- OP-07: A read-only session, a hosted view and a published view offer none of these forms and have no path for them. A
  model harness has the same starting inputs through `operation_inputs`.

## Success criteria

- SC-01: Through the page alone, by keyboard, a person adds a record, changes the name and version, loads a pack, adds
  a concept, and adds and changes a class, with synonyms.
- SC-02: The same holds for an implementer of contract 2.0, which gives no starting inputs.

## Acceptance

| Requirement | Evidence |
|---|---|
| OP-01 | `tests/test_operations.py::test_everything_is_added_and_changed_from_the_page_alone`, `::test_a_new_record_starts_from_what_the_implementer_gives_and_is_named_once_made`, `::test_with_no_record_and_no_start_the_reason_is_given` |
| OP-02 | `tests/test_operations.py::test_everything_is_added_and_changed_from_the_page_alone`, `::test_the_source_as_a_whole_starts_from_what_it_is_now` |
| OP-03 | `tests/test_operations.py::test_an_implementer_that_gives_no_start_leaves_an_empty_form_at_its_revision`, `::test_a_planted_bad_start_is_refused` (planted: eight answers that cannot be read) |
| OP-04 | `tests/test_operations.py::test_everything_is_added_and_changed_from_the_page_alone` |
| OP-05 | `tests/test_operations.py::test_everything_is_added_and_changed_from_the_page_alone` |
| OP-06 | `tests/test_operations.py::test_everything_is_added_and_changed_from_the_page_alone` (planted: a refusal of each kind), `::test_a_new_record_starts_from_what_the_implementer_gives_and_is_named_once_made` (planted: a stale revision) |
| OP-07 | `tests/test_operations.py::test_an_operation_that_only_changes_what_is_there_is_not_started`, `::test_a_harness_adds_a_record_and_a_class` |
