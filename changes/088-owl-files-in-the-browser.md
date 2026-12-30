# 088 OWL files in the browser; release 0.38.0

Tier: medium. 28 December 2026. Spec 008-editing (V-56 added, V-12 amended). Releases changes 087 and 089 with it.

## Scope

**Problem.** Many published ontologies are `.owl` files that hold RDF/XML. Open a file on the page took only Turtle and
its relatives, and refused the rest as broken Turtle.

**Hypothesis.** If the page reads RDF/XML and JSON-LD as the server does, a visitor can open the ontology they have,
edit it and download it, with nothing installed.

**Would be wrong if**: a file opened with a statement missing, added or changed; a file cut short opened as if whole; a
file made the page fetch anything or fill the computer's memory; or a visitor who opens no such file waited for the reader.

**Builds on**: change 016 (drafts in the browser), change 087.

## Oracle

`tests/browser/formats.cjs`, judged by `tests/test_drafts.py`, as the requirement's evidence lists. Before this change the
page read only Turtle and its relatives, so it refused every RDF/XML and JSON-LD file here.

## Specify

V-56, its register row and its evidence; V-12 no longer lists the forms itself.

## Ship

`client/src/formats.ts`, built as `static/formats.js` (258 KB) beside the page's own script (312 KB), and loaded on first
need. It joins the web build, its manifest and the official site's record of digests.

Three things the libraries do not do, found by trying them. The RDF/XML one takes a file cut short as whole, and leaves
one short name inside another as it stands, so both are refused before it reads. The JSON-LD one takes time that grows
with the square of the length, so that 10,000 classes took over a minute; a long list is therefore read in parts, and the
same file takes two seconds.

Lesson: compare what was read with the file, statement for statement. Read in parts, an item named only within the file
lost its links to the other parts. A count, or a look at the page, would have passed it; the comparison did not. Such
names are now carried across.

**Verdict.** Read on 30 December 2026; released as 0.38.0 at 12:06 UTC on 28 December. The hypothesis held. RDF/XML
and JSON-LD files are read, compared with the file statement for statement, edited and downloaded in a real browser,
both in the release's run of 545 tests and again on the main branch at 0.48.0. A file cut short is refused, and
nothing is fetched. No issue has been reported. The files tried are the tests' own; a published ontology that uses a
form they lack would be the next thing to learn from.
