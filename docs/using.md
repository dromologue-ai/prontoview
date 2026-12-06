# Using ProntoView

## Sources

A source is what ProntoView opens. It can be any of these:
- an RDF file in Turtle, N-Triples, N-Quads, TriG, RDF/XML, JSON-LD or N3, optionally gzip-compressed;
- a folder of such files;
- a Pronto framework folder, given with `--pronto`.

Give several sources at once and pick between them at the top of the page. A Pronto framework folder shows its active authoring revision, so after an edit you see the record as Pronto saved it.

The index of each source is kept in `~/.cache/prontoview`, or in the folder named by `--cache` or `PRONTOVIEW_CACHE`. Each index is named by the digest of the source's content, so a changed file gets a new index and an unchanged one is reused.

## The views

**Search** matches labels, synonyms, local names and definitions as you type. Use the arrow keys to move through the results and Enter to open one.

**The hierarchy** is the class, property or concept tree. It covers subclasses, subproperties, broader and narrower concepts, and Pronto's disciplines, practices and tests. Children load a page at a time. A term with more than one parent shows how many other parents it has.

**The focus view** puts one term at the centre. Its parents sit above, its children below, its outgoing relations on the right and its incoming relations on the left. Each relation is one group. A group of more than ten opens into ranges named by their first and last labels, at most three levels deep, and then lists its members a page at a time. Click any term to make it the focus. The trail above the view takes you back.

**The map** shows one level of the hierarchy as tiles, each sized by the number of terms under it. Drag to pan, scroll to zoom, and open a tile to see the level inside it.

**The detail panel** shows every statement about the focus, the shapes that constrain it, and its provenance, meaning where it came from. For a Pronto record in an editable source, the panel also offers a form for each operation Pronto allows on that kind of record.

**Show as text** swaps the focus view or the map for its text version. The text version lists the same entries as the picture, as buttons. **High contrast** raises the contrast of the whole page.

## Editing your own ontology

Start ProntoView with `--edit` to change the Turtle (`.ttl`) or N-Triples (`.nt`) files you give it:

```sh
prontoview serve my-ontology.ttl --edit
```

The detail panel then offers, for any named term, a Remove button beside each statement, a form to add a statement, a form to add a new term with its label, type and parent, and Undo. Each change is checked and written to the file at once. A change that cannot be made, such as removing a statement that is not there, leaves the file as it was and says why. If the file changed since you opened the term, the change is refused, so two changes never overwrite each other.

The file is written back in one normal form: Turtle with the file's own prefixes, statements in their original order, new ones after the last statement about the same term. Comments and layout are not kept, so the first change keeps a copy of the file as it was. Each change is kept in a history in the cache folder, and the last change can be undone.

Statements about anonymous (blank) nodes are shown but not edited. Other RDF formats open read-only. Pronto records are never edited this way: they go through Pronto's own authoring service, as described above.

## From a model harness, over MCP

Every reading and every edit the page offers is also offered to a model harness, such as Claude Code or Claude Desktop, through the Model Context Protocol (MCP). `prontoview mcp` takes the same sources and options as `serve` and talks over its standard input and output, so only the harness that started it can reach it. It opens no network port. For example, in a harness's MCP configuration:

```json
{
  "mcpServers": {
    "prontoview": {
      "command": "prontoview",
      "args": ["mcp", "/path/to/my-ontology.ttl", "--edit"]
    }
  }
}
```

For a Pronto framework, add `"--pronto", "/path/to/framework", "--authoring", "http://127.0.0.1:8092"` and set `PRONTO_AUTHOR_TOKEN` in the server's environment.

The tools are as follows.

| Tool | What it does |
|---|---|
| `list_sources` | The open sources, and whether each can be changed |
| `search` | Find terms by label, synonym or identifier |
| `describe_term` | One term's statements, shapes and provenance |
| `neighbours` | The terms around one term, grouped by relation |
| `children` | The hierarchy below a term, or its top |
| `file_history` | A file's revision and its changes |
| `change_file` | Add and remove statements as one change against a revision |
| `undo_file_change` | Undo the last change |
| `list_operations` | The operations Pronto's contract offers on Pronto records |
| `pronto_record` | A Pronto record's inputs for each operation |
| `apply_pronto_operation` | Apply one operation through Pronto's authoring service |

Read-only tools are marked as such, so a harness can ask before running the others. Without `--edit`, the file tools refuse to change anything. Text from a source is returned as data.

## Commands

| Command | What it does |
|---|---|
| `prontoview serve SOURCE... [--pronto FOLDER] [--authoring URL] [--edit] [--read-only]` | Open sources and serve the page on the loopback address |
| `prontoview mcp SOURCE... [--pronto FOLDER] [--authoring URL] [--edit] [--read-only]` | Serve the same readings and edits to a model harness over MCP, on standard input and output |
| `prontoview index SOURCE` | Build or check a source's index and print its size and timings |
| `prontoview bench SOURCE` | Measure the budgets on a source; exits non-zero when one is exceeded |
| `prontoview conformance [--pronto CHECKOUT] [--large FILE]` | Run the pinned contract's conformance kit |
| `prontoview contract` | Show the pinned contract |

## Security

The server listens only on 127.0.0.1. It needs the session token from the address it printed, which the page then keeps in a same-site cookie. A change must come from ProntoView's own page. The page loads scripts only from the server, and it shows source text as text, never as markup. Credentials for Pronto's authoring service are read from your environment and never stored. A file is changed only when you start ProntoView with `--edit`. The MCP server has no network port.
