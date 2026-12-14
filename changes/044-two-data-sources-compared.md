# 044 Two data sources compared, each with its note

Tier: small. 14 December 2026. Released with changes 038 to 043 and 045 as 0.18.0. Spec 006-layers-and-mapping (V-25 to V-27 added).

## Scope

Makes true that a person can see how two data sources on one ontology differ, such as a record and a simulated run, and can tell at a glance which one an item comes from. The Compare view lists how many items each has, how many are the same, the items only in each and each changed item with the statements that differ, 200 changed items at a time. A data source can carry a note and a title (`Session(about=...)`, or `--note NAME=NOTE` and `--title NAME=TITLE`); the note is shown above each of its items and beside its name in a comparison. Hosts answer through `api/compare`; a published site does not offer comparison.

Would be wrong if: an ontology or a source that is not there were compared, an unchanged item were listed as changed, or a note were shown on another source's items.

Builds on: change 018 (mapping data onto an ontology). Extends: `readings.py`, `server.py`, `hosted.py`, `cli.py`, `client/src/main.ts`, `client/src/readings.ts`.

## Oracle

`tests/test_readings.py::test_two_data_sources_on_one_ontology_are_compared_item_by_item` (one changed, one only in each; an ontology and a missing source refused) and `::test_the_command_line_gives_a_note_and_a_title` (a note for a source that is not there refused). In a real browser, the comparison's counts and changed row, and the note above an item.

## Specify

Spec 006: V-25 to V-27 with their acceptance rows; tasks T008 and T009.

## Ship

Released in 0.18.0.
