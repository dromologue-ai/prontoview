# Feature specification: the ontology builder, the wizard and the shipped skills

**Folder**: `specs/009-ontology-builder-and-wizard/` | **Status**: Active | **Changes**: 020, 021, 022, 024, 029, 034, 047, 049, 050, 051, 055, 057, 074, 075

Since change 074 ProntoView ships six **ontology skills** (create-an-ontology, create-an-ontology-from-documents,
test-an-ontology, extend-an-ontology, map-an-ontology-to-data and create-an-agent-skill), copied whole from their source
and locked with the kit. They replace the **build-an-ontology skill** (authored here from change 034 to change 074),
which is withdrawn; the wizard and the kit keep the method it described. That method builds an ontology from its nouns, the things the
records hold, and its verbs, the links between them. It finds them from a document the person supplies, in the person's
own words, or by the archetypes of modelling in colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling
in Color with UML* (Prentice Hall, 1999): a moment-interval (pink), a role (yellow), a description (blue) and a party,
place or thing (green). The archetypes are offered, never required (change 055). Its **kit** is the
archetype ontology, the usual rules of each archetype, a review vocabulary, the checks' own shapes, the open terms offered
for each archetype, worked examples, the stored standards and the checker. ProntoView is the home of the kit and
of the skills, locked by digest, a builder in the page, a step-by-step **wizard** for a model harness or a terminal, and `prontoview
validate`.

## User scenarios and testing

### User story 1: the kit never drifts from the skill (priority P1)

**Acceptance scenarios**:

1. **Given** `builder/` and the six ontology skills in `skills/`, **when** any file differs from `builder/KIT-LOCK.json`, **then**
   `prontoview kit` names it and exits non-zero, and so does a test on every push.

### User story 2: build an ontology from my harness, step by step (priority P1)

**Acceptance scenarios**:

1. **Given** `prontoview mcp --workspace DIR`, **when** a harness answers `wizard_start` and each `wizard_answer` in
   order, **then** the finished files pass every check of the stored standards, the records are mapped onto the ontology,
   and every rule has a record broken on purpose that it catches.
2. **Given** an answer the wizard cannot take, **then** it is refused with what to change and nothing is saved.
3. **Given** text a person types that looks like Turtle, **then** it is written as a literal.
4. **Given** `view_in_browser`, **then** the page opens on the harness's own session and a change in either shows in both.
5. **Given** a person who brings a document instead of using the colours, **when** the harness chooses the `document`
   way and names the things in one step, some with no archetype, **then** the finished files pass every check, and only
   the things that name an archetype carry its usual rules.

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
- The archetype is an annotation (`arc:archetype`), never a superclass, and a class may name none.
- A wizard begun before the choice of way existed carries on by colour, and is not asked to choose.
- A grouping that gathers classes of different archetypes is a SKOS concept named with `arc:inGroup`, never a class.

## Requirements

