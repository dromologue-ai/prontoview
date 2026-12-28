# Feature specification: views, layout and the look

**Folder**: `specs/005-views-and-layout/` | **Status**: Active | **Changes**: 003, 004, 011, 012, 014, 016, 023, 025, 049, 051, 052, 066, 069, 076, 082, 093

The **page** is ProntoView's browser client. It never draws the whole graph: every view starts from one term, the
**focus**, or one level of the hierarchy, and opens outward on request. It offers four views of every source: the
**picture** (the focus with its relations drawn round it), the **table** (every term with its definition and synonyms),
the **map** (one level of the hierarchy as tiles sized by what lies under them) and the **text twin** (the picture as an
accessible list). This area holds how those views look and behave.

## User scenarios and testing

### User story 1: find a term and read what is around it (priority P1)

A person types into search, opens a term, and reads its parents, children and relations in the picture or, with a
screen reader, in the text twin.

**Independent test**: in a real browser, search with the keyboard, open a term, compare the picture with the twin,
open the tree with the arrow keys.

**Acceptance scenarios**:

1. **Given** the page, **when** a person types and presses the arrow keys and Enter, **then** the combobox moves through
   matches and opens one, and its state is exposed to assistive technology.
2. **Given** a focused term, **when** the twin is shown, **then** it lists exactly the picture's nodes by side.
3. **Given** ten parents and eleven children with long labels, **when** they are drawn, **then** no two labels overlap.

### User story 2: arrange the picture by hand (priority P2)

**Acceptance scenarios**:

1. **Given** the picture, **when** a term is dragged or moved with Alt and an arrow, **then** it stays where it is put,
   nothing overlaps, a drag does not open it, and Reset layout puts it back.

### User story 3: see a whole source at a glance (priority P2)

**Acceptance scenarios**:

1. **Given** a source, **when** the map is opened, **then** each tile is sized by the terms under it, terms outside
   every hierarchy are counted by namespace, a tile opens into its level with a trail back, and every tile is in the
   map's twin.
2. **Given** 50,000 tiles, **when** the map is panned, **then** the frame rate is measured and reported.

### User story 4: read a vocabulary as a table (priority P2)

**Acceptance scenarios**:

1. **Given** a vocabulary, **when** it is opened, **then** it opens as a table of terms, definitions and synonyms in label
   order, filterable, and a name opens the term in the picture.
2. **Given** a vocabulary whose broader and narrower links cover half its concepts, **then** it is a taxonomy and opens as
   the picture of its tree.

### User story 5: a page anyone can read (priority P1)

**Acceptance scenarios**:

1. **Given** any text and ground pair, normal or high contrast, **when** its ratio is computed, **then** it meets WCAG
   2.2 AA; a planted failing pair is caught.
2. **Given** a machine set to dark, **when** the page opens, **then** it is dark, and every visible piece of text on every
   view, in the menu and in the Build your own panel meets WCAG 2.2 AA against the ground it sits on, with high contrast
   on or off; a planted heading too dark for its ground is named (change 069).
3. **Given** the person chooses Light or Dark in the menu, **when** the page is opened again in that browser, **then** it
   keeps the choice, and choosing Device hands the theme back to the machine (change 069).
4. **Given** the dark theme, **when** a perspective is drawn as a diagram, **then** the diagram keeps its light sheet and
   the notation's own colours (change 069).

### User story 6: see the taxonomy of any source (priority P1)

Every source is shown as a taxonomy of its terms, its concepts and its classes (change 049).

**Acceptance scenarios**:

1. **Given** a source with SKOS concepts and classes placed in them, **when** the Taxonomy view is opened, **then** it lists
   each concept with its broader concepts, its schemes and the classes in it, directly or through a superclass, and the
   classes in no concept; the tree reads scheme, concept and class as one hierarchy, saying which each is.
2. **Given** a class, **when** it is opened, **then** its panel says which concepts it falls into, and through which
   superclass.
3. **Given** a source with no concepts, **when** the Taxonomy view is opened, **then** it lists the source's distinct
   terms, each under its broader term, and in a file of one's own each can be described and given synonyms.

### User story 7: mark a source as one's own (priority P2)

A person colours terms, tags them and writes notes on them, and the picture keeps the terms they moved, without changing
the source (change 053).

**Acceptance scenarios**:

1. **Given** an open source, **when** the person gives a term a colour, tags and a note, **then** the term's panel says
   them in words, the picture and its text twin show the colour and say it, the tags are listed with their counts beside
   the hierarchy, and the annotations are kept in a JSON file beside the source while the source itself is unchanged.
2. **Given** a term that has annotations, **when** it leaves the source, **then** its annotations are kept and listed as being on a
   term no longer in the source, until the person forgets them.
3. **Given** a picture in which the person moved terms, **when** the page opens again at that term, **then** the moved
   terms are where they were left; Reset layout forgets them.
4. **Given** a read-only or published view, or a draft, **when** the person annotates a term, **then** the annotations are kept in
   their browser, and can be downloaded as the same file.

### User story 8: read an ontology in a standard notation (priority P1)

A person reads the classes of an ontology as one hierarchy, with its links listed apart, and sees each term drawn in the
VOWL 2 notation, the open Visual Notation for OWL Ontologies, so a picture reads the same as in other VOWL tools
(change 056).

**Acceptance scenarios**:

1. **Given** an ontology with classes, links and a hierarchy of each, **when** it is opened, **then** the hierarchy lists
   only classes and concepts, every class among them, and a Links part lists every link with its sub-links and the
   classes it connects.
2. **Given** a class, **when** it is the focus, **then** the picture joins it to each class it links to by a line that
   carries the link's label, out of it on the right and into it on the left, and draws each term in the colour and shape
   VOWL gives its kind; the text twin says the same in words.
3. **Given** a link, **when** it is the focus, **then** its domain is drawn on the left and its range on the right, with
   Thing, or a literal for a data link, where none is named.

### User story 9: choose what to look at apart from how it is drawn (priority P1)

