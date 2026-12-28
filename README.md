# ProntoView

ProntoView shows, builds and checks ontologies on your own machine. An ontology is a written agreement about the things a team keeps records of, how they link, and the rules every record must meet. ProntoView draws it as a picture you can explore, lists it as a table, and checks records against its rules. It also builds one with you, step by step, from inside the AI app you already use.

Nothing you open leaves your machine.

ProntoView is an open-source ontology viewer, ontology editor and SHACL validator for the semantic web. It reads OWL 2, RDF and RDFS in Turtle, N-Triples, RDF/XML, JSON-LD and TriG, draws the ontology as a knowledge graph in the VOWL 2 notation, browses SKOS taxonomies, runs SPARQL questions and checks records against SHACL shapes. It opens, draws, edits and saves graph files too: things and their relationships, in the same open formats. Its wizard and Agent Skills work from AI apps such as Claude, ChatGPT and GitHub Copilot through a local MCP (Model Context Protocol) server.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pantry-focus-dark.png">
  <img src="docs/images/pantry-focus.png" alt="A shift in the Riverside Community Pantry rota, built with the wizard: the areas of the rota with the one a shift falls into marked, and its archetype, definition and rules">
</picture>

ProntoView's own site, published by each release and so always this repository's latest release, is at [prontoview.dromologue.ai](https://prontoview.dromologue.ai/): create, open and edit ontologies in the [online editor](https://prontoview.dromologue.ai/editor/), and download the viewer to run it on your own computer. The six ontology skills are downloaded from the [ontology site](https://ontology.dromologue.ai/downloads/), which publishes them; ProntoView links there rather than offering a second copy.

## What you get

When you download ProntoView you get three things.

- **The viewer and editor**, a page in your browser that shows an ontology as a picture, a table, a map, plain text and its rules. It answers the questions a source declares, drawn as a table, heat map or diagram, shows the pictures and documents beside it, compares two sets of data on one ontology, and gives every view an address you can bookmark or send.
- **The wizard**, which builds an ontology with you one question at a time, from your AI app or a terminal.
- **Seven skills** in the [`skills/`](skills/) folder, in the open Agent Skills format that AI apps load to learn a task. Six take an organisation through building and using an ontology:
  - [`create-an-ontology`](skills/create-an-ontology/SKILL.md) takes you, with or without ontologies and data models of your own, to a tested ontology of how your organisation works, in seven tasks, with a choice of five designs. Modelling in colour is the default design, not a requirement.
  - [`create-an-ontology-from-documents`](skills/create-an-ontology-from-documents/SKILL.md) draws candidate terms from your own documents, each with the passage it came from, then hands over to create-an-ontology.
  - [`test-an-ontology`](skills/test-an-ontology/SKILL.md) checks an ontology project and reports every finding with its place and its fix.
  - [`extend-an-ontology`](skills/extend-an-ontology/SKILL.md) adds to an ontology you already have by a declared extension, and sets the version the change needs.
  - [`map-an-ontology-to-data`](skills/map-an-ontology-to-data/SKILL.md) maps the ontology's classes and properties onto your data sources with RML, with provenance and a check against its rules.
  - [`create-an-agent-skill`](skills/create-an-agent-skill/SKILL.md) packages one part of the ontology and one role as a skill an AI app can use, checked by [Skill-O](https://github.com/dromologue-ai/Skill-O).
  Every skill is text only. A step that needs a tool, such as an RDF parser, a SHACL validator or an RML processor, looks for one where the AI app runs, uses it if it is there, and otherwise asks you whether to install one or carry on by hand. The six are the latest their source publishes at [ontology.dromologue.ai](https://ontology.dromologue.ai/downloads/), and a release is refused if they are not.
  The seventh, [`prontoview-ontology-wizard`](skills/prontoview-ontology-wizard/SKILL.md), tells an AI app how to run the wizard with you and show you the result.

## Standards and formats

ProntoView works to open standards, so an ontology made with it opens in any other tool that keeps them, and one made elsewhere opens in ProntoView. The ontology builder conforms to these specifications, and a copy of each vocabulary is kept in [`builder/standards/`](builder/standards/):

- [RDF 1.1 Concepts](https://www.w3.org/TR/2014/REC-rdf11-concepts-20140225/) and [RDF 1.1 Turtle](https://www.w3.org/TR/2014/REC-turtle-20140225/), with RDF Schema (RDFS), for the data itself; [TriG](https://www.w3.org/TR/2014/REC-trig-20140225/), [N-Triples](https://www.w3.org/TR/2014/REC-n-triples-20140225/) and [N-Quads](https://www.w3.org/TR/2014/REC-n-quads-20140225/), read and written as Turtle is.
- [OWL 2 Web Ontology Language](https://www.w3.org/TR/2012/REC-owl2-overview-20121211/) and its [profiles](https://www.w3.org/TR/2012/REC-owl2-profiles-20121211/), for classes and properties.
- [SHACL, the Shapes Constraint Language](https://www.w3.org/TR/2017/REC-shacl-20170720/), for the rules records must meet.
- [SKOS, the Simple Knowledge Organization System](https://www.w3.org/TR/2009/REC-skos-reference-20090818/), for taxonomies and concept schemes.
- [PROV-O, the PROV Ontology](https://www.w3.org/TR/2013/REC-prov-o-20130430/), for provenance.
- [OWL-Time](https://www.w3.org/TR/2022/CRD-owl-time-20221115/) and [the Organization Ontology](https://www.w3.org/TR/2014/REC-vocab-org-20140116/), for time and organisations.
- [SPARQL 1.1 Query](https://www.w3.org/TR/2013/REC-sparql11-query-20130321/), for the questions a source declares; [SPARQL 1.1 Update](https://www.w3.org/TR/2013/REC-sparql11-update-20130321/) and the [SPARQL 1.1 Protocol](https://www.w3.org/TR/2013/REC-sparql11-protocol-20130321/), for handing over changes and for a graph kept in a database.
- [JSON-LD 1.1](https://www.w3.org/TR/2020/REC-json-ld11-20200716/), as one of the formats it reads and writes.

It also uses Dublin Core terms, FOAF and schema.org where an ontology names them, says that a graph is a part of a larger one with [VoID](https://www.w3.org/TR/2011/NOTE-void-20110303/), draws its picture in [VOWL 2](http://vowl.visualdataweb.org/v2/), the Visual Notation for OWL Ontologies, packages skills in the open [Agent Skills](https://agentskills.io) format checked by [Skill-O](https://github.com/dromologue-ai/Skill-O), and reaches AI apps through the [Model Context Protocol](https://modelcontextprotocol.io). The viewer meets WCAG 2.2 level AA: every picture has a text view usable by keyboard and screen reader.

## Install

You need Python 3.11 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/), a small installer for Python programs.

```sh
uv tool install 'prontoview[validate] @ git+https://github.com/dromologue-ai/prontoview@v0.45.0'
prontoview --help
```

To install a fixed release instead, download the `.whl` file from [Releases](https://github.com/dromologue-ai/prontoview/releases) and run `uv tool install 'prontoview[validate] @ ./prontoview-VERSION-py3-none-any.whl'` in the folder you saved it to. Each release also carries ProntoView's own skill, `prontoview-ontology-wizard.zip`, ready to upload to an AI app; download the six ontology skills from the [ontology site](https://ontology.dromologue.ai/downloads/).

Then make a folder for your ontologies. The examples below use `~/ontologies`; where a setting asks for a full path, write it out, such as `/Users/you/ontologies` on a Mac or `C:\Users\you\ontologies` on Windows.

## Set up your AI app

Each AI app needs two things: the skills, so it knows the method, and ProntoView's MCP server, so it can run the wizard and open the viewer. MCP (the Model Context Protocol) is the standard way an AI app reaches a tool on your computer. ProntoView's MCP server runs only on your machine and opens no network port.

### Claude Code

```sh
prontoview skills --install ~/.claude/skills
claude mcp add --scope user prontoview -- prontoview mcp --workspace ~/ontologies
```

Start a new Claude Code session and ask: "Build an ontology with me using ProntoView's wizard."

### Claude Desktop

1. Write the skills as zip files: `prontoview skills --zip ~/Downloads/prontoview-skills`.
2. In Claude Desktop, open the skills settings (Settings, then Capabilities or Customize, then Skills), choose to upload a skill, and upload each zip file.
3. Open Settings, then Developer, then Edit Config, and add ProntoView to `claude_desktop_config.json`. Use the full path that `which prontoview` prints (`where prontoview` on Windows), because the app does not read your terminal's settings:

   ```json
   {
     "mcpServers": {
       "prontoview": {
         "command": "/Users/you/.local/bin/prontoview",
         "args": ["mcp", "--workspace", "/Users/you/ontologies"]
       }
     }
   }
   ```

4. Quit Claude Desktop completely and open it again. Ask: "Build an ontology with me using ProntoView's wizard."

### Claude on the web (claude.ai)

Upload the skill zips as in step 2 above. A web page cannot reach a program on your computer, so the wizard and the viewer are not available there: Claude follows the create-an-ontology method in the conversation and gives you the files. Open them with `prontoview serve FILE.ttl`, or use Claude Desktop to have the wizard and viewer in the chat.

### ChatGPT

ChatGPT connects only to MCP servers on the internet, not to one on your computer, so it cannot run ProntoView's wizard. Upload the skills where your ChatGPT app offers skills (the desktop app does), and ChatGPT follows the create-an-ontology method in the conversation. Run the wizard yourself with `prontoview wizard NAME --workspace ~/ontologies --open`.

### GitHub Copilot in VS Code

In your project folder:

```sh
prontoview skills --install .github/skills
```

Then add `.vscode/mcp.json`:

```json
{
  "servers": {
    "prontoview": {
      "type": "stdio",
      "command": "prontoview",
      "args": ["mcp", "--workspace", "${workspaceFolder}/ontologies"]
    }
  }
}
```

Open Copilot Chat in agent mode and ask: "Build an ontology with me using ProntoView's wizard."

### Other AI apps

Any app that can start a local MCP server runs ProntoView with the command `prontoview` and the arguments `mcp --workspace FOLDER`. For skills, copy the folders with `prontoview skills --install FOLDER` into the folder the app reads skills from, such as `.agents/skills` for Codex, or upload the zips from `prontoview skills --zip FOLDER`.

## Build an ontology step by step

New to ontologies? [Build your own ontology](docs/build-your-own.md) is a step-by-step guide to the three ways: in the browser with nothing to install, with an AI app and the skills, or with the wizard on your computer. On any ProntoView page, including the hosted ones, **Build your own** in the **Menu** opens the same three ways, offers ProntoView's own skill from that release and links to the ontology site for the ontology skills.

The wizard asks one question at a time, in the order of modelling in colour, and writes the ontology as you answer. At the end it checks the result and opens it in ProntoView.

**In your AI app.** Once the app is set up, ask it to build an ontology with you using ProntoView's wizard. It asks you the questions and, when you finish, gives you an address to see your ontology in the browser.

**In a terminal.**

```sh
prontoview wizard pantry-rota --workspace ~/ontologies --open
```

Each step shows its question and an example. Type `example` to see one, `skip` for an optional step, or `quit` to stop; run the same command again to carry on where you stopped.

The steps are:

1. Name the ontology and the web address its terms live under.
2. The questions your records must answer.
3. How to find the things your records hold (the nouns) and the links between them (the verbs): from a document you already use, in your own words, or by the colours of modelling in colour.
4. The things. From a document or in your own words, you name them in one step. By colour, there are four steps: what happens that you must track (pink), who or what takes part and in what capacity (yellow), what you describe the same way many times (blue), and who and what plays the roles (green).
5. The areas of your work, as a taxonomy of concepts, and the things that fall into each.
6. The links and details between them, and how many each record has.
7. Terms from open vocabularies such as SKOS, PROV-O and ORG you want to reuse.
8. Made-up sample records, with one broken on purpose for each rule.
9. Write the files, check them, and open them.

The colours are the four archetypes of modelling in colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML* (Prentice Hall, 1999). They are a help, never a requirement. An archetype says in advance which links, details and rules a kind of thing usually needs, so for a thing that has one the wizard adds those as warnings for you.

The wizard writes two files in the workspace: `pantry-rota.ttl`, the ontology and its rules, and `pantry-rota-records.ttl`, the sample records. [docs/wizard.md](docs/wizard.md) explains every step and its answer.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pantry-rules-dark.png">
  <img src="docs/images/pantry-rules.png" alt="The pantry rota's rules, each said in plain words">
</picture>

## Look at and change an ontology

- `prontoview serve FILES` opens Turtle, TriG, N-Triples, N-Quads, RDF/XML and JSON-LD files, or folders of them.
- Add `--edit` to change your own files from the page, in any of those formats but RDF/XML, with a history and undo. What you do not change stays as it was, comments included.
- Open a **graph file**, a file of things and their relationships, to see it drawn, follow it from thing to thing, change it, and check it against the ontology it names ([how](docs/using.md#graph-files)). Or make a new one. A graph cut down to what one reader may see can be marked as a part, and your changes to it handed over as a list, so that a part never replaces the whole.
- Add `--database NAME=URL` to open a graph kept in a database, and save your changes there when you ask ([how](docs/databases.md)). No database is needed.
- Choose **Open from GitHub** in the page's menu to edit an ontology in a GitHub repository and send your change to its owner as a pull request ([how](docs/using.md#proposing-a-change-to-an-ontology-on-github)).
- Change the items of your data with forms built from the ontology's rules. Each change is checked against the rules first, then written to your own file, or sent to whatever owns the data with `--authoring NAME=URL` ([docs/data-authoring.md](docs/data-authoring.md)).
- Add `--workspace FOLDER` to make new files there. **Create**, in the page's **Menu**, starts a vocabulary, a taxonomy, an ontology or a graph.
- Give any term your own colour, tags and a note, and move terms in the picture where you want them. These are kept in a JSON file beside the source, such as `clinic.prontoview.json` beside `clinic.ttl`, and never in the source itself. On a read-only view they are kept in your browser, and **Download my annotations** in the menu saves them as the same file.
- The view fills the window: scroll to move about it, pinch to zoom, and find everything else behind **About**, **View**, **Details** and **Menu**.
- **Table** lists every term with its definition. **Text** turns the picture into lists a keyboard and a screen reader can use. **Map** shows a large ontology as tiles.

A class that has an archetype shows it by colour and in words, and **Add a thing by its archetype** adds a class with its usual rules. Terms an AI app proposed from a document are listed for you to accept or reject one by one.

## Check records against the rules

An ontology is the structure and the rules; data is the records that fill it in. ProntoView keeps the two apart. **Map a data file** on the page, or `--map records.ttl=ontology.ttl` on the command line, reads a file of records against an ontology: how many records of each kind, anything the ontology does not define, and which records break which rule, in plain words.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/pantry-data-dark.png">
  <img src="docs/images/pantry-data.png" alt="The pantry rota's sample records checked against its rules: the two broken on purpose are caught">
</picture>

`prontoview validate FILES` runs every check of the stored standards: the files parse, each standard term exists, the rules are valid SHACL (the W3C language for record rules), the ontology says what it is, no class names more than one archetype, each rule is shown to fail on a record broken on purpose, and the files read back the same in other formats. Add `--robot` with Java installed for the OWL 2 DL checks.

## Publish a view on a website

`prontoview publish FOLDER --source NAME=FILE ...` writes a read-only view of a few small files that any static host can serve, such as GitHub Pages, with no ProntoView running behind it. Add `--map DATA=ONTOLOGY` to show records checked against an ontology's rules, and `--open DATA=data` to open them for people who want the data and not the ontology: facets first, tables with columns, and a page for each item. [Hosting](docs/hosting.md#publishing-a-static-view) has the details.

## For AI agents

[docs/agents.md](docs/agents.md) is written for an agent: the tools, their order, the shape of each answer and the refusals to expect. Every tool also says what it does in its own description.

## The viewer contract

ProntoView owns and publishes the viewer contract: the authoring interface a service serves so that ProntoView can show and edit its records, the format in which the service declares its own vocabulary, the format of its edit cases, and a conformance kit in a fictional example vocabulary. Its source is [contract/source](contract/source), and each release carries the archive with its digest. The contract names no implementer's vocabulary: each implementer declares its own at `GET /v1/vocabulary`, pins the contract version it conforms to and runs its own edit cases through ProntoView. Dromopronto is one implementer, and serves ProntoView's read-only web build at [dromopronto.ai/viewer/](https://dromopronto.ai/viewer/). [docs/worked-example.md](docs/worked-example.md) shows an implementer's records opened and edited, and [docs/hosting.md](docs/hosting.md) how to serve the web build on a site.

## More

Each guide below is also a page of [ProntoView's own site](https://prontoview.dromologue.ai/guides/).

- [docs/introduction.md](docs/introduction.md): an introduction to ontologies: what they are, why agents need them, and the standards.
- [docs/build-your-own.md](docs/build-your-own.md): build your own ontology, in the browser, with an AI app or on your computer.
- [docs/wizard.md](docs/wizard.md): each step of the wizard and its answer.
- [docs/agents.md](docs/agents.md): ProntoView for an AI agent.
- [docs/using.md](docs/using.md): the views, keyboard use and every command.
- [docs/databases.md](docs/databases.md): open a graph from a database, and save your changes there.
- [specs/](specs/README.md): what ProntoView does, one folder per feature area with its stories, requirements, plan, tasks and the tests that show each requirement.
- [.specify/memory/constitution.md](.specify/memory/constitution.md): the rules every change keeps.
- [changes/](changes/): how each change was built and tested.

## Licence

ProntoView is under the Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE). The six ontology skills in `skills/` and the builder's kit in `builder/` are under Creative Commons Attribution 4.0. Sign off each commit with `git commit -s`.
