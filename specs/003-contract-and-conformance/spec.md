# Feature specification: the viewer contract and its conformance kit

**Folder**: `specs/003-contract-and-conformance/` | **Status**: Active | **Changes**: 001, 002, 007, 013, 034, 036, 097

ProntoView shows and edits an implementer's records without holding any of the implementer's rules by hand. An
**implementer** is any service that serves the authoring interface, such as a library or a catalogue that keeps its
own records. ProntoView owns and publishes the **viewer contract**, a versioned archive with the authoring interface,
the format of a **vocabulary declaration**, the format of an implementer's **edit cases** and a **conformance kit**
(fixtures written in a fictional example vocabulary, with the answers a viewer must give). The contract names no
implementer's vocabulary. Each implementer declares its own at `GET /v1/vocabulary`: its namespace and version, the
properties that play each role a viewer reads, the operations its service accepts, where its record files are and its
SHACL shapes. This area builds the contract from its source, checks it before reading it, reads declarations, and
proves ProntoView against the kit and an implementer's edit cases.

## User scenarios and testing

### User story 1: a viewer that cannot drift from the contract (priority P1)

A maintainer pins a contract version. ProntoView reads the interface, the two formats and the kit only from that
archive, and refuses an archive that has been changed.

**Why this priority**: everything ProntoView says about an implementer's record depends on it.

**Independent test**: load the pinned contract; change one byte of the archive or of one file and see it refused.

**Acceptance scenarios**:

1. **Given** the archive named in `contract/lock.json`, **when** ProntoView loads it, **then** the digest and every file's
   manifest entry match and the interface, formats and kit are read from it.
2. **Given** an archive with one changed byte, **when** it is loaded, **then** it is refused and nothing is read.
3. **Given** a file that disagrees with the manifest while the archive digest is made to match, **when** it is loaded,
   **then** it is refused.

### User story 2: an implementer's vocabulary, read from its own declaration (priority P1)

An implementer serves its declaration. ProntoView reads the roles, operations, record files and shapes from it, and
refuses a declaration that does not meet the format, saying why.

**Independent test**: read the kit's example declaration and each planted bad one.

**Acceptance scenarios**:

1. **Given** the kit's example declaration, **when** it is read, **then** its roles shape the index (the hierarchy, the
   definitions and the provenance) and its operations are the only ones offered.
2. **Given** a declaration with no namespace, a version IRI without its version, an operation listed twice, a role named
   by a short name, a records path outside the records folder or an input a form cannot hold, **when** it is read,
   **then** it is refused with the kit's reason, word for word.
3. **Given** a record written against a major version the declaration does not cover, **when** it is opened, **then**
   it is shown read-only with the reason.

### User story 3: proof against the kit and the implementer's own answers (priority P1)

A maintainer runs `prontoview conformance`, which reads every fixture of the kit through ProntoView's own views and every
declaration of the kit through ProntoView's reader. An implementer runs it with its service, its records folder and its
edit cases, and every edit goes through ProntoView's own server to the implementer's service.

**Independent test**: run the kit with a planted wrong expectation and a planted wrong refusal, and see each caught.

**Acceptance scenarios**:

1. **Given** the kit, **when** it runs, **then** every fact and every declaration verdict equals the kit's and the
   command exits zero.
2. **Given** an implementer's service, records and edit cases, **when** the kit runs, **then** the service's declaration
   is read, and every edit's outcome equals the case's, refusals word for word.
3. **Given** any failure or skipped part, **when** the kit runs, **then** the command exits non-zero.

### Edge cases

- No service given: the edit cases are reported as the implementer's to run, not as skipped; the kit's own parts pass.
- The large fixture (over a million statements in the example vocabulary) is optional locally and given in CI.
- A declaration's `current` revision that is not 64 hexadecimal characters, or names no folder, is ignored and the
  records folder itself is read.

## Requirements

- C-01 (changed by change 036): ProntoView names one viewer contract version and the SHA-256 digest of its archive in `contract/lock.json`, and reads the authoring interface, the declaration format, the edit-case format and the conformance kit only from that archive.
- C-02: Before reading the contract, ProntoView checks the archive against the lock and every file against the archive's manifest, and refuses a contract that fails either check.
- C-03 (changed by change 036): A record written against a major version of a vocabulary that its declaration does not cover is shown read-only, with the reason.
- C-04 (added by change 034): The contract's source is `contract/source/`, its version and summary are in `contract/record.json`, and `tools/contract_build.py` packs the source into the archive and lock; CI fails when the archive, record or lock has fallen behind the source. Nothing here reads the contract from an implementer.
- C-05 (added by change 034): `prontoview large --out DIR` writes the large fixture from the kit's recipe, refuses to leave one whose digest differs from the kit's, and each release publishes it beside the contract.
- C-06 (added by change 036): The contract holds no implementer's vocabulary. Its files are the authoring interface (`authoring.openapi.json`, with `GET /v1/vocabulary`), the declaration format (`declaration.schema.json`, format 2.0), the edit-case format (`edits.schema.json`) and the kit, and every IRI in them is a standard one or the kit's fictional example under `example.org`.
- C-07 (added by change 036): ProntoView reads a vocabulary declaration only when it meets the format, and otherwise refuses it with the reason. It reads the declared definition, hierarchy and provenance roles into the index beside the standard ones, offers only the declared operations, and reads the declared shapes as the records' rules. ProntoView's own code names no implementer's term.
- C-08 (added by change 036): A records folder is read as its declaration's `records` say: from the revision folder that `current` names, when that is 64 hexadecimal characters and the folder exists, and otherwise from the records folder itself; a records path that would leave the folder is refused.
- C-09 (added by change 097): An operation may say what it is called (`title`), what it does (`description`), whether it adds a record (`adds`) and which part it changes (`part`: the records, the vocabulary or the taxonomy), and an input what it is called. An implementer may serve what an operation starts from with no record chosen (`GET /v1/operations/{operation}`), with the values an input takes now. All of it is optional: a declaration without it is read as `title` the name, `part` the records, and `adds` true when it names a class and its name does not begin with `remove`. A part that is none of the three, or an operation that adds and names no class, is refused.
- K-01 (changed by change 036): For every fixture of the kit, the facts read back from ProntoView's own views with the example declaration (triples, class counts, each declared hierarchy, the first record's relations, shapes and declared provenance, the ontology's version and imports) equal the kit's.
- K-02 (changed by change 036): For the large fixture, its N-Triples match the kit's digest, and the triples, class counts, the books in `s017` and the relations of `s017-b042` equal the kit's.
- K-03 (changed by change 036): Given an implementer's authoring service, its records folder and its edit cases (`prontoview conformance --service URL --records DIR --edits FILE`), every case is sent in order through ProntoView's server and gives the case's outcome, refusals word for word; a refused edit leaves the revision unchanged and an accepted one is shown at the new revision.
- K-05 (changed by change 036): `prontoview conformance` runs the kit and exits non-zero on any failure or skipped part. With `--service` the service's declaration is checked; without it the edit cases are reported as the implementer's to run, not as skipped.
- K-06 (added by change 036): Every declaration the kit holds is read by ProntoView with the kit's verdict: the example is valid, and each planted bad declaration is refused with the kit's reason, word for word.

