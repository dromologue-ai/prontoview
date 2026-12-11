# ProntoView

ProntoView lets you read, make and edit ontologies, taxonomies and vocabularies, and the rules they must meet, and check data against them. An ontology names classes of things and how they relate, with the rules and provenance behind them; a taxonomy arranges terms from broad to narrow; a vocabulary is a list of terms with their definitions and synonyms. Rules are SHACL shapes, which ProntoView says in plain words and lets you define with a form. ProntoView shows Pronto's standard ontology and its practice and measurement libraries, and it opens any other ontology in the common RDF formats. It is built to stay easy to read at any size. The kit's test ontology of 1.2 million statements opens in under a second once it has been indexed.

It never draws the whole graph. The picture starts from one term, the focus, and shows the terms around it on a circle, in groups of no more than ten, with labels that never overlap and that you can drag where you like. Anything it does not show is counted and is one step away. A vocabulary opens as a table of terms, definitions and synonyms. Every picture has a text version that works with a keyboard and a screen reader.

![Pronto's Practice class in the focus view](docs/images/pronto-practice-focus.png)

## Install and run

ProntoView needs Python 3.11 or later and runs entirely on your machine. Nothing you open leaves it.

```sh
uv tool install prontoview          # or: pip install prontoview
prontoview serve my-ontology.ttl
```

The command prints an address with a session token and opens it in your browser. The first time you open a source, ProntoView indexes it. Later visits reuse the index until the file changes.

Add `--edit` to change your own Turtle or N-Triples file from the page, with a history and undo. To start from nothing, press **Create** and choose a vocabulary, a taxonomy or an ontology: it is kept in your browser until you download it as Turtle, or, with `prontoview serve --workspace ~/ontologies`, written as a file there. **Open a file** opens a Turtle file from your computer the same way. Both work on the Pronto site too, where nothing you make leaves your browser. `prontoview mcp --workspace ~/ontologies` gives a model harness the same readings, new files and edits over MCP. See [Using ProntoView](docs/using.md).

## The ontology and its data

An ontology is the structure and the rules: classes, properties and SHACL shapes. Data is what fills it in: the items that belong to its classes. ProntoView keeps the two apart. Every source has a switch between its **Ontology** and its **Data**, and every term says which it is. Load or create an ontology, then press **Map a data file** to read a file of data against it: the page shows how many items belong to each class, names any class or property the data uses that the ontology does not define, and checks each item against the rules that apply to it. On the command line, `prontoview serve ontology.ttl data.ttl --map data.ttl=ontology.ttl` does the same, and a model harness has `map_data` and `check_data` over MCP.

## The ontology builder

ProntoView builds ontologies the way the build-an-ontology skill does, from the same kit, kept in `builder/` and checked against the skill's on every push. Each class follows one of the four archetypes of modelling in colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML* (1999): a moment or interval (pink), a role (yellow), a party, place or thing (green), or a description (blue). The page shows each class's archetype, and **Add a thing by its archetype** adds a class with the archetype's usual rules as warnings and, where it fits, an open term from SKOS, PROV-O, ORG or another standard vocabulary to build on. Terms the skill proposed from a document are listed for review, to accept or reject one by one. `pip install 'prontoview[validate]'` then `prontoview validate ontology.ttl shapes.ttl` runs every check of the stored standards; a model harness has `archetypes`, `add_thing`, `review_list`, `review_decide` and `validate` over MCP.

## The Pronto site's viewer

The Pronto site serves ProntoView's read-only web build at [dromologue.ai/pronto/viewer/](https://dromologue.ai/pronto/viewer/), updated with each ProntoView release. It shows the library, Pronto's practices and measures, as data on Pronto's ontology, as each visitor may see them; Calderbank, a fictional firm, as the worked example, its records mapped onto its own ontology; and Pronto's vocabulary as a table. A daily check of that page is ProntoView's acceptance test. You can open Pronto's own ontology on your own machine and edit it there:

1. Get a Pronto framework folder. This can be your own framework, a delivered `pronto/` bundle, or a Pronto checkout.
2. Run `prontoview serve --pronto path/to/framework`.
3. Type `Practice` in the search box and press Enter. The picture puts the Practice class at the centre. Drag any term round it to make room. The detail panel beside it shows the class's definition, the shapes that constrain it and where it came from.
4. Press **Map** to see the whole ontology as tiles, each sized by the number of terms under it. Open a tile to see the level inside it.
5. Press **Table** for every term with its definition and synonyms, or **Text** at any point: the picture becomes lists of buttons that a keyboard and a screen reader can use.

To edit, start Pronto's local authoring service and tell ProntoView where it is. Your token stays in your environment.

```sh
export PRONTO_AUTHOR_TOKEN=...      # from your own secret store
pronto authoring serve --mode local
prontoview serve --pronto path/to/framework --authoring http://127.0.0.1:8092
```

Every change goes to Pronto as an operation from Pronto's published operation table, and Pronto checks it. If Pronto refuses a change, ProntoView shows the reason in Pronto's own words and nothing is saved. [docs/worked-example.md](docs/worked-example.md) walks through one accepted edit and one refused edit.

## How it stays in step with Pronto

ProntoView reads everything it knows about Pronto's records from Pronto's viewer contract. It pins one version of the contract by its digest in [contract/lock.json](contract/lock.json). It passes the contract's conformance kit, which lists the facts a viewer must show and the edits it must make or refuse. A daily job proposes a new pin when Pronto releases a new contract, and each ProntoView release tells Pronto that it is available.

## More

- [docs/using.md](docs/using.md): sources, the views, keyboard use and the commands.
- [docs/hosting.md](docs/hosting.md): serving the read-only web build on a site, as the Pronto site does.
- [specs/002-first-release/spec.md](specs/002-first-release/spec.md): what this release does, requirement by requirement, with its evidence.
- [changes/](changes/): how each change was built and tested.

## Licence

Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE). Pronto's viewer contract, which ships in `contract/`, is also licensed under Apache 2.0. Contributions are accepted under the Developer Certificate of Origin, so sign off each commit with `git commit -s`.
