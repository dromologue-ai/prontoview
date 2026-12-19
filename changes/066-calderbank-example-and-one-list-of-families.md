# 066 The Calderbank example, and one list of ontology families

Tier: small. 19 December 2026. Specs 005-views-and-layout (V-34 changed) and 012-releases-and-ci (R-14 changed). Released as 0.26.0.

## Scope

Two things, both about what a first-time visitor to ProntoView's own site meets.

- **A real-sized example.** The site's viewer showed only the builder kit's tool library, a few dozen terms: too small to show what the diagrams, the folding, the taxonomy, the rules and the check of records do with a model of working size. Calderbank, a made-up firm, is now in the repository under `examples/calderbank/`, under the Apache License 2.0 like the rest of it: an ontology of 57,042 statements (some 3,800 terms, with the SHACL shapes its records must meet) and 35,714 statements of records. The site's viewer opens it first, its records mapped onto it, with the tool library after it.
- **One list of families.** The list of sources grouped its entries under Ontologies, Taxonomies, Vocabularies and Data, and named under each source its taxonomy, its concepts and its classes (change 052). The perspectives and views below the list already choose what part of a source is shown, so the list said everything twice. It now names each source once, as families: each ontology, taxonomy and vocabulary, followed by the data mapped onto it. Drafts in the browser stay apart. The table of an ontology's terms gains a filter beside its words, Every term, Only its classes or Only its concepts, which keeps what the list's parts used to offer.

Would be wrong if: the list named a part of a source or grouped sources by kind; a data source came before the ontology it is mapped onto; the table could no longer show only the classes or only the concepts; or the published Calderbank lost a statement of its files.

Builds on: changes 052 and 061. Extends: `client/src/main.ts`, `tools/official_site.py`, `src/prontoview/static/`, `docs/using.md`; adds `examples/calderbank/`.

## Oracle

- `tests/test_official_site.py::test_the_site_is_this_release`: the viewer lists Calderbank, its records mapped onto it, then the tool library and its records, each called fictional.
- `::test_calderbank_is_published_whole_and_unchanged`: the published ontology and records hold exactly the statements of the files, 57,042 and 35,714. Planted defect: leaving one of the ontology's three files out gives a different count, which the check refuses.
- `::test_a_visitor_opens_calderbank_first_and_then_its_records`: in Chromium, the site's viewer opens on Calderbank, lists the four sources once each with no group, and opens Calderbank's records mapped onto it, each within a budget (15 and 10 seconds), measured on every run.
- `tests/test_layers.py::test_a_visitor_sees_the_ontology_and_the_data_apart_and_maps_data_in_the_browser`: the list is Shop, then Shop data, with no group by kind (it was a Data group before this change, which the new assertion refuses).
- `tests/test_taxonomy.py::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy`: a draft is listed once with none of its parts; the table's filter offers Every term, Only its classes and Only its concepts, and shows the two concepts and then the five classes, as the list's parts did.
- `tests/test_page.py::test_a_vocabulary_is_made_in_the_page_and_filled_from_its_table`: no group by kind.

## Lessons

- A published view reads a single Turtle file per source most cheaply. Joining Calderbank's three files as N-Triples made 14 MB for the browser to fetch; joining the Turtle as written, which is safe because the three files declare the same prefixes and name no blank node, made 5.8 MB. The test of whole and unchanged statements is what makes the cheaper join safe to keep.
- Calderbank's size is a measured claim, not a guess: the new browser test times the first view and the opening of the records on every run. On a laptop they took 1.2 and 0.4 seconds; both sources together are some 93,000 statements, under the 200,000 that change 045 measured a published site at.

## Specify

Spec 005: V-34 changed, with task T026 and its acceptance row. Spec 012: R-14 changed, with its acceptance row. `docs/using.md` describes the list and the table's filter. `examples/calderbank/README.md` says what each file holds.

## Ship

Released as 0.26.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to it. `npm run build` rebuilt the page; `tools/builder_kit.py --lock` relocked the skills.
