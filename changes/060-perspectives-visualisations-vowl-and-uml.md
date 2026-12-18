# 060 Perspectives apart from visualisations, VOWL in full, and UML after the OMG Ontology Definition Metamodel

Tier: large. 18 December 2026. Spec 005-views-and-layout (user story 9; V-44 to V-49 added; V-42 narrowed to the data layer), spec 001-design (ways in). Standards manifest: the ODM UML profile added to `notations`, VOWL's coverage brought up to date. Kit lock rewritten for the two standards files. Released as 0.25.0.

## Scope

Makes true that what a person looks at and how it is drawn are chosen apart, and that an ontology is drawn in full VOWL 2 or as a UML class diagram.

The page showed too much at once: the hierarchy and the links in a rail on the left, a picture round the focus that mixed parents, children, links and the concepts a class falls into, and the notes beside it. "Picture", "Taxonomy", "Rules" and "Text" sat in one row of views although some say what is shown and some how. Now:

- **Four perspectives.** Vocabulary (concept schemes, concepts and the classes in them), Hierarchy (classes, subclasses, equivalent, combined and disjoint classes), Links (each property from its domain to its range, with its inverse, characteristics, quantifiers and cardinalities) and Rules (SHACL shapes, their targets and their property rules with counts). `src/prontoview/diagram.py` builds each as one graph of nodes and edges, `api/diagram`, round a focus breadth first up to 80 terms (at most 300), and says when it is cut. Drafts and published sites build the same graph in `diagramOf` in `client/src/local.ts`.
- **Four visualisations.** Every perspective can be drawn every way. The VOWL diagram and the UML diagram are drawn from the graph by `client/src/diagram.ts` as SVG, with a force layout that leaves no two shapes or labels overlapping; the map and the outline follow the perspective: `api/map` takes `perspective` and sizes each tile by the distinct terms under it in that perspective alone; `api/roots` and `api/children` take `section=hierarchy`, `vocabulary` or `links`. The hierarchy's outline is its tree, the vocabulary's the taxonomy, the rules' the list of shapes.
- **VOWL in full.** Besides the colours of change 056: equivalent classes as one double circle naming its equivalents, union, intersection and complement with their signs and dashed lines to their members, "Subclass of" with an open arrowhead, "Disjoint with", filled arrowheads at a link's range, a link and its inverse as one line with both names and two arrowheads, characteristics and quantifiers under the name, cardinalities beside it, and Thing, a literal and each datatype drawn again for each link that ends at them.
- **UML after ODM.** The OMG Ontology Definition Metamodel 1.1's profile for OWL: classes as boxes stereotyped `«owlClass»`, `«rdfsClass»`, `«unionClass»` and the like, data links as attributes with multiplicities, object links as associations with role names and multiplicities, subclasses as generalisations, and disjointness and the vocabulary's and rules' relations as dependencies named by stereotype. SKOS and SHACL terms, which ODM's OWL profile does not cover, take `«skosConcept»`, `«skosConceptScheme»` and `«nodeShape»`.
- **A quieter page.** The left rail is gone: two rows of buttons choose the perspective and the visualisation, with Table, Questions and Compare as tools beside them; start points, facets and the person's tags fold under "Start points and tags". The layout has two columns, the view and the detail.
- **Text, keyboard and marks.** Every diagram has a text twin that says each term, line and attribute in words with the person's marks, every shape is a button, a Key explains the notation, and Alt with an arrow moves a shape as a drag does. Moved shapes are kept with the person's marks, for each notation and perspective apart, as fractions of the picture as first laid out. The personal file keeps the perspective (`layout.perspective`).
- **The data layer** has no perspectives and keeps its picture round the focus, its map, an outline of its own hierarchy, text and the table.

Addresses carry `perspective=`; an address from before (`view=taxonomy`, `view=rules`, `view=text`) opens where it did. The live site's check, which runs against whichever release is served, reads from the page whether it offers perspectives and checks the drawing it has.

