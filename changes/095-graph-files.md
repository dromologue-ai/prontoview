# 095 Graph files: open, follow, change and save

Tier: large. 28 December 2026. Specs 017-graph-files (new, GF-01 to GF-12), 008-editing (E-01, E-02, E-03 and I-06 modified;
E-04, I-05, V-12 and V-57 reworded). Released as 0.43.0.

## Scope

**Problem.** ProntoView read graph files and could change only Turtle and N-Triples ones, by writing the whole file out
again without its remarks or layout. It refused to write named graphs. A thing with no address could not be opened, the
relationships among the items of the data were drawn one item at a time, and nothing read which ontology a file names.

**Hypothesis.** If a graph is drawn whole from the thing in focus, and each change is cut into the text of the file it
belongs to, then a person can open a graph in any of the W3C's formats, find their way through it, change it and save it, and
the file differs only in what they changed.

**Would be wrong if**: a file opened again after a change lacked the change or anything else; a line the change does not
concern moved; the same graph looked different in two formats; the page and the server gave different answers for one file;
or a change that broke the ontology's rules went by without a word.

**Builds on**: changes 083 (a change written into a file's text, made first for proposals), 012 and 082 (data and its
ontology), 060 to 064 (the diagram), 087 and 088 (drafts, and the readers of JSON-LD and RDF/XML in the browser). It replaces
the decision of change 030 that a file with named graphs is never written.

**The formats.** Turtle, TriG, N-Triples, N-Quads and JSON-LD are read and written; RDF/XML and N3 are read only. All are
open standards or, for N3, an open draft, and no graph database is needed. Property graph formats are left out: no open standard gives
one of their files a meaning that an ontology can check.

## Oracle

One small graph, laid out by hand in each format with remarks, odd spacing and nested things, opened, changed, saved and opened
again (`tests/test_graph_files.py`), and worked by keyboard and mouse in a real browser, on the file and in the browser alone
(`tests/test_graph_page.py`, `tests/browser/graph.cjs`). Random files get random changes, and each result is read back. The
page's answers are compared with the server's for the same file. Planted: a writer that says something else, a statement more
and one fewer, a graph that does not hold the statement, a date that is no date, a property the ontology does not define, a
context elsewhere.

## Specify

Specification 017 with its plan and tasks, the register rows, and the changed requirements of specification 008.

## Ship

`src/prontoview/jsonld.py` cuts a change into JSON-LD; `patch.py` learned graphs, lists and things with no name; the index
holds things with no name under addresses of its own and each source's graphs and the ontology it names. In the page,
`graphedit.ts` holds the forms, `unnamed.ts` the names of things that have none, and `write.ts` the five formats. An index made by an
earlier version is made again when its source is next opened.

Lessons, each now held by a test:

- **Two readers of one graph drift apart.** The server's table left out a value with no name that the page's table showed. The
  two are now compared over the same files, answer by answer.
- **A remark belongs to what follows it only sometimes.** Taking out the last property of a thing took the remark on the line
  before it too. A remark is now left where it stands.
- **A library's silence is not agreement.** The Turtle writer was given the file's own address to write short, and it passes
  over `file:` addresses without saying so, so a download named the file it came from. The addresses are now made
  short before the writer sees them, and a test reads each download from another place.
- **Passing over is safer than cutting out.** The code scanner in CI found that remarks were cut from an RDF/XML file's text before
  its first tag was looked for, and a cut can join two pieces into a remark that was never there. Only short names were read from
  the result, so no page could be harmed, but it could have read a wrong one. The reader now steps over what comes before the tag.
- **Data with no ontology open was told that every property it uses is not defined.** Nothing is said to be undefined until
  there is an ontology to define it.

**Verdict.** Read on 30 December 2026; released as 0.43.0 at 18:58 UTC on 28 December. The main hypothesis held: a
file changed and saved differs only in what the person changed, in every format that is written, in the release's run
of 667 tests and again in the 76 tests of `tests/test_graph_files.py` and `tests/test_graph_page.py` on the main
branch at 0.48.0. Three faults did reach the release and were found while change 098 was built: a drawing made again
lost the keyboard's place, a draft drew the ontology a graph names as one of its things, and a graph cut down for one
reader could be saved over the whole. All three were mended in 0.45.0, each with a test. Change 098 is the Scope that
came of this.
