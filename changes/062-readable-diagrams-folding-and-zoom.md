# 062 Readable diagrams: folding, tree layout and zoom

Tier: medium. 18 December 2026. Spec 005-views-and-layout (V-50 added; user story 9 gains two scenarios). Released as 0.25.2.

## Scope

Makes the VOWL and UML diagrams of change 060 readable on a large ontology. Drawn on a made-up ontology of some 3,800 terms, the diagrams of 0.25.0 put up to 80 terms on the screen at once in a force layout: a class with 37 subclasses sat in a knot of crossing lines, names were drawn at about two thirds of life size, and a turn of the mouse wheel zoomed by so little that reading a part of the picture took many turns.

- **Folding.** A diagram is drawn a level at a time. In the hierarchy and the vocabulary a parent's children are folded away under a + sign on the parent, save the parents on the way from the top to the focus, which start open. In the links and the rules, which are no tree, a term's + shows the terms joined to it that are not yet in sight, so the picture unfolds outward from the focus, or from both ends of a focused link. The − sign folds them away again. A term joined only to folded terms, such as a datatype, is folded with them. Each sign is a button with its meaning in words; the text twin has the same buttons and says how many terms are folded away. **Unfold all** draws everything, and pressed again folds back to the way to the focus.
- **Layout.** The hierarchy and the vocabulary are laid out as trees from the top down. A wide family wraps onto further rows; each row leaves a gap under the parent for the trunk of lines to the rows below, and each line runs up from its child, through its label, along a bar to the trunk, so a family's lines share one trunk and cross no shape. The links and the rules go round the term they unfold from in rings, with the labels of each line stacked just inside the term it reaches. Both replace the force layout, so the same graph is still drawn the same way each time.
- **Names.** A VOWL class's name is broken over up to three lines inside its circle, so the circle stays small and the name large.
- **First view.** The whole diagram when its names can be read at that size; otherwise the focus and the terms round it, at life size. Until the person moves the view, it is fitted again when the pane settles to its size.
- **Zoom.** Zoom in and Zoom out beside Fit, and the + and − keys on the diagram, enlarge or shrink the view by half again, centred on the term last pointed at or reached by keyboard, else the focus. A notch of the mouse wheel zooms by the same step; a touchpad's many small turns add up to it.

Would be wrong if: a parent off the way to the focus were drawn open at the start; a sign changed the picture but not its text, or the text but not the picture; or a zoom moved the chosen term out of the middle of the view.

Builds on: change 060. Extends: `client/src/diagram.ts`, `client/src/main.ts`, `src/prontoview/static/`, `docs/using.md`, `tests/conftest.py`. Nothing on the server changes, so the server and a draft fold alike.

## Oracle

- `tests/test_perspectives.py::test_a_tree_opens_folded_below_the_focus_and_unfolds_by_its_signs`, on the new fixture `tests/vowl/deep.ttl` (a garden of three levels): in VOWL and in UML, the diagram opens with Plant, Tree and Flower in sight, Tree's and Flower's + named in words, the twin saying three terms are folded away; + shows each family, drawn below its parent. Planted defect: drawing every term at the start puts Oak, Ash and Rose in sight, which the check of what is in sight at the start refuses.
- `::test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft`: − by keyboard folds a parent's children away and the twin's button shows them again, the twin counting what is folded; Unfold all opens every sign; two presses of Zoom in narrow the view by 2.25 and one press of Zoom out widens it by 1.5, centred on the term chosen by keyboard. The sixteen drawings it already compared, server against draft, are drawn unfolded.
- `tests/test_vowl.py::test_the_page_draws_vowl_from_the_server_and_from_a_draft`: the links of Order open with Order's own links only, a class beyond them showing its +, and all of them after Unfold all.
- `tests/test_page.py::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`: unchanged, and holds the first view still across Reset layout.
- `tests/conftest.py`: a run fails when any test leaves a `*.prontoview.json` marks file beside the tests. Planted defect: serving `tests/vowl/shop.ttl` itself, as the VOWL page test did, fails the run with the file named.

## Lessons

- Laying the first view out from the size of the pane, rather than from the size of the picture alone, made it depend on when the pane was measured: the page test of a reset found the view eight pixels lower after Reset layout at 1024 by 700, because the bar above the diagram had settled since the first drawing. The view is now fitted again when the pane changes size, until the person moves it.
- The default centre of the first view had been the term last chosen, so a reset after a drag opened round the dragged term. The first view now always centres on the focus; the term last chosen is only the centre of zoom.
- Folding by subclass in the links perspective hid nearly the whole picture, because the classes there hang from parents the links perspective does not draw. A link is never a parent, so the links and the rules unfold by what is joined to what instead.

- The VOWL page test served its fixture from the repository, so the page wrote a marks file beside it, which a commit then picked up. The test now serves a copy, as the perspectives test already did, and the run fails if any test leaves such a file in the tests folder, so the next one is caught where it is made.

## Specify

Spec 005: user story 9 scenarios 6 and 7, V-50 with its acceptance row, task T023; the register in `specs/README.md` lists V-50. `docs/using.md` describes folding and zoom.

## Ship

Released as 0.25.2, a patch: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to it. `npm run build` rebuilt the page. The whole suite was run before pushing.
