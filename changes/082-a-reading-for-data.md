# 082 A reading for data

Tier: large. 27 December 2026. Specs 015-data-reading (new, D-01 to D-09), 013-questions-and-facets (Q-09), 005-views-and-layout
(V-53, V-54; V-51 changed) and 011-hosted-and-published-views (H-01 changed). Released as 0.33.0.

## Scope

**Problem.** The page is made for a person who reads or builds an ontology. Data structured by an ontology also has
readers who will not look at the ontology, and for them, on release 0.32.0:

- the first screen is a diagram of classes, with Build your own and Create beside it;
- the table of a class has three columns, Item, Class and Description, which are the same or empty in most rows;
- an item's panel is a list of statements under property names, and what links to it from elsewhere is only in the picture;
- the answer to a question is added below the list of questions, without the focus, so with a dozen questions a person
  may choose one and see nothing happen.

Two layout defects made this worse for every reader. Opening "Start points and tags" at 1,400 by 900 moved the diagram
from 401 pixels down the page to 756, and left the buttons beside it half way down. The layout's height allowed for a
fixed 250 pixels above it, so the first drawing ran to 1,151 pixels in a window of 900, and in the data layer the focus
was drawn at 924, below the window.

**Hypothesis.** If a publisher can say that a source opens as data, and the page then shows the facets, tables with the
columns the shapes order, and a page for each item with its links gathered under labels, all from what the source already
states, then a reader finds, reads and follows items without meeting the ontology, and no other source changes.

**In.** The option `--open NAME=data` for serve, publish and hosts; the facets page, the table and the item's page; an answer in
the place of the list, in every source; the two layout defects. **Out.** Any word, status or view for one subject; new
editing; the ontology reading, but for the answers and the layout.

**Success.** The acceptance tests pass at 1,400 by 900 and 390 by 844. **Kill.** If a source with no option opened
differently, or a label had to be made up for a subject rather than read from the source.

## Oracle

`tests/garden.py` is a fictional botanic garden with eight facets, a class whose shapes are written out of their order, a
class with none, a link stated from one end only, and a bed that holds 44 plants. `tests/test_data_reading.py` tests the answers and
drives the page with `tests/browser/data.cjs`. Every acceptance test was run against 0.32.0 and fails there.

Planted: a property that is the same in every row (left out of the columns); heights that sort differently as words; a
sort, a filter and an option that name nothing; 205 classes larger than the one counted; a remark holding `<b>`; budgets
that cannot be met. The server and a published site are read page by page and must say the same.

`tests/browser/extensions.cjs` now goes back to the list before it chooses another question, since the answer takes its place.

## Specify

Spec 015 is new. Q-09 says where an answer is shown. V-53 and V-54 say where the view ends and how the start points open,
and V-51 no longer says the pane is nearly as tall as the window. H-01 names the option.

## Ship

- `src/prontoview/data.py` works out the table and the page; `client/src/tabular.ts` does the same for a published
  source; `client/src/data.ts` shows them. No new API path: a host may allow only the paths it knows.
- On the large fixture, 1,050,408 statements with a class of 200,000 items, the first version of the table took 1.8 seconds
  every time it was drawn. What is worked out about a class is now kept with the index: the slowest first sort measured
  4.7 seconds, and drawing or sorting again 0.42 seconds at the 95th percentile. The bench holds both, and an item's page, to budgets.
- On a published site of 200,000 statements a table opened in 93 ms, sorted in 80 ms, and an item opened in 57 ms.
- A release carries the latest published ontology skills (change 075), so two are taken at 1.2.1.
- The README's pictures are taken again, in a window the size of the picture, since the view now ends at the window's foot.
- The page's layout is measured, not assumed: a script sets how far down the page the view starts, and the style sheet
  gives it what is left of the window.

**Lessons.**

- A height written as the window less a guess holds only until something is added above. The test now measures where the
  view ends and whether the first focus is in the window, in both layers.
- The index's summary keeps the 200 largest classes, which was enough for a summary and wrong for a count shown under a
  facet: a small class in a large source read as empty. Facets now count every class.

**Verdict.** Read on 29 December 2026; released as 0.33.0 at 19:31 UTC on 27 December. The hypothesis held as far as its
success signal reaches. The 463 tests of the release passed before it was published, those of this change among them, and
the 31 tests of `tests/test_data_reading.py` pass again on the main branch at 0.45.0, after later changes to the same page.
Neither kill condition arose: a source with no option still opens as before, and every label comes from the source or from
the words of its own names. No issue has been reported against the release. What the tests cannot say is whether readers
who do not know the ontology find what they came for; no use by such readers has been observed. The next Scope, if one is
wanted, starts from watching one of them.