K-04 (pack checks) was withdrawn by change 036: library packs are an implementer's own format, so the contract carries
no pack and ProntoView judges none.

### Key entities

- **Contract lock** (`contract/lock.json`): the contract version, the archive's file name and its SHA-256 digest.
- **Contract archive**: the authoring interface, the declaration and edit-case formats and the kit, with a manifest of
  every file's digest.
- **Vocabulary declaration**: an implementer's namespace, version and version IRI, its roles, its operation table, its
  record files and its shapes.
- **Kit fixture**: a source and the facts a viewer must read from it; **kit declaration**: a declaration and its
  verdict; **edit case**: an implementer's operation and its outcome.

## Success criteria

- SC-01: every push and pull request runs the kit with the large fixture and fails on any difference or skip; an implementer runs its edit cases against itself, and ProntoView runs the reference implementer's in its tests.
- SC-02: each planted defect (a wrong expectation, a wrong refusal, a bad declaration, a service with a bad declaration) is caught.

## Acceptance

| Requirement | Evidence |
|---|---|
| C-01, C-02 | `tests/test_contract.py::test_the_pinned_archive_matches_its_lock_and_manifest`, `::test_a_changed_archive_is_refused` (a changed byte refused) and `::test_a_file_that_disagrees_with_the_manifest_is_refused_even_with_a_matching_lock` |
| C-03 | `tests/test_contract.py::test_a_record_outside_the_declared_vocabulary_is_shown_read_only` |
| C-04 | `tests/test_tools.py::test_the_contract_is_built_here_from_its_source_and_matches_its_archive`, `::test_a_planted_change_to_the_contract_source_is_caught` and `::test_a_removed_path_moves_the_major_version` |
| C-05 | `tests/test_large.py::test_the_large_fixture_written_here_matches_the_kit` and `::test_a_planted_change_to_the_recipe_is_refused` |
| C-06 | `tests/test_contract.py::test_the_contract_names_no_implementers_vocabulary` and `::test_the_kits_declarations_agree_with_the_published_schema` |
| C-07 | `tests/test_contract.py::test_a_valid_declaration_is_read_with_its_roles`, `::test_a_planted_bad_declaration_is_refused` and `::test_the_code_names_no_implementers_terms` (a planted namespace found); `tests/test_views.py::test_the_tree_starts_at_the_sections_and_opens_a_page_at_a_time` (the declared hierarchy) and `::test_the_detail_panel_shows_shapes_and_provenance`; `tests/test_server.py::test_a_records_folder_needs_a_declaration` |
| C-08 | `tests/test_contract.py::test_records_are_read_from_the_current_revision_the_declaration_names` (a revision that would leave the folder is ignored) |
| C-09 | `tests/test_contract.py::test_what_an_operation_leaves_out_is_filled_in` and `::test_a_planted_bad_declaration_is_refused` (a part that is none of the three, an operation that adds and names no class) |
| K-01 | `tests/test_conformance.py::test_the_fixtures_show_what_the_kit_expects` and `::test_a_planted_wrong_expectation_is_caught` |
| K-02 | `tests/test_conformance.py::test_the_large_fixture_shows_what_the_kit_expects`, run in `.github/workflows/ci.yml` where the large fixture is written |
| K-03 | `tests/test_conformance.py::test_an_implementers_edit_cases_go_through_this_viewer_with_their_outcomes` and `::test_a_planted_wrong_refusal_is_caught`, against `tests/reference_service.py` |
| K-05 | `.github/workflows/ci.yml` (the Conformance kit step, run on every change); `tests/test_conformance.py::test_the_fixtures_show_what_the_kit_expects` and `::test_a_service_whose_declaration_is_not_valid_fails` |
| K-06 | `tests/test_conformance.py::test_a_planted_wrong_expectation_is_caught` (a planted wrong reason) and `tests/test_contract.py::test_a_planted_bad_declaration_is_refused` |
