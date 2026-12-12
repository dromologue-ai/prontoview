# ProntoView

ProntoView shows, builds and checks ontologies on your own machine. An ontology is a written agreement about the things a team keeps records of, how they link, and the rules every record must meet. ProntoView draws it as a picture you can explore, lists it as a table, and checks records against its rules. It also builds one with you, step by step, from inside the AI app you already use.

Nothing you open leaves your machine.

![Pronto's Practice class in the focus view](docs/images/pronto-practice-focus.png)

## Start

You need Python 3.11 or later.

```sh
pip install 'prontoview[validate]'
prontoview serve my-ontology.ttl
```

`serve` prints an address and opens it in your browser. Type a word in the search box to put that term at the centre of the picture.

## Build an ontology step by step

The wizard asks one question at a time, in the order the build-an-ontology skill uses, and writes the ontology as you answer. At the end it checks the result and opens it in ProntoView.

**In your AI app.** Add ProntoView's MCP server to the app (MCP is the standard way an AI app reaches a tool on your machine):

```sh
prontoview mcp --workspace ~/ontologies
```

Then ask the app: "Build an ontology with me using ProntoView's wizard." It will ask you the questions, and when you finish it gives you an address to open your ontology in the browser. To teach the app how, install the skills that ship with ProntoView (see below).

**In a terminal.**

```sh
prontoview wizard pantry-rota --workspace ~/ontologies --open
```

Each step shows its question and an example. Type `example` to see one, `skip` for an optional step, or `quit` to stop; run the same command again to carry on where you stopped.

The ten steps are:

1. Name the ontology and the web address its terms live under.
2. The questions your records must answer.
3. What happens that you must track: events, periods, bookings (pink).
4. Who or what takes part, and in what capacity: roles (yellow).
5. What you describe the same way many times: descriptions (blue).
6. Who and what plays the roles: parties, places and things (green).
7. The links and details between them, and how many each record has.
8. Terms from open vocabularies such as SKOS, PROV-O and ORG you want to reuse.
9. Made-up sample records, with one broken on purpose for each rule.
10. Write the files, check them, and open them.

The colours are the four archetypes of modelling in colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML* (Prentice Hall, 1999). An archetype says in advance which links, details and rules a kind of thing usually needs, so the wizard adds those as warnings for you.

The wizard writes two files in the workspace: `pantry-rota.ttl`, the ontology and its rules, and `pantry-rota-records.ttl`, the sample records. [docs/wizard.md](docs/wizard.md) explains every step and its answer.

## Skills that ship with ProntoView

ProntoView carries two skills in the open Agent Skills format, which AI apps such as Claude load to learn a task:

- `build-an-ontology` builds an ontology in conversation or from your documents. It is an exact copy of the skill's own, checked on every change.
- `prontoview-ontology-wizard` tells an AI app how to run the wizard with you and show you the result.

```sh
prontoview skills                              # list them
prontoview skills --install ~/.claude/skills   # copy them where your app reads skills
```

## Look at and change an ontology

- `prontoview serve FILES` opens Turtle, N-Triples, RDF/XML and JSON-LD files, or folders of them.
- Add `--edit` to change your own Turtle or N-Triples files from the page, with a history and undo.
- Add `--workspace FOLDER` to make new files there. **Create** on the page starts a vocabulary, a taxonomy or an ontology.
- **Table** lists every term with its definition. **Text** turns the picture into lists a keyboard and a screen reader can use. **Map** shows a large ontology as tiles.

Each class shows its archetype by colour and in words, and **Add a thing by its archetype** adds a class with its usual rules. Terms an AI app proposed from a document are listed for you to accept or reject one by one.

## Check records against the rules

An ontology is the structure and the rules; data is the records that fill it in. ProntoView keeps the two apart. **Map a data file** on the page, or `--map records.ttl=ontology.ttl` on the command line, reads a file of records against an ontology: how many records of each kind, anything the ontology does not define, and which records break which rule, in plain words.

`prontoview validate FILES` runs every check of the stored standards: the files parse, each standard term exists, the rules are valid SHACL (the W3C language for record rules), the ontology says what it is, every class names one archetype, each rule is shown to fail on a record broken on purpose, and the files read back the same in other formats. Add `--robot` with Java installed for the OWL 2 DL checks.

## For AI apps and agents

[docs/agents.md](docs/agents.md) is written for an agent: the tools, their order, and the answers to expect. Start the server with `prontoview mcp --workspace FOLDER`; every tool says what it does in its description.

## Pronto

Dromopronto serves ProntoView's read-only web build at [dromopronto.ai/viewer/](https://dromopronto.ai/viewer/). ProntoView reads Pronto's records only through Pronto's published viewer contract, pinned by version and digest in [contract/lock.json](contract/lock.json), and passes its conformance kit. [docs/using.md](docs/using.md) explains how to open and edit a Pronto framework, and [docs/hosting.md](docs/hosting.md) how to serve the web build on a site.

## More

- [docs/wizard.md](docs/wizard.md): each step of the wizard and its answer.
- [docs/agents.md](docs/agents.md): ProntoView for an AI agent.
- [docs/using.md](docs/using.md): the views, keyboard use and every command.
- [specs/002-first-release/spec.md](specs/002-first-release/spec.md): what ProntoView does, requirement by requirement, with the tests that show it.
- [changes/](changes/): how each change was built and tested.

## Licence

ProntoView is under the Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE). The build-an-ontology skill and its kit in `builder/` are under Creative Commons Attribution 4.0. Sign off each commit with `git commit -s`.
