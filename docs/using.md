# Using ProntoView

## Sources

A source is what ProntoView opens. It can be any of these:
- an RDF file in Turtle, N-Triples, N-Quads, TriG, RDF/XML, JSON-LD or N3, optionally gzip-compressed;
- a folder of such files;
- an implementer's records folder, given with `--records` and read as the implementer's vocabulary declaration says (see [worked-example.md](worked-example.md)).

Give several sources at once and pick between them in the list at the top of the page. The list names each family of sources once: each ontology, taxonomy and vocabulary, followed by the data mapped onto it, with your drafts apart. Which part of a source you see, its taxonomy, its classes or its concepts, you choose with the perspectives and views below it. Each source is either an **ontology**, which names classes of things and how they relate, or a **vocabulary**, which is a list of terms with their definitions and synonyms. ProntoView reads which from the source: a file of SKOS concepts with no classes is a vocabulary, and anything else is an ontology. Say otherwise with `--about NAME=vocabulary` (or `ontology`, `taxonomy` or `data`). The page shows the source's kind, title and description at the top, taken from the `owl:Ontology` or `skos:ConceptScheme` it declares. A records folder shows the revision its declaration says is current, so after an edit you see the record as the implementer saved it.

### The ontology and its data

Each source has two layers. The **ontology** is the structure and the rules: the classes, the properties, the SHACL shapes, the header, the concepts of a vocabulary, and every term the data uses as a type or a property. The **data** is everything else: the items that belong to the ontology's classes. When a source holds data, the page shows a switch between its Ontology and its Data under **View**, with the count of each. The tree, the table and the map show one layer at a time; search finds both and marks the data. A term's detail opens with its layer and, for an item, the classes it belongs to. A file of items with no classes of its own is a source of **data**, and opens on its data, drawn as a graph (see [Graph files](#graph-files)).

To read data against an ontology, map it onto the ontology. In the page, open the ontology and choose **Map a data file** in the **Menu**: the file (in any of the formats above but N3) becomes a draft of data in your browser, mapped onto the open source, which can be a source on the server or a draft of your own. Nothing is sent anywhere. On the command line, give both files and `--map DATA=ONTOLOGY`, naming each by its file name: `prontoview serve shop.ttl orders.ttl --map orders.ttl=shop.ttl`. The mapped data is shown by class, with how many items each class has; a class or property the data uses that the ontology does not define is named. Choose a class to list its items in the table.

Each item is checked against the rules that apply to it: those of every shape that targets one of its classes, or a class above one of them. The item's detail says whether it meets every rule, or which it does not, in plain words, such as "price: is required". **Check the data against the rules**, under **About**, checks every item and gives how many meet every rule, how many have no rule, how many do not, the commonest problems and the first items that fail. The check covers the core of SHACL: how many values, what each value is (a class, a datatype, a link or a value), allowed and required values, patterns, lengths and numeric limits, on a property or its inverse. Any other rule is named as not checked. A draft is checked in your browser with the same rules in the same words.

The index of each source is kept in `~/.cache/prontoview`, or in the folder named by `--cache` or `PRONTOVIEW_CACHE`. Each index is named by the digest of the source's content, so a changed file gets a new index and an unchanged one is reused.

## The views

**Search** matches labels, synonyms, local names and definitions as you type. Use the arrow keys to move through the results and Enter to open one.

**The hierarchy** is the class, property or concept tree. It covers subclasses, subproperties, broader and narrower concepts, and any hierarchy a vocabulary declaration names. Children load a page at a time. A term with more than one parent shows how many other parents it has.

**The view has the window, and one bar stands above it.** The bar names the source and has the search and four buttons. **About** says what the source is, and holds what waits for your review and, for data, its counts and its check. **View** holds everything that changes what you see. **Details** opens and closes the panel about the term in focus. **Menu** holds everything else: Create, Open a file, Download, Build your own, full screen, and light or dark. Each opens over the view; Escape or a click elsewhere closes it.

**Moving about.** Scroll with the wheel or two fingers to move the drawing up, down and sideways, as you would a page; hold Shift to turn the wheel sideways. Dragging the background moves it too, and so do the arrow keys, Page Up and Page Down once you have clicked on it. The scroll bars at its edges show how much is out of sight. To zoom, pinch, or hold Ctrl (Cmd on a Mac) and scroll; or press **+**, **−** and **Fit** in the corner. The map moves the same way.

**What you look at and how it is drawn are chosen apart**, both under **View**. The first row of buttons picks a perspective, what you look at, in the order an ontology is read and built: **Concepts** (the headings, the areas beneath them and the lists of values, with no classes among them), **Vocabulary** (the same concepts with the classes in each, and what each word means), **Hierarchy** (classes and how one is a kind of another, with equivalent, combined and disjoint classes), **Links** (the properties between classes, with their inverses, characteristics and how many values each allows) or **Rules** (the SHACL shapes and what each requires). The second row picks a visualisation, how it is drawn: **VOWL diagram**, **UML**, **Map** or **Outline**. A line under the row says what the chosen perspective is for. Every perspective can be drawn every way. **Table**, **Questions** (when the source declares questions) and **Compare** (when there is another data source on the same ontology) are tools beside them. An ontology whose classes are placed in concepts opens on its concepts, and so does a taxonomy; any other ontology opens on its hierarchy, and a vocabulary as the table. Once you choose a perspective it is kept. The data layer has no perspectives: its items are drawn as a graph, a picture round the focus, a map, an outline, text or the table. Start points, facets and your tags are under **Start points and tags**, at the foot of the same panel. The **View** button says which view is in sight.

**Every view has an address.** What the page shows, the source, perspective, view, focus, class, filter and question, is written after `#` in the address bar, so you can bookmark it, reload it or send it, and Back and Forward move through what you looked at. The session token is never part of it.

**The VOWL diagram** draws the perspective in VOWL 2, the open Visual Notation for OWL Ontologies, round the term you opened, up to 80 terms. A class is a light blue circle; a class from another ontology is dark blue; Thing, any class at all, is a white dashed circle; a datatype is a yellow rectangle, a literal the same with a dashed border; anything deprecated is grey. A class with equivalents is a double circle naming them in brackets; a class made by union, intersection or complement is marked ∪, ∩ or ¬ and joined by dashed lines to its members. "Subclass of" is a dashed line with an open arrowhead, "Disjoint with" a line with no arrowhead. A link is a label on the line from the class it starts from to the class it leads to, light blue for a link between things and green for a link to a value, with a filled arrowhead at its end; a link and its inverse share one line with both names and an arrowhead at each end; characteristics such as functional, and "some" or "only", are written under the name, and the number of values allowed beside it, such as 0..5. Thing, a literal and a datatype are drawn again for each link that ends at them, as VOWL draws them. Concepts, schemes and shapes, which VOWL does not cover, have shapes of their own; **Key** explains them all. Drag a shape, or press Alt with an arrow key, to move it; it stays there next time. **Reset layout** lays the diagram out again, **Fit** brings it all into view, **+** and **−** on the picture's top right corner zoom in and out on the term you last chose. A large ontology is drawn a level at a time: a parent's children are folded away under a **+** on the parent, save on the way to the term you opened; press it to show them and **−** to fold them away, or **Unfold all** to draw everything. The concepts, the vocabulary and the hierarchy are drawn as trees from the top down, the concepts all unfolded at the start; the links unfold outward from the term you opened. **Show as text** lists every term and line in words, and every shape is a button you can reach with the keyboard.

**UML** draws the same perspective as a UML class diagram after the profile for OWL of the OMG Ontology Definition Metamodel: each class a box with its stereotype, such as «owlClass», and its data links as attributes (`title : string [1]`), each link an association with its role and multiplicity, each subclass a generalisation with a hollow triangle, and disjointness and the other relations as dashed lines named by stereotype.

**The outline** of the hierarchy is the tree of classes, every class included; of the links, the tree of links, each with the classes it connects; of the vocabulary, the taxonomy, with what each concept and class means; of the rules, the list of shapes.

**The concepts** are the way into an ontology: a concept gathers things, and a class is a kind of thing whose records are kept. Their outline gives first the **headings and areas**, the concept schemes that classes are placed in, each concept indented under the one above it with its meaning, its other names and the things in it; an area with nothing in it says so. Then come the **lists of values**, the other schemes, such as the statuses a record can have, each value with the links that take it and how many items do. After them are the classes in no concept, and the contexts the source declares (`so:Context`), each with the concepts it serves and the terms in it. The box finds a concept by any of its names. In the drawing, a class you open is not shown among the concepts; the concept it falls into is marked instead, and the note below says so.

**The picture** (the data layer) puts one term at the centre with the terms around it on a circle: its parents from the top, its outgoing relations to the right, its children below and its incoming relations to the left. Labels never overlap; where the window is small, a crowded label is cut shorter and its full text is in its tooltip and in the text view. Drag any term to move it, or press Alt with an arrow key; the others make room. Reset layout puts everything back. Each relation is one group. A group of more than ten whose members belong to two or more classes opens by class first, largest first, with a group for members of no class. A group of more than ten opens into ranges named by their first and last labels, at most three levels deep, and then lists its members a page at a time. Click any term to make it the focus. The trail above the view takes you back.

The picture uses VOWL's colours too, and the text view says each kind in words.

**The table** lists every named term in label order with its definition and its synonyms, a hundred at a time. Type in its filter to narrow it, choose **Only its classes** or **Only its concepts** beside it to keep one kind of term, and click a name to open the term in the picture.

**The map** shows one level of the perspective as tiles: for the concepts, the vocabulary and the hierarchy, each top term sized by the number of terms under it in that perspective; for the links, each class sized by the links that start from it; for the rules, each class sized by its rules. Scroll or drag to move it, pinch to zoom, and open a tile to see the level inside it.

**The rules' outline** lists the SHACL shapes the source declares. A shape is a set of rules a kind of thing must meet, such as "every vessel has exactly one name, and it is text". Open a shape to read its rules in plain words: what is required, how many values are allowed, what each value must be (text, a number, a date, a thing of some class, one of a list), patterns, limits, and rules that combine others ("meets at least one of these", "does not match this"). A rule that runs a query shows the query. Every name in a rule opens that term.

**The detail panel** opens beside the view when you choose a term, and closes with its **Close** button or with **Details** in the bar; once you close it, it stays closed until you press **Details** or the term in focus. It shows every statement about the focus, its rules (from every shape that targets it, the declared vocabulary's shapes included), and its provenance, meaning where it came from. For an implementer's record in an editable source, the panel also offers a form for each operation its declaration allows on that kind of record.

**Questions** lists the questions the source declares and answers the one you choose over its data. A question is a SHACL SPARQL select (a node with `sh:select`) with a label; `dcterms:subject` or `sh:targetClass` say what it is about, and a class or property can point to it with `rdfs:seeAlso`, so its detail panel offers it. A question's `dcterms:type` of "heat map" (rows, columns and a number) or "diagram" (from, to and an optional label) draws its answer so; the answer takes the place of the list, and **All questions** goes back to it. Every drawing keeps its table, a heat map writes its numbers in its cells and a diagram lists its arrows as text. ProntoView runs a question read-only and refuses one that asks another service (SERVICE), would change data or is not a SELECT. An answer stops at 1,000 rows and says so.

**Facets and start points.** A source can say how it is best read. A class placed under a concept with `dcterms:subject` is listed under that concept, its facet, in the order `sh:order` gives, with the number of its items; choose a class to see its items in the table. An `owl:Ontology`, `skos:ConceptScheme` or `void:Dataset` names where to start with `void:exampleResource`, and the first start point is the first focus.

**Pictures and documents.** A term's `foaf:depiction`, `foaf:img` or `schema:image` is a picture and its `foaf:page`, `schema:subjectOf` or `dcat:downloadURL` a document. A picture beside the source, in its folder or one below it, is shown in the detail panel, and a document beside it is offered to open. An address on the web is shown as a link you open yourself; ProntoView never fetches it. ProntoView reads a file only when a term names it, and no file larger than 8 MB.

**Compare** puts two data sources on one ontology side by side, item by item: how many are the same, which are only in each, and the statements that changed. Give a data source a note with `--note NAME=NOTE`, such as `--note run.ttl=simulated`, and its title with `--title NAME=TITLE`; the note is shown above each of its items and beside its name in a comparison.

### Reading data

`--open NAME=data`, such as `prontoview serve garden.ttl plants.ttl --open plants.ttl=data`, opens a source for people who want the data and will not look at the ontology. The page opens on the facets, each with its definition, its classes with how many items each has, and the questions about them. **See the ontology** opens the ordinary page, and **Back to the data** returns. Nothing changes for a source without the option.

A class is a table of its items. Its columns are the properties its shapes give an `sh:order`, named by `sh:name`; with no order they are the properties most items have, those that are the same in every item left out. Choose a heading to sort by it, and choose it again for the other way round. A column of links can be filtered by what it links to. The address keeps the sort and the filters.

An item has a page: its own facts, then what is linked to it, gathered by property. A link stated only from the other end is shown under the inverse property's label (`owl:inverseOf`), so give each link that people will follow a label and an inverse. Put gatherings that belong together under one `sh:group`. The item's identifier and statements are folded at the end.

A source on the server is also read again when its files change, at most once a second, so a file rebuilt by another program is shown without restarting ProntoView.

**Text** (the data layer) shows the picture as a list of the same entries, as buttons; the map has its own **Show the map as text**. **High contrast** raises the contrast of the whole page.

## Graph files

A graph file holds things and what is said of them: a person, a ship, and that the person sails the ship. ProntoView opens one as it opens an ontology, draws it, and lets you change it.

**Make one.** Press **Create** in the **Menu**, choose **Graph**, and give it a title and the address its things start with. If the ontology it is written to is open, choose it too, and the graph is checked against it from the first thing. With a workspace you choose the format it is kept in; otherwise it is a draft in your browser. It opens on a form for its first thing. From the command line:

```sh
prontoview new crew.trig --kind graph --title "The crew" --namespace https://example.org/crew# --conforms-to https://example.org/terms
```

**See it.** A file of data opens on **Graph**: a box for each thing, with its name and its class, and an arrow for each relationship. Press a thing to move to it, or tab to it and press Enter; its details list its properties and relationships, and each relationship leads to the thing at its other end. Search finds a thing by its name. A thing the file gives no address, such as an address inside a person, is shown as *Thing (no name, b1)* and can be opened like any other. In a file with named graphs, each statement says which graph it is in. **Text** gives the whole drawing in words.

**Change it.** Start ProntoView with `--edit` to change the file itself, or open the file in the page to change a copy kept in your browser. Under a thing's details:

- **Change** and **Remove** stand beside each property and relationship;
- **Add a property** takes text, a number, a date, yes or no, or a web address;
- **Relate it to another thing** finds the other thing by its name;
- **Add another thing** makes one, with a class and a relationship to this one if you wish;
- **Remove this thing** says first what goes with it: what is said of it, and what leads to it;
- **Undo the last change** takes back one change at a time.

**Save it.** With `--edit`, each change is written into your file at once. Everything you did not change stays as it was, remarks and layout included. From the browser, choose **Download** in the **Menu** and pick a format. A download holds every statement, in a plain layout, without the remarks of the file it came from.

| Format | File | Named graphs | |
|---|---|---|---|
| [Turtle](https://www.w3.org/TR/turtle/) | `.ttl` | no | read, changed and saved |
| [TriG](https://www.w3.org/TR/trig/) | `.trig` | yes | read, changed and saved |
| [JSON-LD](https://www.w3.org/TR/json-ld11/) | `.jsonld`, `.json` | yes | read, changed and saved |
| [N-Triples](https://www.w3.org/TR/n-triples/) | `.nt` | no | read, changed and saved |
| [N-Quads](https://www.w3.org/TR/n-quads/) | `.nq` | yes | read, changed and saved |
| [RDF/XML](https://www.w3.org/TR/rdf-syntax-grammar/) | `.owl`, `.rdf`, `.xml` | no | read only; download it in another format |

**Check it.** A file can name the ontology it is written to, with `dcterms:conformsTo`, `owl:imports` or `sh:shapesGraph`:

```turtle
<> <http://purl.org/dc/terms/conformsTo> <https://example.org/terms> .
```

When that ontology is open too, the graph is read against it: `prontoview serve harbour.trig terms.ttl --edit`. After each change the page says which things do not comply and why, such as a rule not met or a property the ontology does not define. The change is kept, so you can put a graph right one step at a time. When the ontology is not open, **About** names it. ProntoView never fetches it.

**Say that it is a part.** A graph is often cut down to what one person or agent may see. Saved over the whole graph, it would delete everything that was cut out. So mark it: open **About**, choose **Mark it as a part of a larger graph**, and give the address of the whole graph and who this part is for. From then on the page says so wherever the graph is opened, and no change can take the mark away. The mark is two statements in the graph itself, in open vocabularies ([VoID](https://www.w3.org/TR/void/) and Dublin Core), which the tool that cuts the graph down can write too:

```turtle
<https://example.org/graphs/fleet> <http://rdfs.org/ns/void#subset> <https://example.org/crew> .
<https://example.org/crew> a <http://rdfs.org/ns/void#Dataset> ; <http://purl.org/dc/terms/audience> <https://example.org/people/bea> .
```

**Hand over your changes.** **About** says how many statements you have added and removed since you opened the graph. **See my changes** lists them, and **Download my changes** saves the list as [SPARQL 1.1 Update](https://www.w3.org/TR/sparql11-update/), which whoever holds the whole graph can apply to it. A change you made and undid is not in the list. A change to a thing with no name cannot be handed over: its name means nothing outside the file.

**Keep it in a database.** ProntoView can also open a graph from a database and save your changes there: see [A graph kept in a database](databases.md).

## Editing your own ontology

Start ProntoView with `--edit` to change the Turtle, TriG, N-Triples, N-Quads or JSON-LD files you give it:

```sh
prontoview serve my-ontology.ttl --edit
```

The detail panel then offers, for any named term, a Remove button beside each statement, a form to add a statement, a form to add a new term with its label, type and parent, and Undo. Each change is checked and written to the file at once. A change that cannot be made, such as removing a statement that is not there, leaves the file as it was and says why. If the file changed since you opened the term, the change is refused, so two changes never overwrite each other.

Each change is written into the file's own text, so comments, layout and everything else you did not change stay as they were. Now and then the text of a Turtle, TriG or N-Quads file is laid out in a way ProntoView cannot follow. Then it writes the whole file again, in a plain layout with every statement kept, and says so. The first change keeps a copy of the file as it was. Each change is kept in a history in the cache folder, and the last change can be undone.

### Defining a rule

In a file you can edit, a class, or a shape, offers **Add a rule** in the detail panel. Give the property the rule is about, and say whether it is required, whether it may have more than one value, and what each value is: text, a number, a whole number, a date, yes or no, a web address, a link to a thing of a class, or one of a list of values you type. A pattern and a message to show when the rule is broken are optional. The rule is written to the file as a SHACL property shape on the class's shape (made the first time, named after the class, such as `VesselShape`), with every part named, so it can be read, removed with **Remove this rule** and undone like any other change.

## Proposing a change to an ontology on GitHub

You can change an ontology that belongs to somebody else and send the change to them to review. You need a GitHub account, and ProntoView running on your own computer; the page on a website stays read-only.

1. Open **Menu** and choose **Open from GitHub**. Press **Sign in with GitHub**, type the code it shows into GitHub's own page, and come back.
2. Choose one of your repositories, or give the name or address of any public one, and press **Find its ontologies**. Choose a Turtle or N-Triples file.
3. Edit it as you would a file of your own. You are changing a copy on your computer, which is still there if you stop and come back. If the rules or the example records are in files of their own, press **Open another of its files** and change those too.
4. Press **Review and submit** on any of them. You see every file you changed in that repository and branch, with the lines the owner will see. Untick a file to keep it back. Say what the change does and press **Submit to the owner**.

The change arrives as a **pull request**, GitHub's way of asking an owner to take a change. If you may not write to the repository, ProntoView first makes a copy of it in your GitHub account, called a fork, and sends the change from there. The owner decides; ProntoView never merges anything. If they ask for something more, edit again and submit again, and it joins the same pull request.

All the files you send go in one pull request, as one change. A file you change later joins that pull request while it is open, unless you tick **Send this in a new pull request**. One pull request covers one branch of one repository. ProntoView changes files that are already there; it does not add, rename or delete files in the repository. It refuses to send a file where that would undo a change somebody else has made to it, and says so.

Only the statements you changed are different in what the owner sees: comments and layout stay as they were. If ProntoView cannot follow how a file is laid out, it says so before you submit.

GitHub's smallest permission for this lets an app write to all your public repositories, and ProntoView asks for private ones only if you tick the box. The sign-in is kept in memory, is never given to the page, and ends when ProntoView stops. You can take the permission back at any time in GitHub under Settings, Applications. In place of signing in, you can start ProntoView with a GitHub token in `PRONTOVIEW_GITHUB_TOKEN`, or name an OAuth app of your own with `--github-client`. Some organisations do not let an app open pull requests; ProntoView then links to the page on GitHub where you can open it yourself.

## Editing the items of your data

An item of mapped data can be changed as an item, in the ontology's terms, rather than a statement at a time. Its detail panel offers **Edit this item**, and a class offers **Add an item of** the class, in its detail panel and in the table of its items once you choose the class. The form has one field for each SHACL property shape that applies to the item's classes, with the shape's name, what each value is, whether it is required and whether it takes one value. An allowed list is a choice, and a reference to another item is chosen by search among the items of the right class. Properties no rule describes are listed apart, and can be removed or added as plain statements. Nothing about a field is ProntoView's own: it all comes from the shapes.

Before a change goes anywhere, ProntoView checks the item as it would be after the change against every rule that applies. A broken rule stops the change and is said beside its field in the rule's words, such as "name: is required", and in a summary a screen reader announces. A warning is shown and does not stop it.

Where the change goes depends on who owns the data:

- If your data lives somewhere else, such as a database or a process where someone approves each change, name a **data authoring service** for the source: `--authoring people.ttl=http://127.0.0.1:9000/changes`. ProntoView sends it the change and shows its answer in its own words: applied (the source reopens at its new revision), proposed (the item lists the change as waiting for approval, with who must approve it, and nothing shown changes) or refused (with the reason, and nothing changes). No file is written. [data-authoring.md](data-authoring.md) defines what is sent and what to answer.
- If the data is your own file opened with `--edit`, and no service is named, the change is written to the file with its history and undo.
- In a file with named graphs, each statement is written into the graph it belongs to.

A hosted or published view never offers an edit.

## Creating a vocabulary, taxonomy or ontology

Press **Create** at the top of the page and choose what to make:

- a **vocabulary**, a list of terms each with its definition and synonyms, which opens as a table;
- a **taxonomy**, terms arranged from broad to narrow, which opens as the picture of its tree;
- an **ontology**, classes of things, how they relate and the rules they must meet, which opens as the picture;
- a **graph**, things and how they relate, which opens as a drawing of them (see [Graph files](#graph-files)).

Give it a title and a namespace, the address every term in it starts with, such as `https://example.org/my-terms#` (one is suggested from the title). Then add terms from the table or the detail panel: **Add a term** or **Add a class** for a first one, **Add a narrower term** or **Add a subclass** from any term, and **Add a rule** on any class. Every change can be undone.

Where it is kept depends on how ProntoView was started. With a workspace, a folder where your own files live (`prontoview serve --workspace ~/ontologies`), it is a Turtle file there by default, and every Turtle file in the folder opens for editing. Otherwise, and always on a hosted site, it is a **draft kept in this browser**: it appears under "Your drafts in this browser" in the source picker, stays there when you come back, and is sent nowhere unless you sign in and save it, which a hosted site may offer. Press **Download** in the **Menu** to keep it as a file, which you can open with ProntoView on your computer, and **Delete this draft** (press twice) to remove it. A browser keeps a few megabytes, so drafts suit thousands of statements, not millions.

**Open a file** opens a Turtle, TriG, N-Triples, N-Quads, RDF/XML or JSON-LD file from your computer as a draft in the same way, so you can read and change it in the page, on the site as well as locally, and download the result.

`prontoview new my-terms.ttl --kind taxonomy --title "My terms" --namespace https://example.org/my-terms#` makes a file from the command line. A file is never made over another.

Statements about anonymous (blank) nodes are shown but not edited. Other RDF formats open read-only. An implementer's records are never edited this way: they go through its own authoring service. [The worked example](worked-example.md) shows how to change a record, add one, change the source as a whole and edit its vocabulary.

## From a model harness, over MCP

Every reading and every edit the page offers, rules included (`list_rules`, `rules` and `add_rule`, which makes the same statements as the page's form), is also offered to a model harness, such as Claude Code or Claude Desktop, through the Model Context Protocol (MCP). `prontoview mcp` takes the same sources and options as `serve` and talks over its standard input and output, so only the harness that started it can reach it. It opens no network port. For example, in a harness's MCP configuration:

```json
{
  "mcpServers": {
    "prontoview": {
      "command": "prontoview",
      "args": ["mcp", "--workspace", "/path/to/ontologies"]
    }
  }
}
```

For an implementer's records, add `"--records", "/path/to/records", "--authoring", "http://127.0.0.1:8092"` and set `PRONTOVIEW_AUTHORING_TOKEN` in the server's environment.

The tools are as follows.

| Tool | What it does |
|---|---|
| `list_sources` | The open sources: title, kind, and whether each can be changed |
| `search` | Find terms by label, synonym or identifier |
| `vocabulary_table` | Every term with its definition and synonyms, in label order |
| `create_file` | Make a new ontology, vocabulary or graph in the workspace |
| `describe_term` | One term's statements, shapes and provenance |
| `neighbours` | The terms around one term, grouped by relation |
| `children` | The hierarchy below a term, or its top |
| `file_history` | A file's revision and its changes |
| `change_file` | Add and remove statements as one change against a revision |
| `undo_file_change` | Undo the last change |
| `graph_changes` | The statements added and removed in a file since it was opened, also as SPARQL 1.1 Update |
| `mark_part` | Mark a graph as a part of a larger one, cut down for one reader |
| `save_to_database`, `read_database` | Save the changes to the [database](databases.md) a graph was opened from, or read it again |
| `list_operations` | The operations the implementer's vocabulary declaration offers on its records, its vocabulary and the source as a whole |
| `record_inputs` | An implementer's record's inputs for each operation |
| `operation_inputs` | What an operation starts from for a new record, or for the source as a whole |
| `apply_operation` | Apply one operation through the implementer's authoring service |
| `map_data`, `data_on_ontology`, `check_data` | Map a data source onto an ontology, see how it lies on it, and check it against the rules |
| `list_rules`, `rules`, `add_rule` | The rules a source declares, the rules on one term, and a new rule on a class |
| `archetypes`, `add_thing` | The four archetypes with their usual rules and open terms; add a class that follows one |
| `review_list`, `review_decide` | The proposals an AI app made from a document; accept or reject each |
| `classify_hierarchy` | Propose each entry of a hierarchy as a concept or as a class of an archetype; with `name`, write the draft into the workspace and open it for review |
| `validate` | Every check of the stored standards on the open files |
| `wizard_start`, `wizard_answer`, `wizard_status` | Build an ontology step by step; see [the wizard](wizard.md) |
| `view_in_browser` | Serve the page for this session on the loopback address and return the address to open |

Read-only tools are marked as such, so a harness can ask before running the others. Without `--edit`, the file tools refuse to change anything. Text from a source is returned as data.

## Commands

| Command | What it does |
|---|---|
| `prontoview serve SOURCE... [--workspace DIR] [--records FOLDER] [--authoring URL] [--vocabulary FILE] [--edit] [--read-only] [--about NAME=KIND] [--note NAME=NOTE] [--title NAME=TITLE] [--open NAME=data] [--database NAME=URL] [--database-update NAME=URL] [--database-graph NAME=IRI] [--github-client ID]` | Open sources and serve the page on the loopback address |
| `prontoview mcp SOURCE... [--workspace DIR] [--records FOLDER] [--authoring URL] [--vocabulary FILE] [--edit] [--read-only] [--about NAME=KIND] [--note NAME=NOTE] [--title NAME=TITLE] [--database NAME=URL] [--database-update NAME=URL] [--database-graph NAME=IRI]` | Serve the same readings and edits to a model harness over MCP, on standard input and output |
| `prontoview new FILE --title T --namespace IRI [--kind ontology\|taxonomy\|vocabulary\|graph] [--conforms-to IRI]` | Make a new, empty ontology, vocabulary or graph file |
| `prontoview index SOURCE` | Build or check a source's index and print its size and timings |
| `prontoview bench SOURCE` | Measure the budgets on a source; exits non-zero when one is exceeded |
| `prontoview conformance [--large FILE] [--service URL --records FOLDER --edits FILE]` | Run the pinned contract's conformance kit, and an implementer's own edit cases through this viewer |
| `prontoview contract` | Show the pinned contract |
| `prontoview wizard NAME [--workspace DIR] [--answers FILE] [--open]` | Build an ontology step by step; see [the wizard](wizard.md) |
| `prontoview validate FILE... [--robot JAR] [--json]` | Run every check of the stored standards on the files; needs the `validate` extra |
| `prontoview skills [--install FOLDER] [--zip FOLDER]` | List the skills ProntoView ships (in `skills/`), copy them into an AI app's skills folder, or write one zip per skill to upload |
| `prontoview classify HIERARCHY [--namespace IRI] [--title T] [--out FILE] [--json]` | Read a hierarchy, as an indented outline or Turtle, propose each entry as a concept or as a class of an archetype, and write a draft marked for review |
| `prontoview publish OUT --source NAME=FILE... [--framing none\|same-origin] [--look PART=VALUE]` | Write a static site that shows a few small sources; see [hosting](hosting.md#publishing-a-static-view) |
| `prontoview kit` | Show the builder kit's archetypes and version, and whether it matches its lock |

## Security

The server listens only on 127.0.0.1. It needs the session token from the address it printed, which the page then keeps in a same-site cookie. A change must come from ProntoView's own page. The page loads scripts only from the server, and it shows source text as text, never as markup. Credentials for an authoring service are read from your environment and never stored. A file is changed only when you start ProntoView with `--edit` or `--workspace`, and new files are made only inside the workspace. Signing in with GitHub happens only when you ask, and its token stays in the server's memory. The MCP server has no network port.
