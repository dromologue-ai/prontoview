# 051 Links are shown with the classes they connect

Tier: small. 17 December 2026. Spec 005-views-and-layout (V-31 changed, V-32 added), spec 009-ontology-builder-and-wizard (O-15 added). Kit `classify.json` 1.1.0. Released as 0.20.1 with change 052.

## Scope

Makes true that a link, a property that connects one thing to another, is never shown as if it were a concept or a class, and is always shown with the classes it connects.

Change 049's inferred taxonomy listed every named term of a source, links included, and merged labels that read the same, so a class `BookingLine` and a link "booking line" became one term. A link is not an area or a kind of thing; it belongs to the classes it runs between. Now:

- **The taxonomy lists classes and concepts only.** Links are left out of the inferred terms, so no link is merged with a class. Each class, in the inferred terms, in the classes of each concept and among the classes in no concept, lists its links: out of it, where a link's `rdfs:domain` names it, to the class the link's `rdfs:range` names; and into it, from the class at the other end. The page says this in words ("booking line to BookingLine", "booking line from Booking"). A link that names neither a domain nor a range is listed apart, as connecting no class, so a person can see it belongs nowhere yet. The browser reads drafts and published sites the same way.
- **The classifier proposes links as links.** When `prontoview classify` or `classify_hierarchy` reads an entry such as "booked by" or "has room" that gathers nothing, it proposes a link from the nearest class above it, never a concept or a class, and asks where it starts, where it leads and how many; the entry above it is proposed as a class, because links start from classes. A property a Turtle hierarchy declares keeps its kind and sits with the class its domain names. `classify.json` asks first whether an entry is a link and gives the link cues.

Would be wrong if: a link were listed as a term or merged with a class; a link with a domain and a range were missing from either class; a link with neither were not listed apart; or a one-word entry were taken for a link.

Builds on: change 049. Extends: `src/prontoview/views.py`, `client/src/` (`api.ts`, `local.ts`, `main.ts`), `src/prontoview/static/`, `src/prontoview/builder.py`, `cli.py`, the kit's `classify.json` and the skill's copy, `builder/KIT-LOCK.json`.

## Oracle

- `tests/test_taxonomy.py::test_links_are_shown_with_the_classes_they_connect`: in the clinic, "at room" is listed out of Appointment to Room and into Room from Appointment, and "note" is listed apart; the planted defect, the same link without its domain and range, belongs to no class.
- `::test_a_source_without_concepts_is_given_a_taxonomy_of_its_distinct_terms`: the class BookingLine is a term of its own, and the link "booking line" is listed with Booking and BookingLine.
- `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (browser): the same links on the page, from the server and from a draft.
- `tests/test_builder.py::test_a_link_in_a_hierarchy_is_proposed_as_a_link_from_its_class`: "booked by" and "has room" are links from Appointment, asked where they start and lead; a declared property keeps its kind; "Booking" is not a link.

## Specify

Spec 005: V-31 changed, V-32 added with its acceptance row and task T018. Spec 009: O-15 with its acceptance row and task T015. The register lists both.

## Ship

`npm run build` rebuilt the page; `tools/builder_kit.py --lock` rewrote `KIT-LOCK.json`. Released as 0.20.1.
