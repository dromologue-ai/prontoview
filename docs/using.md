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

## Commands

| Command | What it does |
|---|---|
| `prontoview serve SOURCE... [--pronto FOLDER] [--authoring URL] [--read-only]` | Open sources and serve the page on the loopback address |
| `prontoview index SOURCE` | Build or check a source's index and print its size and timings |
| `prontoview bench SOURCE` | Measure the budgets on a source; exits non-zero when one is exceeded |
| `prontoview conformance [--pronto CHECKOUT] [--large FILE]` | Run the pinned contract's conformance kit |
| `prontoview contract` | Show the pinned contract |

## Security

The server listens only on 127.0.0.1. It needs the session token from the address it printed, which the page then keeps in a same-site cookie. A change must come from ProntoView's own page. The page loads scripts only from the server, and it shows source text as text, never as markup. Credentials for Pronto's authoring service are read from your environment and never stored.