- O-01 (changed by change 034): `builder/` is the home of the skill's kit (the archetype ontology, its usual rules, the review vocabulary, the checks' own shapes, the open terms offered for each archetype and the worked examples), of the stored standards and of the checker; it is edited here and copied from nowhere. `builder/KIT-LOCK.json` names this repository as the kit's home and holds the digest of every file, rewritten by `tools/builder_kit.py --lock`; `prontoview kit` names every file that differs from its lock and exits non-zero, and a test does the same on every push.
- O-02 (changed by change 055): A class that follows an archetype names it with `arc:archetype`, never as a superclass; a class may name none. The page shows a class's archetype by its colour and in words, and offers a form to add a class by archetype: its label, definition, an open term to specialise or align with, and the archetype's usual rules as warnings. `add_thing` over MCP gives the same statements.
- O-04: A term marked as proposed (`rv:status rv:proposed`) is listed for review with its archetype, its source passage and its reason. Accepting keeps the term and takes its review marks away; rejecting takes every statement about it away. The page, the server and `review_list` and `review_decide` over MCP do the same.
- O-05: `prontoview validate FILES` (with the `validate` extra) runs every check of the stored standards: syntax, standard terms, SHACL-SHACL, the ontology header, archetypes, review records, that each rule can fail, a round trip, and, with `--robot`, the OWL 2 DL profile and a reasoner. It exits non-zero on any finding, and `validate` over MCP returns the same report.
- O-06: The archetypes and their colours are shown with their credit to Coad, Lefebvre and De Luca wherever the builder appears: the page's form, `prontoview kit`, the `archetypes` tool and `NOTICE`.
- O-07 (changed by change 074): A person builds an ontology step by step from their harness. `wizard_start`, `wizard_answer` and `wizard_status` over MCP, and `prontoview wizard` in a terminal, walk the steps of modelling in colour in order (name, questions, the way to find the things, the things in one step or by colour in four (pink, yellow, blue, green), taxonomy, links and details, open terms, records, finish). Each step says what to ask, what the agent does with the answer, the answer's schema and an example. An answer the wizard cannot take is refused with what to change and nothing is saved. The finished files pass every check of the stored standards, the records are mapped onto the ontology, and every rule has a record broken on purpose that it catches. What the person types is written as text, never as Turtle.
- O-08: `view_in_browser` serves the page for the harness's own session on the loopback address and returns its address with the session token, so a change made in either appears in both.
- O-10 (added by change 034): ProntoView takes Skill-O from its reference validator alone, the skill-o package pinned by version in the `validate` extra. `prontoview skill-o FOLDERS` checks skills, or folders of skills, with it and exits non-zero on any error, and `prontoview.skillo` is the one door to it for a repository that takes its Skill-O checks from ProntoView, as Pronto does. The skills ProntoView ships meet Skill-O.
- O-09 (changed by change 074 and change 078): ProntoView ships its skills in its top-level `skills/` folder, in the repository, the wheel and the release: the six ontology skills of O-18, checked against `builder/KIT-LOCK.json` like the rest of the kit, and `prontoview-ontology-wizard`. The build-an-ontology skill is withdrawn and nothing locks it. Each meets the Agent Skills standard's required keys. `prontoview skills` lists them, `--install FOLDER` copies them and `--zip FOLDER` writes one zip per skill, whose one top folder is the skill's name. Each release carries the zip of `prontoview-ontology-wizard` alone: the six ontology skills are downloaded from the ontology site that publishes them (O-19), and no release, page or site of ProntoView offers a second copy of them (change 078). The README gives set-up steps for each common AI app.

- O-11 (added by change 047, changed by change 074): Classes of different archetypes may share a grouping, such as resources that gather a role, a place and a thing, without any class losing its one archetype. The kit's archetype ontology (1.2.0) defines `arc:inGroup`, an annotation property whose value is the SKOS concept that groups a class with others; a class's subclasses share its grouping. The meta-shape `arc:GroupIsAConcept` refuses a grouping that is not a `skos:Concept`, as an archetypes finding. An ontology that does not use `arc:inGroup` is judged as before.

- O-12 (added by change 049, changed by change 074): Every ontology the builder kit guides has a taxonomy. The archetype ontology (1.3.0) makes `arc:inGroup` a sub-property of `dcterms:subject`, the property Skill-O 1.1 recommends for a class's concept. The meta-shape `arc:ClassHasAPlaceInTheTaxonomy` warns, and never refuses, of a class that names no concept with `arc:inGroup` and specialises no class of the ontology's own; it is asked only of an ontology that imports the archetypes. The wizard builds a concept scheme of the team's areas and places every thing in it, and the kit's example does so.

- O-13 (added by change 049, changed by change 074): The kit can take in a hierarchy a team already has and ask, with the archetypes, what each entry is. The kit's `classify.json` holds the questions that tell a concept from a class and give a class its archetype, in the book's order, and cue words for a first proposal. `prontoview classify` and the MCP tool `classify_hierarchy` read an indented outline or Turtle, keep any kind the hierarchy declares, propose every other entry as a concept or as a class of an archetype with a confidence and a reason, list the questions to ask of it, and write a draft in which every proposal is marked as proposed. The draft passes the kit's syntax and term checks; an entry's text is written only as a literal. The MCP tool writes into the workspace only with a name not already there, and opens the draft in the review queue.

