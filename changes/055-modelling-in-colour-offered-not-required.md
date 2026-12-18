# 055 Modelling in colour offered, not required

Tier: medium. 18 December 2026. Spec 009-ontology-builder-and-wizard (O-16 added, O-02 and O-07 changed, acceptance scenario 2.5, task T011). Released as 0.22.0.

## Scope

Makes true that a person can build an ontology without the archetypes of modelling in colour. An ontology is built from nouns, the things the records hold, and verbs, the links between them. Until now the build-an-ontology skill and the wizard found them only by the four colour questions of Peter Coad, Eric Lefebvre and Jeff De Luca, and every class had to name one archetype. The colours are a good way to find the nouns and verbs, but not the only one: a team often has a form, a procedure or a spreadsheet that already holds them.

- **The skill offers a choice.** After the questions are agreed, the build-an-ontology skill (2.3.0) asks the person how to find the nouns and verbs: from a document they supply, in their own words, or by the colour questions. From a document, it collects the nouns the team counts, books, signs or dates as candidate things, the verbs that join two of them as candidate links, and the values a thing carries as candidate details, and proposes each with the passage it came from. The ways mix: a draft from a document can be checked against the colours, and a person can give a colour to some things and not others. A thing names an archetype only where the person agrees, and only a thing that names one carries its usual rules.
- **The wizard has a `way` step.** After `questions`, the wizard asks `way`: `document`, `words` or `colours`, with an optional `source` naming the document, which is written into the ontology's description. `colours` asks the four colour steps as before. `document` and `words` ask one `things` step, in which each thing may name any archetype or none. A step off the chosen way is refused. A thing with no archetype is written with no `arc:archetype` and no usual rules, and is offered the open terms of every archetype. The step numbers and the list of steps follow the way. The `document` way has examples of its own for each step, so the example a person sees fits the things they named.
- **Older wizards carry on.** The `way` step may be skipped. A wizard whose answers predate it goes by colour, and is not asked to choose. Changing the way keeps the answers of the other way, unused.
- **The check allows no archetype.** The kit's meta-shape `arc:ClassFollowsOneArchetype` now holds a class to at most one archetype, not exactly one. A class that names two is still refused.

Would be wrong if: a wizard on the `document` way asked a colour step, or wrote a usual rule for a thing with no archetype; a thing with no archetype failed any check; a class with two archetypes passed; a wizard begun before this change was asked to choose a way or lost an answer; or the skill told the agent that a thing must have an archetype.

Not changed: the page's form still adds a class by archetype, and the hierarchy classifier still proposes an archetype for each class, which the person may now drop. The worked example keeps its colours, as one way of working.

Builds on: changes 020 and 022 (the builder and the wizard), 034 (the kit's home), 049 and 050 (the taxonomy). Extends: `src/prontoview/wizard.py`, `builder/kit/meta-shapes.ttl`, `builder/ontology_check.py`, `skills/build-an-ontology`, `skills/prontoview-ontology-wizard`, `docs/wizard.md`, `docs/agents.md`, `README.md`.

## Oracle

- `tests/test_wizard.py::test_the_things_can_come_from_a_document_with_no_archetype_required`: a harness chooses the `document` way, is offered the three ways, sees the document example, names Shift and Volunteer with no archetype and Venue as a place, and is offered every archetype's terms for Shift. The finished files pass every check; Venue alone names an archetype and alone carries usual rules; the source document is named in the ontology.
- `::test_a_step_off_the_chosen_way_is_refused`: four planted answers (`things` on the colours way, `moments` on the document way, an archetype not in the kit, a way not offered), each refused with what to change and nothing saved.
- `::test_a_wizard_begun_before_the_choice_of_way_carries_on_by_colour`: a wizard with colour answers and no `way` is not asked to choose.
- `::test_the_examples_together_build_an_ontology_that_passes_every_check`, now on both ways, so the docs teach no failure on either.
- `tests/test_builder.py::test_a_class_may_name_no_archetype_but_never_two`: a class with its archetype removed passes `prontoview validate`; one with two is refused with "A class names at most one archetype".
- The existing wizard tests walk the colours way, now one step longer, with the step numbers moved to match.

## Specify

Spec 009: O-16 added, O-02 and O-07 changed, acceptance scenario 5 of user story 2, an edge case, the way as a key entity, SC-02 on both ways, the design in `plan.md`, task T011; the register lists O-16.

## Ship

`tools/builder_kit.py --lock` rewrote the kit's lock for the changed meta-shape, kit README, checker and skill. The whole suite passed before pushing. Released as 0.22.0: the package version, the skills pack and the install lines move to it, and the wizard skill (1.2.0) needs 0.22.0 or later.
