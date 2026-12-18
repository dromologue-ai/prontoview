# 064 Zoom in sight, and a better first view

Tier: small. 18 December 2026. Spec 005-views-and-layout (V-51 added). Released as 0.25.5.

## Scope

Follows change 062 after a second look at the diagrams on the published example and on a made-up ontology of some 3,800 terms. Four things still made them hard to read or use.

- **The zoom buttons were easy to miss.** They were two small buttons among the others above the picture, and out of sight once the page was scrolled down to it. They now sit on the top right corner of the picture itself, large, as a map's do.
- **The pane was short.** The diagram had a fixed least height of 420 pixels whatever the window. It is now nearly as tall as the window.
- **The first view started on a borrowed class.** The first top of the hierarchy was chosen, and in both examples that was a class from another ontology (PROV's Activity, DCAT's Dataset) with many of the source's classes under it, so the links of the first view were empty and the hierarchy a wide fan. The first view now starts on the first top of the source's own, or where every top is borrowed, on the first of its children that is the source's own.
- **Pictures that were only the focus.** Where the focus is joined to nothing in the links or the rules, the busiest term now opens in its place. A term joined to nothing at all is packed with the trees, the tree that holds the focus first, in rows about as wide as the whole is tall, rather than left in a row of its own far below.

The least size the first view is drawn at moves from life size to nine tenths, so a small diagram is shown whole.

Would be wrong if: the zoom buttons were hidden or outside the picture, or the first view started on a class the source only borrows while it has one of its own.

Builds on: change 062. Extends: `client/src/diagram.ts`, `client/src/main.ts`, `src/prontoview/static/`, `docs/using.md`.

## Oracle

- `tests/test_perspectives.py::test_a_tree_opens_folded_below_the_focus_and_unfolds_by_its_signs`: its fixture `tests/vowl/deep.ttl` now puts Plant under PROV's Entity. In VOWL and UML the first view is on Plant with Entity drawn above it, and the zoom buttons lie inside the picture. Planted defect: starting on the first top puts Entity in focus, which the test refuses.
- `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft` still zooms by the same buttons, now on the picture.

## Lessons

- A check of the diagrams on a local build is not a check of what a reader sees. A host that serves ProntoView takes a release only when it pulls it, so a host can still serve an older page after a release; the published example on the project's own site was current. Before saying a release is in use, look at the page a reader opens, not only at the release.

- Starting on a term of the source's own takes one more question of the server, so the first focus arrives a little later. The perspectives browser test acted as soon as the first diagram was drawn; when the focus then arrived, the diagram was drawn again round it, the folds started afresh, and the test's fold was lost, two runs in six under load. The test, and the folding test, now wait until the detail and the diagram both say they are no longer busy, the signal change 061 added; the same runs then passed five times in five.

## Specify

Spec 005: V-51 with its acceptance row and task T025; the register in `specs/README.md` lists it. `docs/using.md` says where the zoom buttons are.

## Ship

Released as 0.25.5: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to it. `npm run build` rebuilt the page; `tools/builder_kit.py --lock` relocked the skills. The whole suite was run before pushing.