A person chooses a perspective, what they look at: the vocabulary, the hierarchy, the links or the rules. Apart from it
they choose a visualisation, how it is drawn: a VOWL diagram, a UML class diagram after the OMG Ontology Definition
Metamodel, a map or an outline. Every perspective can be drawn every way, and the page shows one of each at a time, so
the hierarchy, the links, the concepts and the notes are no longer all on the screen at once (change 060).

**Acceptance scenarios**:

1. **Given** an ontology, **when** the person picks a perspective and a visualisation, **then** only that perspective is
   drawn, in that way, and the address and the person's annotations file keep both.
2. **Given** the hierarchy as a VOWL diagram, **when** classes are equivalent, made by union, intersection or complement,
   or disjoint, **then** they are drawn as VOWL draws them: a double circle named with its equivalents, a circle marked
   with the set operator joined to its members, and a "Disjoint with" line.
3. **Given** the links as a VOWL diagram, **when** a link has an inverse, characteristics or OWL restrictions, **then** one
   line carries both names, the characteristics and the quantifier, and the cardinality beside the name it belongs to,
   with an arrowhead at each end the line is read towards.
4. **Given** any perspective drawn in UML, **then** each class is a box with its ODM stereotype and its data links as
   attributes, each object link an association with its role and multiplicity, each subclass a generalisation.
5. **Given** a diagram, **when** the person asks for it as text, **then** every term, line and attribute is said in words,
   and every term can be reached and opened from the keyboard.
6. **Given** a large ontology, **when** a diagram is drawn, **then** a parent's children are folded away under a + sign
   on the parent, save the parents on the way from the top to the focus; + shows them and − folds them away again, in the
   picture and in its text alike, and the first view is drawn at a size its names can be read (change 062).
7. **Given** a diagram, **when** the person presses + or − beside Fit, **then** the picture is enlarged or shrunk by half
   again, centred on the term they last chose (change 062).

### Edge cases