The UML profile is added to the standards list under `notations`, with what is covered and what is not yet. Like VOWL, it is referenced, not stored: its specification is published by the OMG at https://www.omg.org/spec/ODM/1.1/.

Would be wrong if: a concept or link were drawn in the hierarchy, or a subclass in the links; a view showed more than one perspective; a draft drew a perspective otherwise than the server; equivalent classes were two circles; a cardinality restriction that names no class landed on a line to another class because of the order restrictions are read in; a datatype in UML were drawn as a box rather than an attribute's type; any two shapes or labels overlapped; the text twin missed a term, line or attribute; a moved shape were not where it was left after a reload; an old address opened somewhere else.

Builds on: changes 049, 051, 053 and 056, and follows 058, which 0.23.1 released, and 059, which 0.24.0 releases. Extends: new `src/prontoview/diagram.py` and `client/src/diagram.ts`; `notation.py` (concept, scheme and shape elements), `views.py`, `server.py`, `hosted.py`, `personal.py`; `client/src/` (`api.ts`, `local.ts`, `main.ts`, `address.ts`, `personal.ts`, `ring.ts`); `src/prontoview/static/`; `builder/standards/`; `docs/using.md`.

Not yet (spec 005's open tasks): VOWL class sizes by number of members and `owl:oneOf`; ODM `«rdfsDomain»` and `«rdfsRange»` dependencies; lines routed round boxes in UML.

## Oracle

- `tests/test_perspectives.py` on `tests/vowl/full.ttl`, a made-up lending library that uses every part of the notation: each perspective holds only its own terms and relations (the planted defect of a concept or link among the classes is caught, an unknown perspective refused); equivalence, union, complement and disjointness; an inverse with its cardinality, a functional link, a qualified and an unqualified restriction kept apart, Thing and datatype copies; the rules' counts; a focus drawn first and a limit that cuts; outlines and maps by perspective (an unknown section refused); the personal file keeps the perspective.
- `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (browser): all sixteen pairs from the server and from the same file as a draft, no overlaps, the twin listing every term, line and attribute, the VOWL double circle, operators and arrowheads, the UML stereotypes, attributes, roles and triangles, the address, a term opened from the keyboard, and the draft drawn as the server draws.
- The older page tests moved to the new views: `tests/test_page.py` (crowded focus and dragging now on the diagram), `test_vowl.py`, `test_taxonomy.py`, `test_drafts.py`, `test_rules.py`, `test_personal.py`, `test_extensions.py` and the site check.

## Lessons

- The parity test caught two real differences between the server and drafts: the map's tile size counted the whole hierarchy on the server and only distinct terms in the browser, and an unqualified cardinality landed on whichever line existed first. Both now follow one rule, written into the perspective: size by distinct terms in that perspective; an unqualified restriction belongs to the line to the range.
- The browser test first wrote its marks file beside the fixture in the repository, which changed how the next run opened. Tests that drive the local server now open a copy in a temporary folder.
- The new diagram pane took the class name `diagram`, which the questions' own diagram already used, so a test found the wrong element and the questions' drawing was hidden. New panes take names no existing view uses.
- A browser test written while the picture was the opening view waited for the ring's focus to be visible. Once an ontology opens in its diagram that ring is hidden, so a test should wait for what every view shows, the detail's heading, not for one visualisation's marks; the Build your own test was moved to that wait.

## Specify

Spec 005: user story 9, V-44 to V-49 with acceptance rows, three edge cases, the diagram as a key entity, tasks T021 and T022 and the open tasks. V-42 now holds for the data layer's picture. Spec 001: perspectives and visualisations among the ways in. The register lists V-44 to V-49.

## Ship

`npm run build` rebuilt the page; `tools/builder_kit.py --lock` rewrote `KIT-LOCK.json` for the standards README and manifest. The package, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to 0.25.0; the skills are unchanged. The whole suite was run before pushing.