- O-14 (added by change 050): The wizard has a taxonomy step after the things are named. It takes the areas of the work as SKOS concepts, each with the things that fall into it and, where it has one, a broader concept, and writes a concept scheme of the ontology's own with each thing placed by `arc:inGroup`, so a finished wizard draws no taxonomy warning. It refuses a concept named as a thing, a thing that is not one, and a concept broader than itself. The step may be skipped, so a wizard begun before it was added still runs.

- O-15 (added by change 051): The hierarchy classifier proposes a link as a link. An entry that reads as one by the kit's link cues (such as "booked by" or "has room") and gathers nothing, or a property a Turtle hierarchy declares, is proposed as a link from the nearest class above it, its `rdfs:domain`, never as a concept or a class, and is asked where it starts, where it leads and how many; an entry with links under it is proposed as a class. `classify.json` (1.1.0) asks first whether an entry is a link.

- O-16 (added by change 055, changed by change 074): Modelling in colour is one way to find an ontology's nouns and verbs, never a requirement. The wizard offers the person a choice after the questions are agreed: collect the nouns (candidate things) and verbs (candidate links and details) from a document they supply, name them in their own words, or ask the colour questions; the ways mix, and a thing names an archetype only where the person agrees. The wizard has a `way` step (`document`, `words` or `colours`) after `questions`: `colours` asks the four colour steps, and `document` and `words` ask one `things` step in which each thing may name any archetype or none, and refuse the colour steps; a step off the chosen way is refused. A thing with no archetype is written with no `arc:archetype` and no usual rules, and is offered the open terms of every archetype. The `way` step may be skipped, and a wizard whose answers predate it goes by colour. The meta-shape `arc:ClassFollowsOneArchetype` holds a class to at most one archetype, not exactly one.

- O-17 (added by change 057, changed by change 074): ProntoView checks skills against Skill-O 1.4, pinned at `skill-o==1.4.0`, which checks records with the ontology beside them and applies RDFS inference when the ontology asks for it with `sh:entailment`, so a packaged skill whose ontology carries `sh:entailment <http://www.w3.org/ns/entailment/RDFS>` is checked by Skill-O as the kit checks it. The create-an-agent-skill skill packages skills for Skill-O 1.4.

- O-18 (added by change 074, changed by changes 075, 081 and 102): ProntoView ships six ontology skills, each copied whole from its source and locked with the kit: `create-an-ontology` (from a blank page, or from the ontologies and data models a person brings, each kept whole and declared as a source, to a tested ontology in seven tasks, in one of five designs), `create-an-ontology-from-documents` (candidate terms drawn from the organisation's documents, each with its passage, and text that addresses the agent reported, never followed), `test-an-ontology` (every finding with its place and fix, and every term with one definition and one accountable owner), `extend-an-ontology` (a declared extension and the version the change needs), `map-an-ontology-to-data` (RML mappings with provenance and a shape check) and `create-an-agent-skill` (one bounded context and role packaged as a Skill-O skill with planted refusals, and the agent's identity, mandate and approvals agreed with the person, with the rows each permission reaches and the fields it withholds). Each is a valid Agent Skills skill, conforms to Skill-O under `--strict` and names no address outside an allowed list. Every skill ProntoView ships, its wizard skill included, is text only: it carries no program, no `scripts/` folder and no list of packages, and a step that needs a tool looks for one in the environment, uses it if it is there, and otherwise asks the person whether to install one or carry on by hand.

- O-19 (added by change 075, changed by change 102): The six ontology skills are the latest their source publishes. Its manifest at `https://ontology.dromologue.ai/downloads/skills.json` names each skill's version and the SHA-256 of each file; `tools/ontology_skills.py check` names every file that differs, is missing or is extra, and every skill published but not here or not in the pack, and exits non-zero. The release workflow runs it before it builds anything, and ci runs it on any change that raises the version or follows a version with no release tag, so no release carries older skills. `tools/ontology_skills.py update` takes the latest, checks every skill's name against the pack and every file's path and digest against the manifest before writing anything, writes nothing on a mismatch, and relocks the kit.

The checker's SHACL requirement, O-03, lives with the other rules in spec 007.

### Key entities