- No WebGL: the picture and the map fall back to a 2D canvas.
- A window too small for every label: crowded labels are cut, with the full text in the title and the twin.
- A document or other item whose `dcterms:subject` names a concept: it is not placed in the taxonomy, since only a class is.
- A link that names no domain or range: listed with "any thing" in words, drawn to Thing (or a literal, for a data link's range), as VOWL draws it.
- A link whose first type is a characteristic, such as `owl:FunctionalProperty`: still listed as a link, and drawn as a data link when it is also an `owl:DatatypeProperty`.
- A term that is in no perspective, such as an item of data or an instance in an ontology file: the diagram draws it alone, and the data layer keeps its own picture round the focus.
- A cardinality restriction that names no class: it belongs to the line to the link's range, whatever order the restrictions are read in.
- Thing, a literal or a datatype at the end of several links: drawn again for each link, as VOWL draws them, so lines do not cross the picture to reach one shape.
- A file named like a personal file that holds something else: it is refused and never written over.
- A personal file written by a later ProntoView: it is read for what this version understands and never written.
- Labels that read the same once split into words and case folded (`BookingLine`, `booking_line`): one inferred term. A
  plural is not folded: `Booking` and `Bookings` are two terms.

## Requirements

- P-01: Search is a combobox: typing lists matches, the arrow keys move through them and Enter opens one, and the list's state is exposed to assistive technology.
- P-02: The hierarchy is a tree that loads a page of children at a time and is navigated with the arrow keys, Enter and Space.
- P-03: The focus view is drawn with WebGL, or a 2D canvas where WebGL is unavailable. Every node is a button laid over the drawing. The layout is radial: the focus at the centre and every other term evenly round it, parents from the top, outgoing relations to the right, children below and incoming relations to the left, in one ring or two. No two labels overlap: labels that would touch push each other apart, and where the picture is too small a crowded label is cut shorter, with its full text in its title and in the twin (changed by changes 011 and 012).
- P-04: The text twin lists exactly the nodes of the picture, by side, and either can be shown; the two are built from one list.
- P-05: The detail panel shows the term's statements, shapes and provenance, and every named value opens that term.
- P-07: A high-contrast setting is offered, in the light theme and the dark (changed by change 069).
- P-08 (added by change 012): A person can move any term in the picture by dragging it, or by pressing Alt with an arrow key; the moved term stays where it is put, the others make room so nothing overlaps, a drag never opens the term, and Reset layout puts every term back.
- P-09 (added by change 012, changed by changes 014, 023 and 069): In its light theme the page wears the Dromopronto site's look: a white workspace with thin warm-grey lines, the site's burnt orange (#c2410c) for the masthead, the one action and what is selected, plum (#4a2660) for labels and rules, IBM Plex Sans for headings, reading text and controls, and IBM Plex Mono for identifiers. Every text and ground pair, in the light theme and the dark and in high contrast, meets WCAG 2.2 AA. The three typefaces ship with ProntoView under the SIL Open Font Licence, so the page looks the same on every machine and loads nothing from elsewhere. A host that serves the web build must allow `font-src 'self'` and serve `.woff2` files.
- P-10 (added by change 069): The page has a light theme and a dark theme. It follows the theme the device asks for until the person chooses Device, Light or Dark in the actions menu, from a group of three buttons that a keyboard reaches and that says which is chosen. The choice is kept in that browser alone, holds when the page is opened again, and applies alike to the local page, the read-only web build and a published view; a kept value the page did not write is ignored and the device's theme stands. Choosing a theme leaves the menu open, as high contrast does.
- P-11 (added by change 069): Every colour of the page's surfaces is a token with a light value and a dark value, so no surface keeps a light colour in the dark theme. In the dark theme every text and ground pair, normal and in high contrast, meets WCAG 2.2 AA, and the focus ring meets 3:1 against the ground. The light values are those of P-09, unchanged. The diagrams of the perspectives keep their light sheet in both themes, with the colours VOWL 2 and UML give them, as do the zoom buttons drawn on that sheet; the heat map's shades keep their values, with their numbers in dark ink.
- V-02 (changed by change 093): The page names the source at the start of its bar, above everything else, and one press on **About** shows its kind, title and description; the source picker groups ontologies and vocabularies apart.
- V-03: Four views are offered for every source: the picture, a table, the map and the picture as text. A vocabulary opens as the table, an ontology as the picture.
- V-04: The table lists every named term in label order, a page at a time, with its definition and its synonyms, and can be filtered; a name opens the term in the picture. Hosts answer it through the read-only `api/search` path with `table=1`, so a host needs no new path.
- V-13 (added by change 016): A vocabulary with at least two broader or narrower links covering at least half its concepts is a taxonomy, shown first as the picture of its tree; `create_file`, `prontoview new` and the page make a taxonomy as a concept scheme. The detail panel of an editable term offers Add a narrower term (a vocabulary or taxonomy) or Add a subclass (a class), prefilled with the term.
- V-18 (added by change 039): Every view has an address. The source, the layer, the view, the focus, the class and the words of the table, the question and the source compared with are written after `#` in the page's address, so a person can bookmark it, reload it or send it, and it opens that view. A source is named by its name alone, on a published site as on a laptop. With no address the first view is the source's first start point (spec 013 Q-08), or its usual starting term, unless the person has opened a term while the source was opening (changed by change 046). An answer for a focus asked earlier never replaces one asked later, and the detail panel says it is busy (`aria-busy`) from the moment a focus is asked until the last one asked is shown (changed by change 048). Opening the Create panel counts as a focus asked, so a focus answered after it does not replace it (changed by change 054). Opening a source also counts: the detail panel is busy from the moment a source starts opening until its first focus is shown, since until then it shows the source before (changed by change 061). The diagram likewise says it is busy (`aria-busy`) from the moment a diagram is asked until the last one asked is drawn, so nothing acts on shapes about to be replaced (changed by change 061).
- V-19 (added by change 039): Back and forward move through what a person looked at: a new focus, view, layer, class table or question adds a step, and refining the same view, such as typing in the table's filter, replaces the step.
- V-20 (added by change 039): The page writes only the part of its address after `#`, which a browser never sends to a server, and never writes the session token into it.
- V-21 (added by change 042): A crowded relation (more than ten members) whose members belong to two or more classes opens by class first, largest first, with one group for the members of no class; a class of more than ten members opens into ranges of labels as before. A crowded relation of one class is split by ranges of labels only. Hosts answer it through `api/groups` with `class=`.
- V-22 (added by change 043): A term's pictures (`foaf:depiction`, `foaf:img`, `schema:image`) and documents (`foaf:page`, `schema:subjectOf`, `dcat:downloadURL`) are listed in its detail panel. A picture beside the source is shown with its name as its text alternative; a document beside it is offered to open; an address on the web is only a link, opened by the person and never fetched by ProntoView; one that is missing, outside the source's folders or of a kind ProntoView does not show is named and not shown.
- V-23 (added by change 043): ProntoView reads a linked file only when a term of the source names it, it lies in a folder the source or its ontology is read from, it is a picture or document of a kind listed in `readings.py`, and it is no larger than 8 MB. Anything else is refused: a file no term names is not found, and one on the web or outside those folders is refused.
- V-24 (added by change 043): Publishing copies each picture and document beside a source into the site, up to 64 MB in all, and names it by its place in the site, so no folder of the publisher's computer reaches the site.
- M-01: The map shows one level of the hierarchy as tiles, each sized by the number of terms under it (a term with several parents counted under each; a cycle cut where it closes), and counts by namespace the terms outside every hierarchy.
- M-02: Opening a tile shows the level inside it, with a trail back to the whole source and a way to focus on the opened term.
- M-03: Tiles are drawn with WebGL; panning and zooming change only the view transform. A label is drawn only where it fits; every tile is listed in the map's text twin.
- M-04: The map draws up to 50,000 tiles at one level.
- B-03: The map's frame rate with 50,000 tiles is measured in a browser on every run of the page tests.

- V-28 (added by change 049): The hierarchy follows, beside the broader, narrower, subclass and sub-property links, `skos:topConceptOf` and `skos:hasTopConcept` (scheme over concept), `skos:member` (collection over member), `arc:inGroup` (concept over class) and `dcterms:subject` where its subject is a class (concept over class). The tree says in words whether each entry is a scheme, a concept, a collection or a class.
- V-29 (added by change 049): The Taxonomy view, answered at `api/taxonomy` by the local server, the read-only web build and the page for drafts and published sites alike, lists a source's concepts, a page of 200 at a time, each with its broader concepts, its schemes and the classes that fall into it directly or through a superclass; and the topmost classes that fall into no concept, with counts of schemes, concepts, classes and placed classes.
- V-30 (added by change 049): The detail panel of a class lists the concepts it falls into, naming the superclass through which it falls into each it inherits; that of a concept lists the classes in it.
- V-31 (added by change 049, changed by change 051): A source that declares no concept is given a taxonomy inferred from the named terms of its ontology layer: one term for each set of labels that read the same once split into words and case folded, named by its first use (a class, then a concept) and placed under the broader term of that use. In a file of one's own or a draft, each term can be described and given synonyms, written as its `skos:definition` and `skos:altLabel` in one checked, undoable change that touches nothing else.
- V-32 (added by change 051): A link (an `owl:ObjectProperty`, `owl:DatatypeProperty` or `rdf:Property`) is never a term of the taxonomy and is never merged with a class or concept whose label reads the same. It is shown with the classes it connects: out of the class its `rdfs:domain` names, to the class its `rdfs:range` names, and into that class from the first; in the inferred terms, the classes of each concept and the classes in no concept. A link that names neither a domain nor a range is listed apart as connecting no class.
- V-33 (added by change 052): A large taxonomy is browsed by letter and by words. The taxonomy counts its concepts, or its inferred terms, under the initial each is filed by (the first letter without accents, in capitals, else #); a chosen letter, or words, keep only the concepts, terms and lone classes that match. A taxonomy larger than one page opens at its first letter, and without a chosen letter its rows are filed under a heading for each letter.
- V-34 (added by change 052, changed by change 066): The list of sources names the ontology families there are to view, each source once: each ontology, taxonomy and vocabulary, followed by the data mapped onto it, with no group by kind and none of a source's parts; a person's drafts are listed apart. Which part of a source is shown is chosen below the list: the Vocabulary perspective's outline is its taxonomy, and the table of an ontology's terms has a filter that keeps every term, only its classes (`owl:Class` and `rdfs:Class` alike) or only its concepts.
- V-35 (added by change 052): In a file of one's own or a draft, a link is named where it is shown, in the taxonomy beside its classes and in its own detail panel: its `rdfs:label` is replaced in one checked, undoable change that touches nothing else of it.
- V-36 (added by change 053): A person may give any term a colour, tags and a note. They are kept in a JSON file beside the source (`clinic.ttl` has `clinic.prontoview.json`), keyed by the term's IRI, and never in the source; a personal file is never read as a source, even in a folder opened as one. The term's panel says the annotations in words, the picture marks the term in its colour and the text twin says the colour and the tags, and the tags are listed with how many terms carry each. Wherever the page names a term's colour, tags and note together it calls them the person's annotations, never marks (changed by change 063).
- V-37 (added by change 053): The personal file is versioned. Annotations on a term that has left the source are kept and listed as absent until the person forgets them; a damaged annotation drops only itself; keys this version does not know are kept when the file is written; a file of a later version is read and never written.
- V-38 (added by change 053): An annotation that cannot be kept is refused with the reason, and nothing is written: a colour that is not `#` and six hexadecimal digits, more than 20 tags, a tag over 40 characters, a note over 4,000 characters, a control character, an unknown annotation, or a file of that name that is not a personal file. A note is text and never markup. Only the local server writes the file, through the same token and same-origin checks as every change; a read-only session writes nothing, a host's read-only build has no path for annotations, and there, and for a draft, the annotations are kept in the person's browser and can be downloaded as the same file.
- V-39 (added by change 053): The terms a person moves in the picture are kept, for each focus, as fractions of the picture's width and height, and are where they were left when the page opens at that focus again; Reset layout forgets them. The view a person last chose for a source is kept too, and the source opens in it.
- V-40 (added by change 056): The hierarchy has two parts. The first holds the classes and concepts: each term with children and no parent that is not a link, the largest first, then every class in no hierarchy, so every class is shown; a link is never in it. The second, Links, holds each link (a term typed as any kind of property: `owl:ObjectProperty`, `owl:DatatypeProperty`, `owl:AnnotationProperty`, `rdf:Property` or a property characteristic) with no super-property, in label order, with its sub-links beneath it, and says the classes it connects in words ("Order to Customer"; "any thing" where no domain or range is named, "a literal" for a data link's range). `api/roots` takes `section=links`; any other section is refused. A draft and a published site answer the same.
- V-41 (added by change 056): Every term the picture and the tree draw is named by its VOWL 2 element and drawn in the notation's colour and shape: a class (`owl:Class`) light blue and round; a class that is only an `rdfs:Class` lilac; a class the source names but does not describe, external, dark blue with white text; `owl:Thing` white with a dashed border; a deprecated term grey; a datatype yellow and square, `rdfs:Literal` the same with a dashed border; an object link light blue and square, a data link green, an `rdf:Property` lilac. A link is a data link when any of its types is `owl:DatatypeProperty`, whatever its first type. The element is also said in words, in the tree, the text twin and each picture button's name, so colour is never the only sign. A term VOWL has no element for keeps the page's own look.
- V-42 (added by change 056; since change 060 it holds for the picture of the data layer, the ontology being drawn by V-44 to V-49): The picture of a class draws each of its links as VOWL draws a property: a line from the class to the class at the link's other end, out of it on the right and into it on the left, carrying the link's label half way along it, with Thing, or a literal for a data link, where no class is named; up to 40 links, then a note of how many more. The picture of a link draws its domain on the left and its range on the right. A line to a parent or a child is dashed, as VOWL draws "Subclass of". The statements that make a link (`rdfs:domain`, `rdfs:range`) and the type of a term with an element are not drawn again as relations. The labels of links are labels like any other: none overlaps another, and the text twin lists each, before the class it joins.

- V-44 (added by change 060): Perspectives and visualisations are chosen apart. The perspectives are the concepts (V-61, change 094), the vocabulary, the hierarchy, the links and the rules; the visualisations are the VOWL diagram, the UML diagram, the map and the outline; every perspective can be shown every way, one of each at a time. The table, the questions and the comparison are tools beside them. All of them are in the bar's **View** panel, whose button names the perspective and the visualisation in sight (change 093). The data layer has no perspectives and keeps its picture, map, outline, text and table. The address carries the perspective (`perspective=`, none for the hierarchy), and an address from before (`view=taxonomy`, `view=rules`, `view=text`) opens where it did. The personal file keeps the perspective (`layout.perspective`) beside the view; anything else is refused.
- V-45 (added by change 060): `api/diagram?perspective=&iri=&limit=` gives one perspective as a graph of nodes and edges, the same for every visualisation: the vocabulary holds concept schemes, concepts, collections and the classes in each concept (`arc:inGroup`, `dcterms:subject`); the hierarchy holds classes, `rdfs:subClassOf`, `owl:equivalentClass`, union, intersection and complement, `owl:disjointWith`, `owl:AllDisjointClasses` and any hierarchy a vocabulary declaration names; the links hold each link from its domain to its range with its characteristics, inverse and the quantifiers and cardinalities OWL restrictions give it; the rules hold each SHACL shape, the classes it targets and each property rule with its counts. Nothing of one perspective is drawn in another. A focus is drawn first and its neighbours breadth first up to `limit` nodes (80, at most 300), saying when the graph is cut; an unknown perspective or term is refused. A draft and a published site answer the same.
- V-46 (added by change 060): The VOWL diagram draws VOWL 2 in full: classes as circles in the colours of V-41, an equivalent class as one double circle with its equivalents in brackets, a class made by union, intersection or complement marked with the operator's sign and joined by dashed lines to its members, "Subclass of" as a dashed line with an open arrowhead, "Disjoint with" as a line with no arrowhead, each link as a line with its label half way and a filled arrowhead at its range, a link and its inverse as one line with both names and an arrowhead at each end, characteristics and quantifiers under the name and the cardinality beside it, and Thing, a literal and each datatype drawn again for each link that ends at them. Concepts, schemes and shapes, which VOWL does not draw, have shapes of their own. No two shapes or labels overlap; shapes can be dragged or moved with Alt and an arrow, stay where they were put after a reload, and Reset lays the diagram out again.
- V-47 (added by change 060): The UML diagram follows the profile for OWL of the OMG Ontology Definition Metamodel 1.1: each class a box with its stereotype (`«owlClass»`, `«rdfsClass»`, `«unionClass»`, `«intersectionClass»`, `«complementClass»`, and for terms ODM has no stereotype for, `«skosConcept»`, `«skosConceptScheme»`, `«nodeShape»`), its equivalents as `{equivalentClass …}` and its data links as attributes (`title : string [1]`); each object link an association with an open arrowhead, its role names and multiplicities; each subclass a generalisation with a hollow triangle; disjointness and the vocabulary's and rules' relations as dashed dependencies named by stereotype.
- V-48 (added by change 060): The map and the outline follow the perspective. The map of the hierarchy and the vocabulary shows the tops of that perspective, each sized by the distinct terms under it in that perspective alone; of the links, each class sized by the links that start from it; of the rules, each targeted class sized by its property rules. The outline of the hierarchy is the tree of classes, of the links the tree of links, of the vocabulary the taxonomy, of the rules the list of shapes; `api/roots` and `api/children` take `section=hierarchy`, `vocabulary` or `links`.
- V-49 (added by change 060): Every diagram has a text twin that lists every term, line and attribute it draws, in words that say the notation's meaning (subclass, disjoint, inverse, cardinality, stereotype) and the person's own annotations; every term and named line in the picture is a button reachable by keyboard; a key explains the notation; the diagram says how many terms and lines it shows and whether it was cut. Drawn again, the diagram and its words leave the keyboard on the term it was on (change 098).
- V-50 (added by change 062): A diagram is drawn a level at a time. In the hierarchy and the vocabulary (the concepts start unfolded, V-61) a parent's children are folded away under a + sign on the parent, save the parents on the way from the top to the focus, which start open; in the links and the rules a term's + shows the terms joined to it that are not yet in sight, unfolding outward from the focus or from the two ends of a focused link. + shows them and − folds them away; a term joined only to folded terms is folded with them; each sign is a button reachable by keyboard and named in words, the text twin has the same buttons and says how many terms are folded away, and Unfold all draws every term. The hierarchy and the vocabulary are laid out as trees from the top down, a wide family wrapped onto further rows that leave a gap under the parent for the trunk of its lines; the links and the rules go round the term they unfold from in rings, each label just inside the term its line reaches. A VOWL class's name is broken over up to three lines inside its circle. The first view shows the whole diagram when its names can be read at that size, and otherwise the part round the focus and its children at life size. Zoom in and Zoom out, and the + and − keys on the diagram, enlarge or shrink the view by half again, centred on the term last pointed at or reached by keyboard, else the focus. The mouse wheel scrolls the picture and zooms only with Ctrl or Cmd held (V-59, changed by change 093; it zoomed at every notch).
- V-51 (added by change 064): The zoom buttons sit on the top right corner of the picture itself, large enough to find and press, as a map's do. **Fit** stands with them (change 093). The first view of a source starts on a term of its own: a top it only borrows from another ontology is passed over for the first of its children that is the source's own. Where the focus is joined to nothing in the links or the rules, the busiest term opens in its place, so the picture is never only the focus. A term joined to nothing at all is packed with the trees, the tree that holds the focus first, in rows about as wide as the whole is tall.
- V-52 (added by change 076, a fix): The page's own reading, which answers a published view and a draft, starts the hierarchy's map and outline from the same tops as the server's: a parent the source only names, such as PROV's Entity above the source's own classes, is a top when anything in that perspective hangs beneath it, so a source whose classes sit under borrowed classes shows each of those clusters, not only the few classes that have no parent at all.
- V-53 (added by change 082, a fix; changed by change 093): At every size of window the view and the details end at the foot of the window and scroll inside themselves, so the first drawing's focus is in the window. The page itself scrolls only where the window is shorter than 340 pixels, as when it is enlarged to 400 per cent. Until change 093 the view had a least height, and on a narrow window or in the data layer the page scrolled.
- V-54 (added by change 082, a fix; changed by change 093): "Start points and tags" is at the foot of the bar's View panel, which opens over the page. Opening it moves neither the bar nor the view below; Escape, a click elsewhere or a choice closes it.
- V-58 (added by change 093): The view has the window. One bar stands above it, holding the source picker, the search and four buttons: **About** (what the source is, what waits for review, the copy from GitHub, and what is said of the data), **View** (the layers, perspectives, visualisations and tools, and what arranges the picture), **Details** (V-60) and **Menu** (everything else). What the buttons open lies over the view and moves nothing; one is open at a time, and Escape closes it and returns the focus to its button. On a window of 1440 by 800 pixels the drawing has at least 93 per cent of the window, on 1024 by 700 at least 92, and on a phone's 390 by 844, where the bar has two rows, at least 88. Something behind a button that waits for the person is said on the button: how many proposals there are to review, or that a draft is not kept.
- V-59 (added by change 093): A drawing larger than the window is scrolled as a page is: the mouse wheel or two fingers on a trackpad move it up, down and sideways, Shift with the wheel moves it sideways, dragging the background moves it, and so do the arrow keys, Page Up and Page Down once the drawing has the keyboard. Scroll bars at its edges show how much is out of sight and which way; they can be dragged or pressed, and are absent when all of it is in sight. Ctrl or Cmd with the wheel, a pinch on a trackpad and two fingers on a touch screen zoom at the pointer. The drawing can never be moved wholly out of sight. The map answers to the same gestures, has zoom buttons and Fit of its own, and is never smaller than its pane.
- V-60 (added by change 093): The details of the term in focus are beside the view only while the person wants them. They are closed when a source opens; choosing a term opens them, and pressing the term in focus does too; once closed with their own button, they stay closed until **Details** is pressed. Beside a diagram, opening or closing them keeps its scale. On a window no wider than 760 pixels they take the lower part of the window, below the view.
- V-61 (added by change 094): The Concepts perspective, the first of the five, shows the concepts of a source on their own: its concept schemes, concepts and collections, with the lines that arrange them (broader, top concept, member, related) and no class. A concept that only says which scheme it is in, with nothing broader, is joined to that scheme by its own line, "in scheme", so none stands loose; a broader concept of another ontology that is named and not described is drawn as a concept. It is drawn every way, in VOWL, UML, map and outline, and starts unfolded, which the Unfold all button says. A class in focus marks the concept it falls into, directly or through a superclass, and the note under the drawing says so in words, or says that it falls into none. A ring of concepts with no top is drawn, entered at its first.
- V-62 (added by change 094): The Concepts outline gathers the concepts by scheme, a page of 200 at a time. A scheme with classes placed in it comes first, under "Headings and areas": each concept, indented under the one above it and said to be under it, with its definition, its other names, any other concept it is under and the classes in it, or "Nothing here yet". Every other scheme is under "Lists of values": each value with the links that lead to it, the class each starts from and how many items use it, and the scheme with the links whose rules allow its values (`sh:in`, `sh:hasValue`). Classes in no concept follow, then the bounded contexts (`so:Context`), each with its meaning, the concepts it serves and the terms it includes. Words find a concept by its label or its other names. It is answered at `api/taxonomy` with `by=scheme`, by the server and the page alike.
- V-63 (added by change 094): With no choice kept or made, an ontology whose classes are placed in concepts opens on the Concepts perspective, and so does a taxonomy; any other ontology opens on the hierarchy. The perspectives are in the order an ontology is built: concepts, vocabulary, hierarchy, links, rules. The View panel says in one line what the chosen one is for. An address that names a view or a focus and no perspective is of the hierarchy, as before. The Vocabulary's outline gives each concept's definition and other names, and each class's definition.
- V-64 (added by change 094): What the ontology skills write is read as they mean it: the colour a class takes with `dmo:archetype` (moment-interval, role, description or thing) is shown as the kit's own archetypes are, and a bounded context (`so:Context`) belongs to the ontology layer, never to the data.

### Key entities

- **View**: one of picture, table, taxonomy, map, text twin, rules (spec 007), each built from one list the server gives. Since change 060, a **perspective** (vocabulary, hierarchy, links, rules) and a **visualisation** (VOWL diagram, UML, map, outline), chosen apart.
- **Diagram**: one perspective as nodes and edges (change 060), built by `src/prontoview/diagram.py` and, for drafts, `diagramOf` in `client/src/local.ts`; drawn by `client/src/diagram.ts`.
- **Element**: the VOWL 2 element a term is drawn as (change 056), named by `src/prontoview/notation.py` and, for drafts, `client/src/local.ts`.
- **Layout**: the positions of the picture's nodes, with any a person has moved, which are kept with their annotations (change 053).
- **Annotation**: a colour, tags or a note a person gives a term for themselves (change 053, named by change 063).
- **Personal file**: a person's own annotations on one source, kept beside it as JSON: `prontoview`, `version`, `source`,
  `elements` (each term's `label`, `colour`, `tags` and `note`, by IRI) and `layout` (`view` and `pinned`).

## Success criteria

- SC-01: no two labels overlap on any tested view, at two window sizes, before and after a drag.
- SC-02: every colour pair meets WCAG 2.2 AA, in the light theme and the dark, checked on every push.
- SC-03: the map's frame rate with 50,000 tiles is measured on every run of the page tests.

## Acceptance

| Requirement | Evidence |
|---|---|
| P-01, P-02, P-04, P-05 | `tests/test_page.py::test_search_picture_twin_and_tree_work_in_a_browser` (a real browser, keyboard only) |
| P-03 | `tests/test_page.py::test_labels_never_overlap_around_a_crowded_focus`, which fails on the build before change 011, and `::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`, on which the build before change 012 shows three overlaps |
| P-07 | `tests/test_look.py::test_high_contrast_stays_dark_on_light`, `::test_high_contrast_stays_light_on_dark`; `tests/test_theme.py::test_high_contrast_holds_in_dark` (every visible text scanned in a browser) |
| P-08 | `tests/test_page.py::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`: a drag lands where it is dropped and does not open the term, Alt and an arrow move it 16 pixels, Reset puts it back |
| P-09 | `tests/test_look.py::test_the_look_is_plum_led_on_white_with_the_sites_orange`, `::test_every_text_and_ground_pair_meets_aa` and `::test_the_check_catches_a_failing_pair` (a planted failing pair) |
| P-10 | `tests/test_theme.py::test_the_theme_is_chosen_in_the_menu_by_keyboard_and_kept` (Light chosen by the keyboard holds across a reload); `::test_device_hands_back_to_the_machine_and_a_stored_value_the_page_never_wrote_is_ignored` (planted: a kept value the page never wrote); `::test_a_light_device_sees_the_look_unchanged_and_may_choose_dark`; `tests/test_look.py::test_the_page_follows_the_device_unless_a_theme_is_chosen` |
| P-11 | `tests/test_look.py::test_every_colour_token_has_a_light_and_a_dark_value_and_the_light_look_is_unchanged`, `::test_every_text_and_ground_pair_meets_aa_in_dark`, `::test_no_colour_is_written_outside_the_tokens_but_on_the_diagrams_sheet` and `::test_the_dark_checks_catch_a_failing_pair_and_a_stray_colour` (planted: the light plum on the dark ground, and a panel with a white of its own); `tests/test_theme.py::test_the_page_follows_a_dark_device_and_every_text_meets_aa` (every visible text on every view, the menu and the guide, in a browser), `::test_the_scan_names_a_planted_dark_on_dark_heading` and `::test_the_diagrams_keep_their_light_sheet_in_dark` |
| V-02, V-03 | `tests/test_page.py::test_a_vocabulary_is_made_in_the_page_and_filled_from_its_table`; `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects` for a host's vocabulary |
| V-04 | `tests/test_sources.py::test_the_table_lists_terms_in_order_with_definitions_and_synonyms` and `::test_a_host_is_answered_with_the_table_and_its_own_words_and_a_link_home` |
| V-13 | `tests/test_sources.py::test_a_vocabulary_arranged_from_broad_to_narrow_is_a_taxonomy` (one broader link stays a vocabulary); `tests/test_drafts.py::test_a_visitor_creates_edits_keeps_and_downloads_drafts_and_the_host_receives_no_write` |
| V-18, V-19, V-20 | `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the first view's address names its source and first start point and no token; a question's address opens it; going back returns to the last question) and `::test_a_term_opened_while_a_source_opens_keeps_the_focus` (a planted slow opening) and `::test_a_focus_answered_late_does_not_draw_over_a_later_one` and `::test_a_focus_answered_late_does_not_draw_over_the_create_panel` (a planted slow answer); `tests/test_personal.py::test_a_person_marks_terms_in_the_page` (a planted slow diagram is busy until drawn); `tests/test_extensions.py::test_the_page_offers_every_new_reading` (a source opened slowly by its address is busy until its term is shown) |
| V-21 | `tests/test_readings.py::test_a_crowded_relation_of_several_classes_is_grouped_by_class_first` (a relation of one class is still split by label); `tests/test_extensions.py::test_the_page_offers_every_new_reading` |
| V-22 | `tests/test_readings.py::test_a_term_lists_its_pictures_and_documents_and_where_each_can_be_read` (a missing picture and one outside the folder are not shown); `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the picture shown, the document opened, the web address only a link) |
| V-23 | `tests/test_readings.py::test_a_file_beside_the_source_is_read_and_nothing_else_is` (a file no term names, one outside the folder, one on the web and one missing, each refused) and `::test_a_file_too_large_to_show_is_refused` |
| V-24 | `tests/test_publish.py::test_a_published_site_carries_its_readings_and_no_local_path`; `tests/test_extensions.py::test_the_page_offers_every_new_reading` (the published site's picture) |
| M-01, M-04 | `tests/test_views.py::test_the_map_sizes_each_cluster_by_what_lies_under_it_and_counts_what_lies_outside` |
| M-02, M-03, B-03 | `tests/test_page.py::test_the_map_opens_clusters_and_reports_its_frame_rate` |
| V-28 | `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them` (a document's `dcterms:subject` is not placed); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the tree says "scheme") |
| V-29 | `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them`; `::test_without_its_grouping_links_the_classes_fall_into_no_concept` (the planted defect); `::test_a_host_answers_the_taxonomy_read_only`; `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (a draft read alike in the browser) |
| V-30 | `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them` (through a superclass; an unplaced class and a document have none); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` |
| V-31 | `tests/test_taxonomy.py::test_a_source_without_concepts_is_given_a_taxonomy_of_its_distinct_terms` (labels that differ stay two terms); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (described and given synonyms, written to the file) |
| V-32 | `tests/test_taxonomy.py::test_links_are_shown_with_the_classes_they_connect` (the planted link without domain and range belongs to no class); `::test_a_source_without_concepts_is_given_a_taxonomy_of_its_distinct_terms` (a link that reads like a class is not merged into it); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the same in a draft) |
| V-33 | `tests/test_taxonomy.py::test_a_large_taxonomy_is_browsed_by_letter_and_by_words` (a letter that files nothing shows nothing); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the letters in the page) |
| V-34 | `tests/test_taxonomy.py::test_the_concepts_and_the_classes_of_an_ontology_are_listed_on_their_own` (an unknown class still refused); `::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the draft listed once, with no part; the table's filter shows only its concepts, then only its classes); `tests/test_layers.py::test_a_visitor_sees_the_ontology_and_the_data_apart_and_maps_data_in_the_browser` (the ontology, then its data, and no group by kind) |
| V-35 | `tests/test_taxonomy.py::test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy` (the link's label replaced, its domain kept) |
| V-36 | `tests/test_personal.py::test_marks_are_kept_beside_the_source_and_never_in_it` (the source byte for byte unchanged); `::test_a_folder_opened_as_a_source_does_not_read_marks_as_statements` (an ordinary JSON-LD file beside it is still read); `::test_a_person_marks_terms_in_the_page` (the colour said in the twin); `::test_on_a_read_only_host_marks_are_kept_in_the_browser` (the menu says Download my annotations, and no word on the page says marks) |
| V-37 | `tests/test_personal.py::test_a_mark_on_a_term_that_has_gone_is_kept_and_said_to_be_absent` (forgetting it twice refused); `::test_a_later_version_is_read_and_never_written_and_unknown_keys_are_kept` (a damaged colour dropped alone) |
| V-38 | `tests/test_personal.py::test_a_mark_that_cannot_be_kept_is_refused_and_nothing_is_written` (seven planted marks); `::test_a_file_of_the_same_name_that_is_not_ours_is_never_written_over`; `::test_a_note_is_kept_as_text_and_never_as_markup`; `::test_a_read_only_view_keeps_no_marks_on_disk`; `::test_on_a_read_only_host_marks_are_kept_in_the_browser` (no request but GETs) |
| V-39 | `tests/test_personal.py::test_the_layout_is_kept_and_checked` (five planted layouts refused); `::test_a_person_marks_terms_in_the_page` (a moved term in place after a reload) |
| V-40 | `tests/test_vowl.py::test_links_have_their_own_section_and_every_class_is_in_the_hierarchy` (the tops before this change had two links among the classes and three classes missing; an unknown section refused); `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them` (a class in no concept at the top); `tests/test_vowl.py::test_the_page_draws_vowl_from_the_server_and_from_a_draft` (both parts in the page, from the server and from a draft) |
| V-41 | `tests/test_vowl.py::test_each_term_is_named_by_its_vowl_element` (the planted defect: a data link whose first type is `owl:FunctionalProperty` would be an object link); `::test_the_page_draws_vowl_from_the_server_and_from_a_draft` (the colours in the page and the words in the twin); `::test_the_notation_s_colours_meet_aa` (a faint ink on the fills caught) |
| V-42 | `tests/test_vowl.py::test_a_class_is_drawn_with_its_links_and_a_link_between_its_classes`; `::test_the_page_draws_vowl_from_the_server_and_from_a_draft` (link labels on their lines, no overlaps, the twin and the picture the same entries, no domain or range drawn as a relation) |
| V-44 | `tests/test_perspectives.py::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (all twenty pairs, and the address); `::test_the_personal_file_keeps_the_perspective` (an unknown perspective refused) |
| V-45 | `tests/test_perspectives.py::test_each_perspective_draws_only_its_own_terms` (the planted defect of a concept or link in the hierarchy caught; an unknown perspective refused); `::test_a_focus_draws_round_it_and_a_limit_cuts_the_rest` (an unknown term refused); `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (the draft the same as the server) |
| V-46 | `tests/test_perspectives.py::test_the_hierarchy_draws_equivalence_set_operators_and_disjointness`; `::test_the_links_carry_their_inverse_characteristics_and_cardinalities` (a cardinality naming no class kept off the qualified line); `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (double circle, operators, arrowheads, no overlaps); `tests/test_page.py::test_labels_never_overlap_around_a_crowded_focus` and `::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap` (drag, Alt and arrow, Reset); `tests/test_personal.py::test_a_person_marks_terms_in_the_page` (a moved shape in place after a reload); `tests/test_vowl.py::test_the_page_draws_vowl_from_the_server_and_from_a_draft` |
| V-47 | `tests/test_perspectives.py::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (stereotypes, attributes, roles, the generalisation triangle and open arrowheads) |
| V-48 | `tests/test_perspectives.py::test_outlines_and_maps_follow_the_perspective` (an unknown section refused); `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (each map and outline in the page, the draft's maps sized alike); `tests/test_taxonomy.py::test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them` |
| V-49 | `tests/test_perspectives.py::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (the twin lists every term, line and attribute; Enter opens a term reached by keyboard); `tests/test_personal.py::test_a_person_marks_terms_in_the_page` (the marks said in the twin); `tests/test_page.py::test_search_picture_twin_and_tree_work_in_a_browser`; `tests/test_graph_page.py::test_a_graph_file_is_worked_on_the_page_and_saved_with_the_rest_as_it_was` (the keyboard keeps its place) |
| V-50 | `tests/test_perspectives.py::test_a_tree_opens_folded_below_the_focus_and_unfolds_by_its_signs` (in VOWL and UML; the planted defect of drawing every term at the start shows as Oak, Ash and Rose in sight); `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` (− by keyboard folds, the twin's button unfolds, the twin counts what is folded, Unfold all, and zoom by 1.5 centred on the chosen term); `tests/test_vowl.py::test_the_page_draws_vowl_from_the_server_and_from_a_draft` (the links unfold outward from the focus) |
| V-51 | `tests/test_perspectives.py::test_a_tree_opens_folded_below_the_focus_and_unfolds_by_its_signs` (the zoom buttons inside the picture; the first view on Plant, not on PROV's Entity above it, which is the planted defect of starting on the first top) |
| V-52 | `tests/test_publish.py::test_a_published_hierarchy_has_the_tops_the_server_gives` (the map and outline of a published source equal the server's tops; planted: the page's reading before the fix, which drew only Item); `tests/test_official_site.py::test_a_visitor_opens_the_practices_first_and_then_their_records` (Calderbank's whole-source map shows at least 20 clusters, where it showed one) |
| V-02, V-58 | `tests/test_space.py` (the drawing's share of a laptop's, a small and a phone's window; planted: a heading 300 pixels high put back above the view takes the share below the floor; each panel opens over the view, one at a time, and moves nothing; Escape returns the focus) |
| V-59, V-60 | `tests/test_space.py` (the wheel, Shift, the arrow keys, the scroll bars, Ctrl with the wheel and two fingers, on the diagram and the map; a drawing pushed far stays in sight; the details closed at first, opened by a choice, and closed for good by their button) |
| V-61 | `tests/test_concepts.py::test_the_concepts_are_drawn_alone_and_none_floats_loose` (the planted defect: the vocabulary's drawing, with classes in it, is not one of concepts alone); `::test_a_class_is_found_by_the_concept_it_falls_into` (an unknown term refused); `::test_the_map_sizes_each_scheme_by_its_concepts`; `::test_the_page_opens_on_the_concepts_and_shows_them_every_way_from_the_server_and_a_draft` (the ring in the drawing, which the page before left out) |
| V-62 | `tests/test_concepts.py::test_the_listing_gives_the_areas_first_and_each_list_of_values_with_what_takes_it`; `::test_the_listing_pages_and_finds_by_any_name`; `::test_a_source_with_no_concepts_says_so`; `::test_a_large_scheme_is_listed_within_a_second` (ten thousand concepts, measured); `::test_the_page_opens_on_the_concepts_and_shows_them_every_way_from_the_server_and_a_draft` (the draft says exactly what the server says, and asks it nothing) |
| V-63 | `tests/test_concepts.py::test_the_perspectives_are_in_the_order_an_ontology_is_built`; `::test_the_page_opens_on_the_concepts_and_shows_them_every_way_from_the_server_and_a_draft` (the first view, the five lines, an address of before, the meanings in the Vocabulary); `tests/test_drafts.py::test_a_visitor_creates_edits_keeps_and_downloads_drafts_and_the_host_receives_no_write` (a taxonomy opens on its concepts) |
| V-64 | `tests/test_concepts.py::test_the_colours_the_skills_write_are_read` (a class with no colour of its own has none); `::test_a_bounded_context_is_part_of_the_ontology_and_is_listed` (the planted defect: the context was listed as a record) |
| V-53, V-54 | `tests/test_data_reading.py::test_opening_the_start_points_moves_nothing_and_the_first_drawing_is_in_the_window` (both layers at both sizes; release 0.32.0 moves the diagram down 355 pixels and draws the data layer's focus below the window) |
