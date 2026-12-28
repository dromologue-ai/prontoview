# Implementation plan: graph files

**Spec**: [spec.md](spec.md) | **Changes**: 095, 098

## Summary

The server's index and the page's own reader learn things with no name and named graphs. One more drawing, of the data,
uses the diagram the ontology's views use. A change is cut into the text of the file it belongs to, then read back.

Change 098 adds three things on that base. A graph can be made empty, and marked as a part of a larger one. The history
of a file, which undo already kept, is summed into the statements added and removed. A graph in a database is copied into
the cache, where all of this works on it as on a file, and that sum is what the database is sent.

## Technical context

**Language and version**: Python 3.11+ for the server, TypeScript for the page
**Primary dependencies**: none new; pyoxigraph reads every format, N3.js and the readers of change 088 do in the browser
**Storage**: the file itself, with its history in the cache folder; drafts in the browser (spec 008); a database that whoever runs ProntoView names
**Testing**: pytest and Playwright; the same graph in five formats in `tests/graph_files.py`, and random files
**Performance goals**: the budgets of spec 004 do not move
**Constraints**: hosted and published views stay read-only; the viewer contract does not change
**Scale**: files of one's own up to the size drafts have; larger ones are read as any source is

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each requirement has its test, with planted defects |
| II. The contract is ours | Not touched; a records source is still changed only by its implementer's service |
| III. Local first and closed by default | A file is changed only with `--edit`; nothing a file names is fetched. Amended by change 098: a graph may be kept in a database named at the start, and its changes sent there when a person asks |
| IV. Source text is data | Names and values are drawn as text |
| V. Text twin, WCAG 2.2 AA | The Graph view has the words, keys and focus of the other drawings |
| VI. Measured | The benchmark runs over the new index |
| VII. Read-only hosts | A host offers no form and takes no change, and has no database |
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
- **A mark uses vocabularies that exist** (VoID and Dublin Core), so that another tool can read and write it. Both statements are
  needed, since many datasets list their subsets and are whole.
- **The database is sent changes, not a graph.** Replacing a graph is simpler, and would delete whatever a part was cut down
  from, and whatever somebody else added meanwhile. So the page has no way to do it.
- **One request that looks before it changes.** SPARQL 1.1 has no way to say "only if this is still so" but the `WHERE` of an
  update. Naming there every statement to be removed makes a change that no longer fits do nothing, without a lock.
- **A copy, read whole.** Asking the database for each view would tie every view to its speed and to what it answers. A graph of
  up to 512 MB is copied; a larger one is refused, and is better cut down first.
- **A stand-in database in the tests, and a real one by hand.** The stand-in is another process that answers the protocol and can
  be told to fail in each way. The same steps were run against Apache Jena Fuseki 6.4.0 before the change was released.

## Project structure

- Owns: `src/prontoview/handover.py`, `src/prontoview/database.py`, `client/src/handover.ts`, `docs/databases.md`,
  `tests/test_graph_handover.py`, `tests/test_graph_handover_page.py`, `tests/database_stand_in.py`,
  `tests/browser/handover.cjs`, `src/prontoview/jsonld.py`, `client/src/graphedit.ts`, `client/src/unnamed.ts`, `client/src/write.ts`,
  `tests/graph_files.py`, `tests/test_graph_files.py`, `tests/test_graph_page.py`, `tests/browser/graph.cjs`,
  `tests/browser/graph-named.cjs`.
- Uses: `src/prontoview/patch.py` and `src/prontoview/editing.py` (spec 008), `src/prontoview/index.py` (spec 004),
  `src/prontoview/diagram.py` and `client/src/diagram.ts` (spec 005), `client/src/local.ts` (spec 008).
