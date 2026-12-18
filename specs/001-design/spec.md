# ProntoView: design

Status: accepted by the owner, 5 December 2026, with the licence (Apache 2.0), this repository and where it is hosted. Nothing is built yet. Pronto's side of the arrangement, the viewer contract, is Pronto's spec 023, which names no viewer.

## What it is

ProntoView is an open-source viewer and editor for ontologies, taxonomies, and the rules and provenance inside them. It shows Pronto's standard ontology and the practice and measurement libraries, and it lets a user build and edit their own ontology graphically: classes, properties and individuals, practices, tests and measures, taxonomies and synonyms, mappings to Pronto's terms, shapes and axioms. It must stay easy to read and navigate at any size, including ontologies of millions of terms and tens of millions of statements.

It replaces Pronto's present built-in pages (Pronto specs 003, 005 and 007). It is a separate component with its own repository, licence, releases and tests. It always stays in step with Pronto through the viewer contract. It never holds rules of its own about what Pronto's records mean: every edit to a Pronto record goes through Pronto's authoring interface, so Pronto's checks decide.

## Principles

1. **Never draw the whole graph.** A person reads about ten things at a time. Every view starts from a focus and opens outward on request. Nothing is cut: anything not shown is grouped, counted and one step away. This is the "ring" approach already proven in the owner's existing record viewer, where a node's relations are grouped by relation and broken into further groups when a group is too full. ProntoView carries that approach forward and makes it general.
2. **Every picture has a text twin.** Each graph view has an equivalent tree, list or table that a keyboard and a screen reader can use. The two are always the same view, in step.
3. **Pronto decides, ProntoView shows.** The meaning of a Pronto record comes from Pronto's vocabulary and checks. ProntoView reads the contract, calls the authoring interface and shows its answers, refusals included.
4. **Local first.** ProntoView runs on the user's own machine against their own files. The user's ontology goes nowhere unless the user publishes it.
5. **Open, with the paid content kept elsewhere.** The viewer is free and open. The paid value is the dromologue practices and measures held on the hub. ProntoView opens hub content only through the hub's API with the person's own sign-in, and the hub's entitlement rules decide what it sees.

## Architecture

ProntoView has two parts, both of which run on the user's machine.

**The ProntoView server** is a small Python service on the loopback address. It opens one or more sources and builds an index of each. It answers the browser's questions a window at a time and passes edits to the right writer. Python was chosen because it uses Pronto's core directly (pronto-ontology, rdflib and pyshacl) for parsing and checks, and calls Pronto's authoring interface for edits to Pronto records. Because rdflib's in-memory graphs are too slow at the target scale, the index is an embedded on-disk RDF store with SPARQL, Oxigraph, through its Python bindings, plus a full-text index. If measurement shows a step is still too slow at scale (index building is the likely one), that step alone may move to Rust, as Pronto's own rule allows where it is justified.

**The ProntoView client** is a browser application written in TypeScript, served by the ProntoView server. It renders large views on the GPU through WebGL and uses virtualised lists, so the page only builds the rows and nodes that are on screen. It holds no copy of the ontology. It keeps only the windows it is showing, and asks the server for more.

