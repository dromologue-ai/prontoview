# 048 A focus answered late is dropped

Tier: small. 17 December 2026. Spec 005-views-and-layout (V-18 changed, evidence added). Not yet released.

## Scope

Makes true that the page never draws an older focus over a newer one. When a source opens, the page asks for its start point; if the person opens a term before that answer arrives, the late answer used to redraw the detail panel anyway. When the start point was the same term the person opened, the redraw quietly closed any form they had begun in it. This is the race behind the intermittent failure of `tests/test_items.py::test_the_page_edits_an_item_through_its_owner` in continuous integration: it failed about one run in nine on an idle machine, each time waiting 90 seconds for a form that had been closed under it.

The page now numbers each focus it asks for and draws an answer only if no later focus has been asked. The detail panel carries `aria-busy="true"` from the moment a focus is asked until the last one asked is drawn, which tells assistive technology the panel is changing and gives a test an exact moment to wait for. The browser tests that open a term and then act on its panel (`items.cjs`, `rules.cjs`, `fileedit.cjs`) now wait for the panel to be drawn for their own request, rather than for a term name that may already be showing.

Would be wrong if: a start point answered late replaced the term the person opened, the panel stayed busy after its last focus was drawn, or the item-editing test still failed intermittently.

Builds on: change 046. Extends: `client/src/main.ts`, `tests/browser/items.cjs`, `tests/browser/rules.cjs`, `tests/browser/fileedit.cjs`.

## Oracle

`tests/test_extensions.py::test_a_focus_answered_late_does_not_draw_over_a_later_one`: with a planted two-second delay on every focus but Bea's, the source's start point is asked for first and answered last. The person opens Bea; three seconds later Bea is still shown and her panel is the one first drawn for her. With the check that drops a late answer taken out, the test reads red, the start point having been drawn over Bea.

The item-editing test, run 40 times in a row on one machine after the change, passed every time; before it, the same loop failed about one run in nine.

## Specify

Spec 005: V-18 states that a late answer never replaces a later focus and that the panel is busy until the last focus is drawn; its acceptance row cites the new test.

## Ship

Not released on its own; it goes out with the next version.
