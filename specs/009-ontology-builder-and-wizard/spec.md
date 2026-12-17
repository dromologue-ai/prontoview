# Feature specification: the ontology builder, the wizard and the shipped skills

**Folder**: `specs/009-ontology-builder-and-wizard/` | **Status**: Active | **Changes**: 020, 021, 022, 024, 029, 034, 047

The **build-an-ontology skill** (authored here since change 034) builds an ontology by the archetypes of modelling in
colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML* (Prentice Hall, 1999): a
moment-interval (pink), a role (yellow), a description (blue) and a party, place or thing (green). Its **kit** is the
archetype ontology, the usual rules of each archetype, a review vocabulary, the checks' own shapes, the open terms offered
for each archetype, worked examples, the stored standards and the checker. ProntoView is the home of the kit and
of the skills, locked by digest, a builder in the page, a step-by-step **wizard** for a model harness or a terminal, and `prontoview
validate`.

## User scenarios and testing

### User story 1: the kit never drifts from the skill (priority P1)

**Acceptance scenarios**:

1. **Given** `builder/` and `skills/build-an-ontology`, **when** any file differs from `builder/KIT-LOCK.json`, **then**
   `prontoview kit` names it and exits non-zero, and so does a test on every push.
2. **Given** the skill repository checked out beside ProntoView, **then** the copy equals the skill's own kit.

### User story 2: build an ontology from my harness, step by step (priority P1)

**Acceptance scenarios**:

1. **Given** `prontoview mcp --workspace DIR`, **when** a harness answers `wizard_start` and each `wizard_answer` in
   order, **then** the finished files pass every check of the stored standards, the records are mapped onto the ontology,
   and every rule has a record broken on purpose that it catches.
2. **Given** an answer the wizard cannot take, **then** it is refused with what to change and nothing is saved.
3. **Given** text a person types that looks like Turtle, **then** it is written as a literal.
4. **Given** `view_in_browser`, **then** the page opens on the harness's own session and a change in either shows in both.

### User story 3: review what was inferred (priority P2)

**Acceptance scenarios**:

1. **Given** terms marked proposed, **when** a person accepts one and rejects another, **then** the first keeps its
   statements without review marks and the second is gone, in the page and over MCP alike.

### User story 4: install the skills in any AI app (priority P2)

**Acceptance scenarios**:

1. **Given** a release, **then** it carries one zip per skill with one top folder named for the skill, the same bytes each
   time, and each skill meets the Agent Skills standard.

### Edge cases

- `--robot` adds the OWL 2 DL profile and a reasoner to `validate`; without it those checks are not claimed.
- The archetype is an annotation (`arc:archetype`), never a superclass.
- A grouping that gathers classes of different archetypes is a SKOS concept named with `arc:inGroup`, never a class.

## Requirements

- O-01 (changed by change 034): `builder/` is the home of the skill's kit (the archetype ontology, its usual rules, the review vocabulary, the checks' own shapes, the open terms offered for each archetype and the worked examples), of the stored standards and of the checker; it is edited here and copied from nowhere. `builder/KIT-LOCK.json` names this repository as the kit's home and holds the digest of every file, rewritten by `tools/builder_kit.py --lock`; `prontoview kit` names every file that differs from its lock and exits non-zero, and a test does the same on every push.
- O-02: Every class names its archetype with `arc:archetype`, never as a superclass. The page shows a class's archetype by its colour and in words, and offers a form to add a class by archetype: its label, definition, an open term to specialise or align with, and the archetype's usual rules as warnings. `add_thing` over MCP gives the same statements.
- O-04: A term marked as proposed (`rv:status rv:proposed`) is listed for review with its archetype, its source passage and its reason. Accepting keeps the term and takes its review marks away; rejecting takes every statement about it away. The page, the server and `review_list` and `review_decide` over MCP do the same.
- O-05: `prontoview validate FILES` (with the `validate` extra) runs every check of the stored standards: syntax, standard terms, SHACL-SHACL, the ontology header, archetypes, review records, that each rule can fail, a round trip, and, with `--robot`, the OWL 2 DL profile and a reasoner. It exits non-zero on any finding, and `validate` over MCP returns the same report.
- O-06: The archetypes and their colours are shown with their credit to Coad, Lefebvre and De Luca wherever the builder appears: the page's form, `prontoview kit`, the `archetypes` tool and `NOTICE`.
- O-07: A person builds an ontology step by step from their harness. `wizard_start`, `wizard_answer` and `wizard_status` over MCP, and `prontoview wizard` in a terminal, walk the build-an-ontology skill's steps in its order (name, questions, pink, yellow, blue, green, links and details, open terms, records, finish). Each step says what to ask, what the agent does with the answer, the answer's schema and an example. An answer the wizard cannot take is refused with what to change and nothing is saved. The finished files pass every check of the stored standards, the records are mapped onto the ontology, and every rule has a record broken on purpose that it catches. What the person types is written as text, never as Turtle.
- O-08: `view_in_browser` serves the page for the harness's own session on the loopback address and returns its address with the session token, so a change made in either appears in both.
- O-10 (added by change 034): ProntoView takes Skill-O from its reference validator alone, the skill-o package pinned by version in the `validate` extra. `prontoview skill-o FOLDERS` checks skills, or folders of skills, with it and exits non-zero on any error, and `prontoview.skillo` is the one door to it for a repository that takes its Skill-O checks from ProntoView, as Pronto does. The skills ProntoView ships meet Skill-O.
- O-09: ProntoView ships the ontology skills in its top-level `skills/` folder, in the repository, the wheel and the release: `build-an-ontology`, edited here with the kit and checked against `builder/KIT-LOCK.json` like the rest of it, and `prontoview-ontology-wizard`. Each meets the Agent Skills standard's required keys. `prontoview skills` lists them, `--install FOLDER` copies them and `--zip FOLDER` writes one zip per skill, whose one top folder is the skill's name; each release carries those zips. The README gives set-up steps for each common AI app.