**Sources** are what ProntoView opens:
- a Pronto framework folder, a practice or measure pack, or a delivered bundle (`pronto/` in a repository);
- any ontology file in Turtle, RDF/XML, N-Triples, N-Quads, JSON-LD or OWL/XML;
- a SPARQL 1.1 endpoint or graph store, a TrustGraph collection (through Pronto's adapter), or the hub's API with the person's sign-in.

Several sources can be open together, and each keeps its own namespace and owner. That is how a user sees their ontology beside Pronto's, with the mappings between them.

**Writers** carry edits:
- Edits to Pronto records (frameworks, practices, tests, measures, taxonomy, synonyms, mappings, library loads) go to Pronto's authoring interface, the local service or an enterprise deployment's, as operations from the operation table. ProntoView never writes those files itself.
- Edits to any other ontology are expressed as RDF Patch (a list of statements to add and remove). The server checks the patch against the ontology's own shapes if it has any, an OWL profile check if the user picks one, and Pronto's integration check (spec 019) if mappings are involved. It then applies the whole patch as one revision or refuses it, writes the file atomically and reads it back. Every revision records who made it, when and why, as PROV statements in a change log kept beside the ontology, so undo, history and diff all work.

## Making very large ontologies easy

**The index.** On first opening, the server builds and keeps on disk:
- the statements;
- the closure of the class and property hierarchies;
- each term's label in every language, its synonyms and its notation;
- each term's degree for each relation;
- its namespace and module;
- a partition of the graph into clusters, computed by community detection on the hierarchy and relations, with counts at every level;
- the validation report from the shapes;
- the provenance chain for each term.

Reopening an unchanged source reuses the index, checked by the source's digest. An edit updates only what it touches.

**Ways in.** Every view starts from one of these:
- **Search.** Type-ahead over labels, synonyms, identifiers and definitions, ranked by match quality and by how central the term is, with filters for kind, namespace, module, deprecation and validation state.
- **The map.** An overview of the whole ontology as nested clusters (treemap or circle packing) with counts and colours by namespace or state. Zooming opens a cluster into its sub-clusters and finally its terms. This is semantic zoom: each level shows labels it can afford, never a hairball.
- **Perspectives and visualisations.** What is looked at, the vocabulary, the hierarchy, the links or the rules, is chosen apart from how it is drawn, as a VOWL diagram, a UML diagram after the OMG Ontology Definition Metamodel, a map or an outline; every perspective can be drawn every way (change 059).
- **The tree.** The class or concept hierarchy, with the links (properties) in a part of their own so that no link stands among the classes (change 056), as an outline that loads lazily, with child counts, multiple parents shown as a marked second place, and virtual scrolling for parents with tens of thousands of children, grouped alphabetically or by cluster beyond a threshold.

**Reading a term.** The focus view puts one term at the centre and its relations around it:
- parents above;
- children below;
- outgoing relations on the right;
- incoming relations on the left.

Relations are grouped by kind, and any group larger than about ten opens into sub-groups by the rule that fits its members (cluster, namespace, initial letter, value range), at most three levels down. Each group is labelled in plain words with its count. Clicking any term makes it the focus, with a breadcrumb trail and history. The detail panel beside the view shows the term's labels and definition, its axioms rendered in Manchester syntax, the shapes that constrain it, its validation results, its provenance, and, for Pronto records, the practice, test, route and measure views below.

**Specialised views.**
- **Practices.** A practice with its discipline, typed test (rendered in words, with its expression), route, answer type, quality rules and the measures that prove it.
- **Measures.** A measure with its route, unit, quality rules and the practices it proves.
- **Taxonomy.** SKOS concept schemes, broader and narrower concepts, alternative labels by language, and Pronto's synonyms.
- **Rules.** Each SHACL shape with its targets and constraints in plain words, and the terms it currently refuses; OWL axioms by term; Pronto's typed tests.
- **Provenance.** For any term or record, where it came from (file, library, version, digest), each revision with its author and reason, approvals of mappings, and deprecations with their successors, as a timeline.
- **Mappings.** The user's ontology and Pronto's side by side, with proposed, approved and rejected mappings between them, for the review step of spec 019.
- **Compare.** Two versions of one source, showing terms added, removed and changed, with breaking changes marked by the same rule Pronto uses for library versions.

**Budgets.** These are measured on fixed benchmark ontologies in continuous integration, and a regression fails the build.

| Measure | Budget |
|---|---|
| Opening an indexed source | within 2 seconds at 10 million statements |
| Any navigation step, server side | 100 milliseconds, 95th percentile |
| Search response | 200 milliseconds, 95th percentile |
| Map frame rate while panning | 60 frames a second, with up to 50,000 drawn points |
| Building a first index | within 10 minutes for 10 million statements on a typical laptop |
| Server memory | within 2 GB at 10 million statements |

The benchmark ontologies are large openly licensed ones:
- the Gene Ontology, with tens of thousands of classes;
- the NCBI organismal taxonomy as OWL, with about two and a half million classes;
- a generated Pronto framework of a million statements (from Pronto's conformance kit);
- Pronto's own vocabulary and libraries.

## Editing graphically

All of these are available from the canvas and from forms, and each has a keyboard path:
- create a class, property, individual, concept, practice, test or measure;
- drag to re-parent in the tree or on the canvas;
- draw a relation between two terms;
- add a synonym or label;
- write a shape from a form of constraints;
- propose, approve or reject a mapping;
- deprecate a term, naming its successor.

Every edit shows its check result before it is saved. A refused edit says why, in Pronto's words for Pronto records, and nothing changes. Large changes are staged as a changeset that can be reviewed as a diff, then applied as one revision.

## Staying in step with Pronto

- **Pinning the contract.** ProntoView names one Pronto viewer contract version and its digest in a lock file. It builds its forms, its checks of what the authoring interface accepts, and its views of Pronto records from that contract: the operation table, the schemas, the vocabulary and the shapes. It has no hand-written copy of them.
- **Updating.** A scheduled job in ProntoView's repository reads Pronto's releases daily. When a new contract appears, the job opens a pull request that updates the lock and runs Pronto's conformance kit against ProntoView. A passing update is released, with a target of within seven days of Pronto's release. A contract with a new major version is supported in a minor release of ProntoView if it can be; otherwise ProntoView shows those records read-only and says why, as Pronto spec 023 V2-04 requires.
- **Parity.** A test fails ProntoView's build when the contract's operation table has an operation ProntoView offers no way to perform. This is what "always in step" means in practice: Pronto cannot add an operation that ProntoView silently lacks.
- **Pronto stays independent.** Pronto's own build never runs ProntoView. Pronto keeps a command for every operation, so nothing depends on the viewer.

## Relationship to the hub and the paid service

ProntoView is free and open source. Through the hub's API, with the person's sign-in, it can search and open:
- the authoritative libraries, which it shows as a preview unless the person has a plan (Pronto spec 016 A-07);
- community packs, which it shows in full.

It holds no entitlement logic: the hub sends only what the person may see. Viewing and editing a user's own ontologies happens in the user's own environment, with ProntoView running locally (the owner's ruling, 5 December 2026). The only hosted ProntoView is on the Pronto site itself, at dromologue.ai/pronto: a read-only build served by the hub from its own origin, showing only hub content through the hub's service layer, so the plan and preview rules apply there exactly as elsewhere (Pronto spec 023 V2-08). Its pages are the one place the hub allows scripts, from its own origin only. The hub's pages link to the hosted view for browsing, and to the local ProntoView for working on one's own ontology.

## Licence and governance

**Licence.** Apache 2.0, the same as Pronto (the owner's decision, 5 December 2026). It gives users and contributors a patent grant, it allows use inside companies without friction, and the paid value sits in the hub's content, not in the viewer. A copyleft licence such as AGPL would stop others offering ProntoView as a hosted service without sharing their changes. It would also deter the enterprise adoption that brings users to the paid libraries. The licence choice is the owner's.

**Names.** "ProntoView" and "Pronto" are names the owner keeps. A short trademark policy lets forks use the code but not the names. Counsel should check both names for conflicts before launch, alongside the legal review already open in Pronto.

**Contributions.** Contributions are accepted under the Developer Certificate of Origin (a signed-off line on each commit) rather than a contributor licence agreement. It is lighter for contributors, and it is enough under Apache 2.0.

## Accessibility and security

**Accessibility.** WCAG 2.2 level AA, using the text twins described above. ProntoView uses the owner's website's design tokens (Pronto spec 022 W-09) when it is linked from the hub, and offers a high-contrast setting.

**Security.**
- The server listens on the loopback address only and needs a per-session token.
- State-changing requests check the `Origin` header and a form token.
- No source text is ever rendered as markup.
- Remote sources are read with the person's credentials from the environment or a secret store, never stored by ProntoView.

## First release, in order

1. The server and index over files, with search, the tree, the focus view and the detail panel, reading Pronto's contract. Read-only.
2. Pronto records: the practice, measure, taxonomy, rules and provenance views, and editing through the authoring interface, passing Pronto's conformance kit.
3. The map and the scale budgets met on the benchmark ontologies.
4. Editing of general ontologies through RDF Patch, with history, undo, compare and changesets.
5. The mappings view for spec 019's review, multiple open sources, and remote sources (SPARQL, TrustGraph, the hub).
6. Parity with Pronto's built-in pages. Pronto then retires those pages (Pronto spec 023 V2-06).
7. The read-only hosted build on the Pronto site (Pronto spec 023 V2-08).

## Decided

- Licence: Apache 2.0.
- Repository: `prontoview` under the owner's GitHub account, created on 5 December 2026. It starts private and becomes public with the first release.
- Hosting: local in each user's environment; the only hosted viewer is read-only on the Pronto site.