- **Kit lock** (`builder/KIT-LOCK.json`): every kit and ontology skill file with its digest.
- **Archetype**: pink, yellow, blue or green, with its usual rules attached at warning severity; optional for every class.
- **Way**: how a wizard finds its things: `document`, `words` or `colours`.
- **Wizard state**: the step reached and the answers taken, in the workspace.

## Success criteria

- SC-01: a planted change to any kit file fails the build.
- SC-02: the wizard's examples together build an ontology that passes every check, on the colours way and on the document way.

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
| O-15 | `tests/test_builder.py::test_a_link_in_a_hierarchy_is_proposed_as_a_link_from_its_class` (a one-word entry is not taken for a link) |
| O-14 | `tests/test_wizard.py::test_a_harness_builds_an_ontology_step_by_step_and_it_passes_every_check` (each thing placed, a narrower concept under its broader, no taxonomy warning); `::test_an_answer_the_wizard_cannot_take_is_refused_with_what_to_change` (three planted bad taxonomies refused, state unchanged) |
| O-13 | `tests/test_builder.py::test_a_hierarchy_is_read_and_each_entry_proposed_as_a_concept_or_a_class_of_an_archetype` (an outline proposed and drafted, from the API and the command line); `::test_a_hierarchy_in_turtle_keeps_the_kinds_it_declares_and_text_stays_text` (a planted label that reads as Turtle stays a literal; an empty hierarchy refused); `::test_a_harness_classifies_a_hierarchy_into_a_draft_it_then_reviews` (the draft opened for review; a name already in the workspace refused) |
| O-16 | `tests/test_wizard.py::test_the_things_can_come_from_a_document_with_no_archetype_required` (a thing with no archetype and one with an archetype; usual rules for the second alone; the source named); `::test_a_step_off_the_chosen_way_is_refused` (four planted answers off the way, state unchanged); `::test_a_wizard_begun_before_the_choice_of_way_carries_on_by_colour`; `::test_the_examples_together_build_an_ontology_that_passes_every_check` (both ways); `tests/test_builder.py::test_a_class_may_name_no_archetype_but_never_two` (two archetypes refused) |
| O-17 | `tests/test_skillo.py::test_a_skill_packaged_as_create_an_agent_skill_says_meets_skill_o_and_its_planted_fault_is_caught` (the packaged skill passes; without `sh:entailment` a fault on a record typed only by `rdfs:domain` is missed and reported); `::test_skill_o_is_pinned_by_version_in_the_validate_extra` (both extras pin 1.4.0) |
| O-12 | `tests/test_builder.py::test_every_class_is_asked_for_a_place_in_the_taxonomy` (a class with no place named, as a warning; a subclass and an ontology without the archetypes not asked); `tests/test_wizard.py::test_a_harness_builds_an_ontology_step_by_step_and_it_passes_every_check` (a finished wizard places every thing, with no taxonomy warning) |
| O-18 | `tests/ontology_skills/test_skills.py::test_the_six_skills_are_here_and_in_the_pack`, `::test_every_skill_is_valid_and_conforms`, `::test_every_shipped_skill_is_text_only`, `::test_a_planted_program_is_caught` (a planted program, scripts folder and package list each named), `::test_each_skill_looks_for_its_tools_and_asks_before_installing` and `::test_skills_hold_no_client_material`; `tests/test_wizard.py::test_the_skills_ship_with_prontoview_and_match_the_skills_own` (a changed skill file caught by the lock; no program in a zip) |
| O-19 | `tests/test_ontology_skills_source.py::test_the_copies_match_a_manifest_made_from_them`, `::test_each_planted_difference_is_named` (five planted differences), `::test_check_fails_on_a_newer_published_skill_and_update_takes_it`, `::test_update_refuses_a_zip_that_does_not_match_its_manifest`, `::test_update_refuses_a_manifest_that_reaches_outside_the_six_and_writes_nothing` (five planted manifests), `::test_an_unreachable_source_is_named_in_plain_words`, `::test_the_command_exits_non_zero_on_a_difference` and `::test_only_a_change_that_raises_the_version_is_checked_in_ci`; `tests/test_release_workflow.py::test_a_planted_fault_is_found` (the check taken out of the release) |
