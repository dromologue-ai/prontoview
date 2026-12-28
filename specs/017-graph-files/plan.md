# Implementation plan: graph files

**Spec**: [spec.md](spec.md) | **Changes**: 095

## Summary

The server's index and the page's own reader learn things with no name and named graphs. One more drawing, of the data,
uses the diagram the ontology's views use. A change is cut into the text of the file it belongs to, then read back.

## Technical context

**Language and version**: Python 3.11+ for the server, TypeScript for the page
**Primary dependencies**: none new; pyoxigraph reads every format, N3.js and the readers of change 088 do in the browser
**Storage**: the file itself, with its history in the cache folder; drafts in the browser (spec 008)
**Testing**: pytest and Playwright; the same graph in five formats in `tests/graph_files.py`, and random files
**Performance goals**: the budgets of spec 004 do not move
**Constraints**: hosted and published views stay read-only; the viewer contract does not change
**Scale**: files of one's own up to the size drafts have; larger ones are read as any source is

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each requirement has its test, with planted defects |
| II. The contract is ours | Not touched; a records source is still changed only by its implementer's service |
| III. Local first and closed by default | A file is changed only with `--edit`; nothing a file names is fetched |
| IV. Source text is data | Names and values are drawn as text |
| V. Text twin, WCAG 2.2 AA | The Graph view has the words, keys and focus of the other drawings |
| VI. Measured | The benchmark runs over the new index |
| VII. Read-only hosts | A host offers no form and takes no change |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | Five W3C formats and no new dependency |
| X. Released from main | Unchanged |

## Decisions

- **The formats are the W3C's five for RDF.** They say the same thing in five ways, so one set of views and checks serves
  them all, and an ontology can be named and checked. Property graph formats were set aside: the ISO standard for them, GQL,
  defines a query language and not a file format; GraphML and CSV have no agreed way to say what a property means.
- **A change is cut into the file's text**, and never made by writing the whole graph out afresh, which would keep what the
  file says and lose its remarks, order and short names. The cost is a reader of each layout; it is held to the parser's own
  reading statement by statement, and any disagreement stops it.
- **JSON-LD is refused rather than rewritten** where a change has no place in its text, since the layout of a JSON-LD file is
  often what another program reads.
- **A thing that does not comply is told, not refused.** The forms for an item of an ontology (I-02) refuse a breach; a graph
  is also where a person starts from something broken and mends it.
- **A thing with no name is called by its place in the file.** The file says nothing else to call it by, and giving it an
  address would change what the file says.

## Project structure

- Owns: `src/prontoview/jsonld.py`, `client/src/graphedit.ts`, `client/src/unnamed.ts`, `client/src/write.ts`,
  `tests/graph_files.py`, `tests/test_graph_files.py`, `tests/test_graph_page.py`, `tests/browser/graph.cjs`,
  `tests/browser/graph-named.cjs`.
- Uses: `src/prontoview/patch.py` and `src/prontoview/editing.py` (spec 008), `src/prontoview/index.py` (spec 004),
  `src/prontoview/diagram.py` and `client/src/diagram.ts` (spec 005), `client/src/local.ts` (spec 008).
