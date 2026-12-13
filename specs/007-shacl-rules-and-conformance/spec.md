# Feature specification: SHACL rules, shown, defined and checked

**Folder**: `specs/007-shacl-rules-and-conformance/` | **Status**: Active | **Changes**: 015, 018, 020

SHACL is the W3C language for rules about RDF: a **shape** says what a thing of a class must have. ProntoView shows
every shape a source declares in plain words, lets a person define rules on a class, and checks data against the rules
that apply to it (here **conformance** means data meeting its shapes; the Pronto conformance kit is spec 003). The page
and the server check with the same code paths in two languages and must give the same answers.

## User scenarios and testing

### User story 1: read the rules in plain words (priority P1)

**Independent test**: open a fixture with every SHACL Core constraint; each is said in words, and one with no words is
still shown by name.

**Acceptance scenarios**:

1. **Given** a source with shapes, **when** the Rules view opens, **then** every node shape is listed with its target
   classes and its rules in plain words, nested shapes as nested lists.
2. **Given** a term, **when** its detail opens, **then** it shows the rules of every shape that is it, targets it or
   targets one of its types.

### User story 2: define a rule without writing SHACL (priority P1)

**Acceptance scenarios**:

1. **Given** an editable class, **when** a person fills the rule form, **then** a named property shape is written on the
   class's shape (made if absent), with no blank node, said back in words, and removable and undoable.
2. **Given** a read-only source, **then** no rule form is offered.

### User story 3: does my data meet its rules? (priority P1)

**Acceptance scenarios**:

1. **Given** mapped data, **when** it is checked, **then** the counts meeting every rule, having no rule and failing are
   given, with the commonest problems and the first items that fail, in words.
2. **Given** each kind of core constraint broken on purpose, **then** each failure is said.
3. **Given** the kit's examples, **then** the server agrees with pySHACL, and the page agrees with the server.

### Edge cases

- A deactivated shape judges nothing.
- A constraint outside SHACL Core is named as not checked, never silently passed.
- Warnings are counted apart: data conforms when no result is a violation.

## Requirements

- V-10 (added by change 015): Every source shows its rules. The Rules view lists the SHACL node shapes it declares, in label order with the classes each targets, and opens each to say its rules in plain words; a term's detail shows the rules of every shape that is the term, targets it, or targets one of its types, with the contract's own shapes for a Pronto record. Each constraint SHACL Core defines is said in words, nested shapes (`sh:or`, `sh:and`, `sh:xone`, `sh:not`, `sh:node`, qualified shapes) as nested lists, property paths in words and query constraints with their query. A constraint the page has no words for is shown by its name, so none is hidden. Hosts answer this through the read-only `api/overview` and `api/term` paths.
- V-11 (added by change 015): In an editable file, a class or a shape offers a form to define a rule: the property, required or not, at most one value or not, what each value is (text, number, whole number, date, yes or no, web address, a thing of a class, one of a list), a pattern and a message. It is written as a named property shape on the class's shape, made and named after the class when there is none, with the list of allowed values made of named cells, so no blank node is written and every rule can be removed and undone. The MCP server's `add_rule` makes the same statements as the form.
- V-16 (added by change 018): Each item of data is checked against the SHACL rules that apply to it: those of every shape that targets one of its classes, or a class above one of them, or is itself such a class. The core of SHACL is checked (counts, class, datatype, node kind, allowed values, required value, pattern, length and numeric bounds, on a property or its inverse); any other rule is named as not checked. An item's detail says whether it meets every rule that applies, or which it does not, in plain words. The page and the MCP server's `check_data` check the whole data: how many items meet every rule, how many have no rule, how many do not, the commonest problems and the first items that fail. A draft is checked in the browser with the same rules in the same words as the server. Hosts answer all of this through the read-only `api/overview`, `api/term` and `api/search` paths (`layer`, `class` and `check=1`), so a host needs no new path.
- O-03: The rules checker reads every SHACL Core constraint the kit's shapes use, including `sh:node`, `sh:and`, `sh:or`, `sh:not`, `sh:xone`, `sh:closed`, `sh:equals`, `sh:disjoint`, `sh:lessThan` and `sh:lessThanOrEquals`, and keeps each result's severity. Data conforms when no result is a violation; warnings are counted and shown apart. The page's checker and the server's give the same results on the same data, and the server's agree with pySHACL on the kit's examples.

### Key entities

- **Node shape**, **property shape**, **constraint**, **result** (focus, path, severity, message).

## Success criteria

- SC-01: the server's results equal pySHACL's on the kit's examples, and the page's equal the server's.
- SC-02: every core constraint has a planted failure that is reported in words.

## Acceptance

| Requirement | Evidence |
|---|---|
| V-10 | `tests/test_rules.py::test_every_shape_is_listed_and_each_term_carries_the_rules_that_bear_on_it` and `::test_each_rule_is_said_in_plain_words_and_none_is_hidden` (a constraint with no words still shown by name); `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects`, where a demo with no shapes fails |
| V-11 | `tests/test_rules.py::test_a_rule_is_defined_on_a_class_in_the_page_shown_in_words_and_removed` (a read-only source offers no form; `add_rule` over MCP gives the same statements) |
| V-16 | `tests/test_layers.py::test_each_item_is_checked_against_the_rules_that_apply_to_it` (a switched-off shape judges nothing) and `::test_each_kind_of_rule_says_what_is_wrong` |
| O-03 | `tests/test_builder.py::test_the_server_agrees_with_pyshacl_on_the_kits_example`, `::test_each_new_kind_of_rule_says_what_is_wrong` (a planted failure of each new constraint) and `::test_the_page_judges_as_the_server_does` (the page's checker under Node on the same data) |
