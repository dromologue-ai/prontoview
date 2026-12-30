# 098 New graphs, parts of a graph, and a graph kept in a database

Tier: large. 28 December 2026. Specs 017-graph-files (GF-13 to GF-19 new, GF-02 reworded), 005-views-and-layout (V-49 extended),
008-editing (V-12 reworded), 010-mcp-server (MCP-02 and MCP-04 extended),
011-hosted-and-published-views (R-06 extended). Constitution 2.5.0. Released as 0.45.0.

## Scope

**Problem.** Change 095 opened, changed and saved a graph that was already there. A person could not start one. A graph cut
down to what one reader may see looked like any other, so it could be saved over the whole graph and delete what had been cut out.
And a graph kept in a database had to be taken out to a file and put back by hand.

**Hypothesis.** If a part says that it is one, and what leaves ProntoView is the statements added and removed and never the graph,
then a person can work on a part, in a file or from a database, and the whole graph gains their changes and loses nothing else.

**Would be wrong if**: a change to a part took the mark away; the list of changes, applied to the whole graph, gave anything but
the whole graph with those changes; a save to a database that could not be made whole was made in part; a database was told
anything before a person asked; or a sign-in was written to disk, shown, or sent to another address.

**Builds on**: change 095 (graph files, and the history each file has), change 083 (a sign-in held in memory alone), and changes
087 and 088 (drafts in the browser).

**Principle III moves.** It said that a person's files go nowhere unless they publish them. It now also says that whoever runs
ProntoView may name a database, and that a person's changes are sent to it when they ask. Files work as before with none, and
principle VII is as it was: a hosted page has no database.

## Oracle

`tests/test_graph_handover.py` applies the list of changes to the whole graph with another SPARQL engine, after hand-written and
random changes, and works a graph in `tests/database_stand_in.py`, a database in a process of its own that can be told to fail.
`tests/test_graph_handover_page.py` does the same in a real browser, on a file, in a draft and against that database, and holds the
browser's answers equal to the server's. Planted: a change that removes the mark, a dataset with subsets and no reader, a
database that gives too little, one that says yes and changes nothing, one that sends ProntoView elsewhere, a statement somebody
else removed meanwhile, and a list that leaves a statement out. The same steps were run by hand against Apache Jena Fuseki 6.4.0.

## Specify

The requirements above with their plan and tasks, the register rows, the constitution, and a new guide, `docs/databases.md`. The
guide gives the only three requests a database must answer, and a test holds it to what is sent.

## Ship

`handover.py` reads the mark, sums a file's history into the statements added and removed, and writes them as SPARQL 1.1 Update.
`database.py` reads a graph into the cache and sends that sum back. In the page, `handover.ts` puts both in the About panel. The
index knows VoID's terms, so an index made by an earlier version is made again when its source is next opened.

Lessons, each now held by a test:

- **A drawing made again took the keyboard's place with it.** A test of change 095 stalled about one run in nine, when a key was
  pressed between a drawing and the next. A person who moves by keyboard met the same thing: after each press of Enter
  the place was lost, and Tab started again from the top. The drawing and its words now give the keyboard back to the term it was
  on, and the test asks for that. Sixty runs, four at a time, then passed.
- **A database writes numbers its own way.** One that keeps `1.50` as `1.5` seemed to have lost the change. Numbers are now
  compared by what they mean.
- **Two statements, and not one, make a mark.** Many datasets list their subsets and are whole. Only one that also names a reader is
  a part.
- **A graph drew the ontology it names as one of its own things.** In a draft, the ontology's address stood among the people
  and ships. The page now asks the ontology's source what it is.
- **A check can outlive what it checks.** The daily check of the hosted page asked which release was served, and then took
  sixteen minutes to install its browser. The host took a new release meanwhile, so the page was held to the wrong one and failed. The
  release is now found just before the check and again after a failure, and the check runs again only if the release moved.

**Verdict.** Read on 30 December 2026; released as 0.45.0 at 20:40 UTC on 28 December. The hypothesis held. The
release's 749 tests passed, and the tests of `tests/test_graph_handover.py` and `tests/test_graph_handover_page.py`
pass again on the main branch at 0.48.0: the list of changes, applied to the whole graph by another engine, gives the
whole graph with those changes and nothing else, and a save that cannot be made whole is not made. The same steps
passed by hand against Apache Jena Fuseki before the release. None of the things that would have shown the change
wrong has been seen, and no issue has been reported. A graph kept in anybody's own database has not yet been worked
on; a database that asks for each person's own sign-in, task T015 of spec 017, is the next Scope if one is wanted.