- O-11 (added by change 047): Classes of different archetypes may share a grouping, such as resources that gather a role, a place and a thing, without any class losing its one archetype. The kit's archetype ontology (1.2.0) defines `arc:inGroup`, an annotation property whose value is the SKOS concept that groups a class with others; a class's subclasses share its grouping. The meta-shape `arc:GroupIsAConcept` refuses a grouping that is not a `skos:Concept`, as an archetypes finding. The build-an-ontology skill tells the agent to propose such a grouping as a concept, never as a class. An ontology that does not use `arc:inGroup` is judged as before.

The checker's SHACL requirement, O-03, lives with the other rules in spec 007.

### Key entities

- **Kit lock** (`builder/KIT-LOCK.json`): every kit and skill file with its digest and the skill repository commit.
- **Archetype**: pink, yellow, blue or green, with its usual rules attached at warning severity.
- **Wizard state**: the step reached and the answers taken, in the workspace.

## Success criteria

- SC-01: a planted change to any kit file fails the build.
- SC-02: the wizard's examples together build an ontology that passes every check.

## Acceptance

| Requirement | Evidence |
|---|---|
| O-01 | `tests/test_builder.py::test_the_kit_matches_its_lock_and_a_change_to_it_is_caught` (a planted change caught) and `::test_the_kit_lives_here_and_reads_no_other_repository`; `tests/test_tools.py::test_the_kit_lives_here_and_a_planted_change_is_named` |
| O-10 | `tests/test_skillo.py::test_skill_o_is_pinned_by_version_in_the_validate_extra`, `::test_a_skill_that_meets_skill_o_has_no_errors_and_a_planted_fault_is_refused`, `::test_the_command_checks_folders_and_exits_non_zero_on_an_error` and `::test_the_skills_prontoview_ships_meet_skill_o` |
| O-02, O-04 | `tests/test_builder.py::test_a_class_is_added_by_archetype_and_proposals_are_decided` and `::test_the_page_reviews_proposals_and_adds_a_thing_by_archetype` (a real browser) |
| O-05 | `tests/test_builder.py::test_validate_passes_the_kits_example_and_fails_a_planted_defect` |
| O-06 | `tests/test_builder.py::test_the_archetypes_are_named_with_their_colours_and_credited` |
| O-07 | `tests/test_wizard.py::test_a_harness_builds_an_ontology_step_by_step_and_it_passes_every_check`, `::test_an_answer_the_wizard_cannot_take_is_refused_with_what_to_change` (eight planted bad answers, state unchanged), `::test_what_the_person_types_stays_text_and_never_becomes_turtle`, `::test_the_terminal_wizard_takes_an_answers_file_and_resumes` and `::test_the_examples_together_build_an_ontology_that_passes_every_check` |
| O-08 | `tests/test_wizard.py::test_the_person_sees_it_in_the_browser_from_the_harness` |
| O-09 | `tests/test_wizard.py::test_the_skills_ship_with_prontoview_and_match_the_skills_own` (a changed skill file caught by the lock; zips stable) and `::test_every_shipped_skill_meets_the_agent_skills_standard` |
| O-11 | `tests/test_builder.py::test_a_grouping_is_a_concept_and_a_grouping_made_a_class_is_refused` (a grouping made a class, and a member grouped under a well-formed class, each refused); `::test_validate_passes_the_kits_example_and_fails_a_planted_defect` (an ontology without groupings judged as before) |
