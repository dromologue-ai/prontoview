# Build your own ontology

This guide is for anyone who has seen an ontology in ProntoView and wants to make one of their own. You need no
software to start, and no knowledge of ontologies beyond what this page explains.

An **ontology** names the kinds of thing your records hold, such as a shift or a volunteer, how they link to one
another, the details each one carries, and the rules a record must meet. A **vocabulary** is a simpler list of terms
with their definitions, and a **taxonomy** arranges terms from broad to narrow. All three are written as **Turtle**, the
standard text form of an ontology, so any of them opens in ProntoView or in any other ontology tool.

There are three ways to build one. Each ends with Turtle files you keep.

| Way | You need | Best for |
|---|---|---|
| [In the browser](#1-in-the-browser) | Nothing but this page | Starting now, and ontologies of up to thousands of classes |
| [With an AI app](#2-with-an-ai-app) | An AI app that takes Agent Skills, such as Claude | Building from a conversation or from your own documents |
| [On your computer](#3-on-your-computer) | Python 3.11 or later and uv | The wizard, the full set of checks, and files kept in a folder |

On any ProntoView page, **Build your own** in the **Menu** opens these three ways, with ProntoView's own skill to
download and a link to the ontology site for the ontology skills. A site can link straight to it by adding `#build` to
the viewer's address.

## 1. In the browser

What you make here is kept in your browser. If you sign in and save it, a copy is also stored in your Dromopronto account,
so that you can come back to it on any computer. If you do not, it is stored nowhere else, so download it to keep it.

1. Open the [editor](https://prontoview.dromologue.ai/editor/) and choose **Create new**, or on any other ProntoView
   page choose **Build your own** in the **Menu**, then **Create one now**. Pick **Ontology** (or a vocabulary or a taxonomy), give it a
   title, and choose **Create it**. The namespace is the web address every term's identifier starts with. Keep
   `https://example.org/...` while you try things out, and change it to an address your organisation controls before
   you share the file.
2. Add your first class, such as `Shift`, with **Add a class to the ontology**. Give it a definition: one sentence that
   says what counts as a shift.
3. With the class in view, the panel offers forms in words:
   - **Add a subclass**: a narrower kind, such as `Night shift`.
   - **Link it to another class**: what the link says, such as `is staffed by`, and the class it leads to, such as
     `Volunteer`. If the ontology has no class of that name yet, it is made for you.
   - **Give it a detail**: a fact each record carries, such as `start date`, and its kind: text, a number, a whole
     number, a date, yes or no, or a web address.
   - **Add a rule**: what a record must meet, such as a detail that is required, or at most one value.
4. Look at it from every side: the picture, the table, the taxonomy, the text view and the rules. Every change can be
   undone with **Undo the last change**.
5. Choose **Download** in the **Menu**. The format beside it starts as Turtle. Keep the file somewhere safe.
6. Next time, the editor's start page lists your work: choose **Carry on**. On another computer, choose **Open a file**
   and pick the file, or drop it on the page. It also opens OWL files
   saved as RDF/XML (`.owl`, `.rdf`), and JSON-LD, TriG, N-Triples and N-Quads.

Your drafts stay in this browser between visits, but clearing the browser's data removes them. To keep one safe, download
it, or choose **Sign in to save it** under **About**: you sign in with Claude, Google or GitHub, and it is saved in a
Dromopronto account, which is free. Each later change is saved too. On another computer, sign in on the start page and open it
from the list.

## 2. With an AI app

A **skill** is a folder of instructions, in the open Agent Skills format, that teaches an AI app a task. Six ontology
skills take you through the method, and the [ontology site](https://ontology.dromologue.ai/downloads/) publishes them,
always at their latest:

- `create-an-ontology` is the method: it takes you to a tested ontology in seven tasks, with a choice of five
  designs, from a blank page or from the industry ontologies and data models you already use.
- `create-an-ontology-from-documents` draws the terms from a document you already use, such as a form, a procedure
  or a spreadsheet, then builds the ontology from them.
- `test-an-ontology` checks the ontology and says where each fault is and how to fix it.
- `extend-an-ontology`, `map-an-ontology-to-data` and `create-an-agent-skill` add to an ontology you already have, map
  it onto your data, and package part of it as a skill an AI app can use.

Download them from the [ontology site](https://ontology.dromologue.ai/downloads/). ProntoView does not offer a second
copy of them.

ProntoView offers one skill of its own, `prontoview-ontology-wizard.zip`, which tells an app that can run ProntoView on
your computer how to run the wizard with you and show you the result. Download it from **Build your own** on any
ProntoView page, or from the assets of the [latest release](https://github.com/dromologue-ai/prontoview/releases/latest).
Then:

**Claude on the web or in the desktop app.** Open the skills settings (Settings, then Capabilities or Customize, then
Skills), choose to upload a skill, and upload each zip. Start a new conversation and ask: "Build an ontology with me."
On the web, Claude follows the method in the conversation and gives you the Turtle files; open them in ProntoView with
**Open a file**. In the desktop app with ProntoView's MCP server set up (see the
[README](../README.md#set-up-your-ai-app)), Claude runs the wizard and opens the viewer for you.

**Claude Code.** Unzip them into `~/.claude/skills`, or, with ProntoView installed, run
`prontoview skills --install ~/.claude/skills`. Start a new session and ask: "Build an ontology with me using
ProntoView's wizard."

**ChatGPT, GitHub Copilot and other apps.** Upload the zips where the app offers skills, or copy the unzipped folders
into the folder it reads skills from, such as `.github/skills` for Copilot or `.agents/skills` for Codex. The
[README](../README.md#set-up-your-ai-app) gives the steps for each.

A good first request names what your records are for. For example: "Build an ontology with me for a food bank's
volunteer rota. Here is the sign-up form we use." The app asks what questions the records must answer, finds the things
and links, and checks the result against the stored standards.

## 3. On your computer

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), a small installer for Python programs, then
ProntoView:

```sh
uv tool install 'prontoview[validate] @ git+https://github.com/dromologue-ai/prontoview@v0.44.0'
```

Run the wizard. It asks one question at a time, writes the ontology and sample records as you answer, checks them, and
opens them in ProntoView when you finish:

```sh
prontoview wizard my-ontology --workspace ~/ontologies --open
```

To edit a file you already have, open it with editing turned on:

```sh
prontoview serve my-ontology.ttl --edit
```

Every form in the browser works here too, and each change is written to the file, with a history you can undo.
[The wizard](wizard.md) explains every step, and [Using ProntoView](using.md) explains every view and form.

## Share what you made

Check your files before you share them:

```sh
prontoview validate my-ontology.ttl
```

To show it on a website, `prontoview publish` writes a folder that any static file server can serve; see
[Hosting](hosting.md).

## Where to go next

- [The wizard, one question at a time](wizard.md)
- [Using ProntoView: every view and form](using.md)
- [A worked example](worked-example.md)
- [The create-an-ontology method in full](../skills/create-an-ontology/SKILL.md)
