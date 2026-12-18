# 056 Links apart from the hierarchy, and the picture in the VOWL notation

Tier: medium. 18 December 2026. Spec 005-views-and-layout (user story 8; V-40, V-41 and V-42 added), spec 001-design (the tree). Standards manifest: `notations` added, with VOWL 2.0. Kit lock rewritten for the two standards files. Released as 0.22.1.

## Scope

Makes true that the hierarchy of an ontology shows its classes as OWL arranges them, with its links (properties) apart, and that the picture is drawn in VOWL 2, the open Visual Notation for OWL Ontologies.

The tree read every hierarchy edge as one hierarchy, so a link with sub-links (`rdfs:subPropertyOf`) stood at the top among the classes, and a class with neither parent nor child was not shown at all. The picture drew a class's links as the raw statements that make them: "domain: name" pointing into the class, rather than the link leading from it to another class. Now:

- **The hierarchy has two parts.** The first holds classes and concepts only, with every class in no hierarchy listed after the hierarchies, so every class is shown. The second, Links, lists each link with no super-link, its sub-links beneath it, and the classes it connects in words: "Order to Customer". `api/roots` takes `section=links`. A link is any term typed as a property, whatever its first type, so `owl:FunctionalProperty` first still makes a link.
- **Each term has its VOWL element.** `src/prontoview/notation.py` names the element a term is drawn as: class, rdfs class, external, Thing, deprecated, datatype, literal, object link, data link, rdf property or annotation. A link is a data link when any of its types is `owl:DatatypeProperty`. The focus, its parents and children, its links and the tree entries carry it; drafts and published sites work it out by the same rules in `client/src/local.ts`.
- **The picture draws the notation.** Each element has VOWL's fill and shape: classes round and light blue, external classes dark blue, Thing white and dashed, datatypes yellow, object links light blue and data links green, both square. A class is joined to each class it links to by a line that carries the link's label half way along it, out on the right and in on the left; where no class is named, VOWL's Thing, or a literal for a data link. A link in focus has its domain on the left and its range on the right. Parent and child lines are dashed, as VOWL draws "Subclass of". The domain and range statements, and the type the colour already shows, are no longer drawn as relations. The radial layout stays, so link labels are labels like any other and none overlaps another.
- **Words as well as colour.** The tree says each element ("object link"), the text twin says it after each label and lists each link before the class it joins, and each picture button's name says it.

VOWL 2.0 is added to the standards list, `builder/standards/manifest.yaml`, as the first of a new `notations` list. Its original web address no longer belongs to its authors and could not be reached when this change was made, so it is referenced by the paper that describes it (Lohmann, Negru, Haag and Ertl, "Visualizing ontologies with VOWL", Semantic Web 7(4), 2016) and by the reference tool's stylesheet, from which the colours are taken, and is not stored or locked.

Would be wrong if: a link stood in the hierarchy of classes; a class in no hierarchy were missing from it; a data link whose first type is `owl:FunctionalProperty` were drawn as an object link; a class's links were drawn as "domain" or "range" relations; a link's label overlapped another label; the twin and the picture listed different entries; or a colour were the only sign of a kind.

Builds on: changes 011, 012, 049 and 051. Extends: `src/prontoview/views.py`, `server.py`, new `notation.py`; `client/src/` (`api.ts`, `local.ts`, `ring.ts`, `main.ts`); `src/prontoview/static/`; `builder/standards/`; `docs/using.md`.

Not yet drawn (listed as open in spec 005's tasks): equivalent classes as a double circle, arrowheads, set operators, disjointness and cardinalities.

## Oracle

- `tests/test_vowl.py::test_links_have_their_own_section_and_every_class_is_in_the_hierarchy`: in a made-up shop, the classes' tops are Party, Order, Old product, Product and Voucher, and the links are listed apart with their classes. Before this change the tops were Party, related to, Order and name. An unknown section is refused.
- `::test_each_term_is_named_by_its_vowl_element`: every element named; the planted defect, a data link typed `owl:FunctionalProperty` first, would be an object link by its first type alone.
- `::test_a_class_is_drawn_with_its_links_and_a_link_between_its_classes`: Order's links out to Product and Customer, Customer's link in from Order, a link's domain and range.
- `::test_the_page_draws_vowl_from_the_server_and_from_a_draft` (browser): both parts of the tree, the VOWL classes in the picture, the link labels on their lines, no overlaps, the twin and the picture the same, no "domain" or "range" relation drawn, and a data link with no range drawn to a literal; the same from the server and from a draft.
- `::test_the_notation_s_colours_meet_aa`: the notation's fills with the page's ink at WCAG 2.2 AA; a faint ink is caught.
- `tests/test_taxonomy.py`: the clinic's class in no concept now stands at the top of the tree, and the tree's roles say so.

## Specify

Spec 005: user story 8, V-40 to V-42 with their acceptance rows, the element as a key entity, two edge cases, plan notes and task T020, and the rest of VOWL as an open task. Spec 001: the tree keeps links apart. The register lists V-40 to V-42.

## Ship

`npm run build` rebuilt the page; `tools/builder_kit.py --lock` rewrote `KIT-LOCK.json` for the standards README and manifest. The whole suite was run before pushing.

Merged as pull request 26 under the number 055, which another change merged a moment before also took. This record was then renumbered 056, with every reference to it, in the pull request that releases it as 0.22.1: the package, the skills pack and the install lines move to 0.22.1. The skills are unchanged, so the wizard still needs 0.22.0 or later.
