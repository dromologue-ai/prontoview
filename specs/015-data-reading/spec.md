# Feature specification: the data reading

**Folder**: `specs/015-data-reading/` | **Status**: Active | **Changes**: 082

ProntoView's page was made for a person who reads or builds an ontology. Data structured by an ontology is also read by
people who will never look at the ontology: they want to know what is there, what each thing is, and what it is linked
to. The **data reading** is the page arranged for them. The publisher chooses it for a source with one option, and the
ontology stays one link away.

Everything the reading shows, its words, its order and its groups, comes from what the source states in SHACL, SKOS, OWL
and RDFS. ProntoView names no subject of its own in it.

## User scenarios and testing

### User story 1: see what a source holds (priority P1)

A person opens a source published as data. The first screen names every facet; under each are what it means, its classes
with how many items each has, and the questions about them.

**Why this priority**: without it the first screen is a diagram of classes, which answers a question this person has not
asked.

**Independent test**: at 1,400 by 900 and at 390 by 844 the first screen names every facet and offers nothing that makes
or maps an ontology.

**Acceptance scenarios**:

1. **Given** a source opened with `--open plants.ttl=data`, **when** a person opens it, **then** every facet's name is in
   the window and the only word of the ontology is the link to it.
2. **Given** the same source with no option, **when** a person opens it, **then** it opens as it did before this feature.

### User story 2: find an item in a table (priority P1)

A person chooses a class and reads its items as a table whose columns say something: the ones the publisher orders, or,
where no order is stated, the properties most items have. They sort by a column and keep the items linked to one thing.

**Independent test**: a table shows the columns its shapes order; with no order it shows at least three that differ from
row to row.

### User story 3: read an item and move to what it is linked to (priority P1)

A person opens an item and reads its own facts, then what is linked to it in both directions, gathered and labelled. Every
name opens that item's page.

**Independent test**: an item linked to more than forty others shows them gathered under labels, never property names, and
each opens.

### User story 4: ask a question and see the answer (priority P2)

A person chooses a question and the answer is where they are looking, with a way back to the list.

### Edge cases

- A class that holds data and lies under no facet is listed under "Everything else", so no data is out of reach.
- A class with nothing in it is folded away under its facet, with the facet still named.
- A property with no label is shown as the words of its name ("areaInMetres" reads "area in metres"). A link that leads
  here through a property with no declared inverse reads: Linked here by "watered by".
- A column is read along its own property only, as its shape states it; the item's page reads a link from both ends.
- An address naming a column the table no longer has opens the whole class.
- An address naming a class as an item opens the class's table.
- An item with no value in the sorted column comes last, whichever way the column is sorted.

## Requirements

- D-01 (added by change 082): `--open NAME=data`, for `prontoview serve` and `prontoview publish`, and `open` in a host's
  `about`, open the source NAME as data. `data` is the only value; any other, or a name that is not a source given, is
  refused. A source with data opened so is the first the page shows when the address names none. With no option, a source
  opens exactly as before.
- D-02 (added by change 082): The data reading leaves out what makes or maps an ontology: Build your own, Create, Open a
  file, Map a data file, the person's drafts, the layers, the perspectives and the visualisations. **See the ontology**
  opens the ordinary page at the ontology, and **Back to the data** returns. The address says which (`reading`), and the
  browser's back button moves between them.
- D-03 (added by change 082): The reading opens on the facets (spec 013 Q-07). Each facet's name is in the first window;
  below, each has its definition, its classes with the number of their items, and the questions about it or its classes,
  the first four in sight. Every class is counted, however many there are.
- D-04 (added by change 082): A class opens as a table of its items, a hundred at a time. Its columns are the properties
  its shapes, and those of the classes above it, give an `sh:order`, in that order and named by `sh:name`. Where none is
  ordered they are the properties more than half its items have, at most six, those whose value is the same in every item
  left out; where fewer than three remain, the three most used that tell items apart. A link in a cell opens the item it names. A
  cell shows five values and says how many more there are.
- D-05 (added by change 082): Each column sorts both ways, numbers by size, saying so to assistive technology. A column of
  links filters the table by what it links to, each choice with the number of items it would leave; the table also filters
  by words. The sort and the filters are kept in the address. A sort or filter that names no column is refused.
- D-06 (added by change 082): An item has a page: its class, its name, its definition, its own facts, then what is linked
  to it, then its identifier and statements, folded. A fact is labelled by `sh:name` or the property's label. Where the
  ordinary page would let the person edit the item, its page does too, and shows the item again once it is saved.
