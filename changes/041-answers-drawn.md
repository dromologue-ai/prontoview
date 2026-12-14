# 041 A question's answer drawn as a table, heat map or diagram

Tier: small. 14 December 2026. Released with changes 038 to 040 and 042 to 045 as 0.18.0. Spec 013-questions-and-facets (Q-04 to Q-06 added).

## Scope

Makes true that an answer whose shape is a grid of numbers or a set of arrows is drawn so, and that a person who cannot see the drawing reads the same answer. A question's `dcterms:type` says "table", "heat map" or "diagram". A heat map shades five steps and writes each number in its cell; a diagram lays its terms out in layers and lists every arrow as text. Every drawing keeps its table. A class or property that names a question with `rdfs:seeAlso`, or that a question is about, offers it in its detail panel, and an item offers the questions about its classes.

Drawings use attributes and classes, not inline styles, so the page's content security policy is unchanged.

Would be wrong if: a drawing had no table, a heat map's numbers were only colour, a diagram's arrows could not be read as text, or an answer too narrow for its drawing failed instead of showing its table.

Builds on: change 040. Extends: `client/src/readings.ts`, `client/src/main.ts`, `src/prontoview/static/app.css`.

## Oracle

`tests/test_extensions.py::test_the_page_offers_every_new_reading`: the heat map's three numbers as text and its three table rows; the diagram's three terms and two arrows listed; a term's detail offering the question about its class. `tests/test_readings.py::test_a_term_offers_the_questions_about_it_and_an_unknown_question_is_not_found` (an item of a class with no question is offered none).

## Specify

Spec 013: Q-04 to Q-06 with their acceptance rows; task T006.

## Ship

Released in 0.18.0.
