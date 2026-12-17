# 052 Browse a large taxonomy, open an ontology's parts, and name a link

Tier: small. 17 December 2026. Spec 005-views-and-layout (V-33 to V-35 added). Released as 0.20.1 with change 051.

## Scope

Makes true that a large taxonomy can be browsed rather than scrolled, that the list of sources offers an ontology's taxonomy, concepts and classes directly, and that a link can be named where it is shown.

- **A letter index and a find box.** `api/taxonomy` counts the concepts, or the inferred terms, filed under each initial (the first letter without accents, in capitals, else #), and takes a `letter` and words (`q`) that keep only the concepts, terms and lone classes that match. The Taxonomy view shows the letters with their counts and a find box above the lists; a taxonomy larger than one page opens at its first letter, and without a chosen letter its rows are filed under a heading for each letter. The read-only build a host serves accepts the same two parameters.
- **An ontology's parts in the list of sources.** Under each ontology, taxonomy and vocabulary, the list names its taxonomy, its concepts and its classes. Each opens the view that shows it: the Taxonomy view, or the table of only the concepts or only the classes. The table counts `owl:Class` and `rdfs:Class` alike as classes, and a source with none of a kind lists none rather than failing. The list says which part is shown, and returns to the source alone when another view is chosen.
- **Naming a link.** In a file of one's own or a draft, each link in the taxonomy, and the detail panel of a link, has a Name button. The new name replaces the link's `rdfs:label` through the same checked, undoable change as every other edit; nothing else of the link changes.

Would be wrong if: a letter or words kept a concept, term or lone class that does not match, or lost one that does; a part opened the wrong view or listed terms of another kind; or naming a link changed anything but its label.

Builds on: changes 039 (addresses), 049 and 051. Extends: `src/prontoview/views.py`, `server.py`, `tools/web_build.py`, `client/src/` (`api.ts`, `local.ts`, `main.ts`), `src/prontoview/static/`.

## Oracle

- `tests/test_taxonomy.py::test_a_large_taxonomy_is_browsed_by_letter_and_by_words`: the clinic files one concept under E and one under R; R keeps Resources, "EQUIP" keeps Equipment and no lone class, A keeps Appointment, and Z keeps nothing; the bookings' terms are filed under B and G.
- `::test_the_concepts_and_the_classes_of_an_ontology_are_listed_on_their_own`: the clinic's two concepts and five classes; `owl:Class` and `rdfs:Class` both counted; a source with no concepts lists none; an unknown class is still refused.
- `::test_a_host_answers_the_taxonomy_read_only`: the host's build answers a letter.
- `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (browser): the letters and a chosen letter on the page; the list names the draft's taxonomy, concepts and classes, and each opens its view; "booking line" is named "has line", which the file then holds as its only label, with its domain kept.

## Specify

Spec 005: V-33 to V-35 with their acceptance rows and task T018; the register lists them.

## Ship

`npm run build` rebuilt the page. Released as 0.20.1: the package version, the skills pack and the install lines move to it.