- D-07 (added by change 082): What is linked to an item is gathered by property, both directions together: a link stated
  only from the other end is labelled by the inverse's name and shown once. Where the shapes give `sh:group`, the
  gatherings lie under the group's label, in the groups' `sh:order`. A gathering says how many it holds, shows fifty and
  gives the rest when asked. Every name opens that item's page.
- D-08 (added by change 082): The server and a published site give the same tables and pages. A host answers them
  on `api/search` and `api/term`, two paths it already serves, with the parameters the web build's manifest lists.
- D-09 (added by change 082): `prontoview bench` measures the data reading and holds it to budgets: the first opening or
  first sort of a class within 15 seconds on the large fixture, opening or sorting it again within 1 second and an item's
  page within a quarter of a second, at the 95th percentile. A published site of the largest size opens a table within 4
  seconds and sorts it or opens an item within 2.

The answer to a question takes the list's place in this reading and in the ordinary Questions view: spec 013 Q-09.

### Key entities

- **Data reading**: the page arranged for a person reading data; one of two readings of a source opened as data.
- **Key**: the name of a column or a gathering: a property's address, with `^` before it when it is read from the other end.
- **Gathering**: the things one property, or it and its inverse, links to an item.

## Success criteria

- SC-01: every acceptance test of the reading passes at 1,400 by 900 and at 390 by 844, and fails on release 0.32.0.
- SC-02: no page of the reading is wider than the window at either size.

## Acceptance

| Requirement | Evidence |
|---|---|
| D-01 | `tests/test_data_reading.py::test_open_is_said_only_where_it_was_asked_for_and_a_bad_value_is_refused` (planted bad values), `::test_a_published_site_says_open_and_with_no_option_is_written_as_before` and `::test_the_ontology_is_one_link_away_and_with_no_option_the_source_opens_as_before` |
| D-02 | `tests/test_data_reading.py::test_the_first_screen_names_every_facet_and_offers_nothing_that_makes_an_ontology` (every control in sight is read, the menu open) and `::test_the_ontology_is_one_link_away_and_with_no_option_the_source_opens_as_before` |
| D-03 | `tests/test_data_reading.py::test_the_first_screen_names_every_facet_and_offers_nothing_that_makes_an_ontology` and `::test_every_class_is_counted_and_one_under_no_facet_is_still_reached` (planted: 205 larger classes) |
| D-04 | `tests/test_data_reading.py::test_a_table_has_the_columns_its_shapes_order_under_the_names_they_give` (shapes written out of order), `::test_with_no_order_the_columns_are_those_most_items_have_that_tell_them_apart` (planted: a property the same in every row), `::test_a_table_is_given_a_page_at_a_time` and `::test_the_table_shows_sorts_filters_and_keeps_its_place_in_the_address` |
| D-05 | `tests/test_data_reading.py::test_a_column_sorts_by_size_both_ways_with_an_item_that_has_none_last`, `::test_a_linked_value_filters_and_each_choice_says_what_it_would_leave`, `::test_a_sort_or_filter_that_is_not_a_column_is_refused` (planted) and `::test_the_table_shows_sorts_filters_and_keeps_its_place_in_the_address` |
| D-06 | `tests/test_data_reading.py::test_an_item_shows_its_facts_then_what_is_linked_to_it_from_both_ends_under_labels` and `::test_an_item_linked_to_forty_others_gathers_them_and_each_opens`; `tests/test_items.py::test_an_item_is_edited_from_its_page_in_the_data_reading` |
| D-07 | `tests/test_data_reading.py::test_an_item_shows_its_facts_then_what_is_linked_to_it_from_both_ends_under_labels`, `::test_a_link_with_no_label_or_inverse_reads_as_words_and_never_as_a_property_name`, `::test_a_gathering_too_long_to_show_at_once_gives_the_rest` and `::test_an_item_linked_to_forty_others_gathers_them_and_each_opens` |
| D-08 | `tests/test_data_reading.py::test_a_published_site_reads_as_the_server_does` (thirteen pages compared line by line) |
| D-09 | `tests/test_bench.py::test_the_example_is_within_every_budget`, `::test_a_data_reading_budget_that_cannot_be_met_is_reported` (planted budgets) and `::test_the_large_fixture_is_within_every_budget`; `tests/test_published_size.py::test_a_site_of_the_largest_size_opens_within_its_budgets` |
