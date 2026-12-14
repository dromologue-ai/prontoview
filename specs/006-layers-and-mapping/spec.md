# Feature specification: ontology and data layers, and mapping data onto an ontology

**Folder**: `specs/006-layers-and-mapping/` | **Status**: Active | **Changes**: 018

An **ontology** is structure and rules: classes, properties, SHACL shapes, headers, concept schemes and their concepts.
**Data** is the items that instantiate an ontology. ProntoView reads every source as these two **layers**, and lets a
person **map** a data source onto an ontology source, so the items are read with that ontology's classes, properties and
rules. Whether each item meets those rules is spec 007.

## User scenarios and testing

### User story 1: see structure and data apart (priority P1)

**Independent test**: open a file that mixes both; switch layers; search finds both and marks the data.

**Acceptance scenarios**:

1. **Given** a mixed source, **when** it is opened, **then** the page offers a switch with the count of each layer, and the
   tree, table and map show one layer at a time.
2. **Given** a source whose ontology layer holds only its header, **then** it is data and opens on its data.

### User story 2: map my data onto an ontology (priority P1)

**Independent test**: map a data file onto an ontology from the command line, over MCP, by a host and in the page; the
counts and warnings agree.

**Acceptance scenarios**:

1. **Given** a data source and an ontology source, **when** the data is mapped, **then** its items are counted by class,
   and each class or property the data uses that the ontology does not define is named.
2. **Given** a wrong source name in `--map`, **then** it is refused.
3. **Given** a read-only host, **when** a visitor maps a file onto the host's ontology or onto a draft, **then** the counts
   match the host's own mapping and the host receives no request but GETs.

### Edge cases

- The same data unmapped knows none of the classes.
- An unknown layer name is refused.

## Requirements

- V-14 (added by change 018): Every source is read as two layers, and the page says which a term is in. The ontology is the structure and the rules: classes, properties, shapes, headers, concept schemes and their concepts, and every term the data uses as a type or a property. The data is everything else with statements of its own: the items that instantiate the ontology. When a source holds data, the page offers a switch between the two, with the count of each; the tree, the table and the map show one layer at a time; search finds both and marks the data; and a term's detail opens with its layer and, for an item, the classes it belongs to. A source whose ontology layer holds nothing but its header is data, and opens on its data.
- V-15 (added by change 018): A data source can be mapped onto an ontology source: by a host or `Session(about={'data': {'ontology': 'name'}})`, with `--map DATA=ONTOLOGY` on the command line, with the MCP server's `map_data`, and in the page with Map a data file, which reads a Turtle, N-Triples, N-Quads or TriG file into a draft of data mapped onto the open source, whether that is a source on the server or a draft. The mapped data is read with the ontology: every term the ontology describes is in the ontology layer. The page shows the items by class with their counts, marks each class and property the data uses that the ontology does not define, and lists the items of one class in the table, with their class.
- V-25 (added by change 044): Two data sources mapped onto the same ontology can be compared item by item: how many items each has, how many are the same, the items only in each, and each changed item with the statements that differ, shown side by side. The changed items come 200 at a time. The Compare view is offered only where such a pair exists; hosts answer it through `api/compare`, and a published site does not offer it.
- V-26 (added by change 044): A data source can carry a note and a title, such as "simulated" for a run that is not a record: `Session(about={NAME: {'note': ..., 'title': ...}})` from a host, or `--note NAME=NOTE` and `--title NAME=TITLE` on the command line, where a name that is not a source is refused. The note is shown above every item of that source and beside its name in a comparison.
- V-27 (added by change 044): Only two data sources mapped onto one ontology are compared; asking to compare with an ontology, or with a source that is not there, is refused.

### Key entities

- **Layer**: `ontology` or `data`, stored for each term in the index (version 5).
- **Mapping**: data source name to ontology source name, from a host, the command line, MCP or the page.

## Success criteria

- SC-01: the four ways of mapping give the same counts and warnings.
- SC-02: mapping is worked out when the index is built, so opening stays within 2 seconds on the large fixture.

## Acceptance

| Requirement | Evidence |
|---|---|
| V-14 | `tests/test_layers.py::test_each_term_is_in_the_ontology_or_the_data` (an unknown layer refused) and `::test_a_visitor_sees_the_ontology_and_the_data_apart_and_maps_data_in_the_browser` |
| V-15 | `tests/test_layers.py::test_mapped_data_is_counted_by_class_and_what_the_ontology_lacks_is_named`, `::test_data_is_mapped_from_the_command_line_and_a_wrong_name_is_refused` and `::test_a_visitor_sees_the_ontology_and_the_data_apart_and_maps_data_in_the_browser` (a real browser on a read-only stand-in host, no request but GETs) |
| V-25, V-27 | `tests/test_readings.py::test_two_data_sources_on_one_ontology_are_compared_item_by_item` (an ontology and a missing source refused); `tests/test_extensions.py::test_the_page_offers_every_new_reading` |
| V-26 | `tests/test_readings.py::test_two_data_sources_on_one_ontology_are_compared_item_by_item`, `::test_the_command_line_gives_a_note_and_a_title` (a note for a source that is not there refused); `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the note above an item) |
