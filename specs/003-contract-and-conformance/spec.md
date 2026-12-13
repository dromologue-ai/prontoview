# Feature specification: the viewer contract and its conformance kit

**Folder**: `specs/003-contract-and-conformance/` | **Status**: Active | **Changes**: 001, 002, 007, 013, 034

ProntoView shows and edits Pronto's records without holding any of Pronto's rules by hand. It reads them from one place:
the **viewer contract**, a versioned archive that ProntoView owns and publishes (change 034; Pronto published it until
then) with the vocabulary, its SHACL shapes, its operation table
(the edits an implementer accepts, with the fields each takes), the authoring interface and a **conformance kit** (fixtures
with the answers a viewer must give). Pronto implements the contract and pins the version it conforms to. This area
builds the contract from its source, checks it before reading it and proves ProntoView against the kit.

## User scenarios and testing

### User story 1: a viewer that cannot drift from Pronto (priority P1)

A maintainer pins a contract version. ProntoView reads Pronto's vocabulary and rules only from that archive, and refuses
an archive that has been changed.

**Why this priority**: everything ProntoView says about a Pronto record depends on it.

**Independent test**: load the pinned contract; change one byte of the archive or of one file and see it refused.

**Acceptance scenarios**:

1. **Given** the archive named in `contract/lock.json`, **when** ProntoView loads it, **then** the digest and every file's
   manifest entry match and the vocabulary, shapes and operation table are read from it.
2. **Given** an archive with one changed byte, **when** it is loaded, **then** it is refused and nothing is read.
3. **Given** a file that disagrees with the manifest while the archive digest is made to match, **when** it is loaded,
   **then** it is refused.

### User story 2: a record from a newer vocabulary is shown, not misread (priority P2)

**Independent test**: open a record written against a vocabulary major version the contract does not cover.

**Acceptance scenarios**:

1. **Given** such a record, **when** it is opened, **then** it is shown read-only with the reason.

### User story 3: proof against Pronto's own answers (priority P1)

A maintainer runs `prontoview conformance`, which reads every fixture of the kit through ProntoView's own views, sends
every kit edit through Pronto's authoring service and checks every kit pack through Pronto.

**Independent test**: run the kit with a planted wrong expectation, a planted wrong refusal and a planted wrong pack
refusal, and see each caught.

**Acceptance scenarios**:

1. **Given** the kit and a Pronto checkout, **when** the kit runs, **then** every fact, edit outcome and pack decision
   equals the kit's, refusals word for word, and the command exits zero.
2. **Given** any failure or skipped part, **when** the kit runs, **then** the command exits non-zero.

### Edge cases

- No Pronto checkout: edits and pack checks cannot run, so the kit reports them skipped and fails; a skipped part is
  not a pass.
- The large fixture (a generated framework of over a million statements) is optional locally and given in CI.

## Requirements

- C-01: ProntoView names one viewer contract version and the SHA-256 digest of its archive in `contract/lock.json`, and reads the vocabulary, shapes, operation table, authoring interface and conformance kit only from that archive.
- C-04 (added by change 034): The contract's source is `contract/source/`, its version and summary are in `contract/record.json`, and `tools/contract_build.py` packs the source into the archive and lock; CI fails when the archive, record or lock has fallen behind the source. Nothing here reads the contract from Pronto.
- C-05 (added by change 034): `prontoview large --out DIR` writes the large fixture from the kit's recipe, refuses to leave one whose digest differs from the kit's, and each release publishes it beside the contract.
- C-02: Before reading the contract, ProntoView checks the archive against the lock and every file against the archive's manifest, and refuses a contract that fails either check.
- C-03: A Pronto record written against a vocabulary major version the contract does not cover is shown read-only, with the reason.
- K-01: For every fixture of the kit, the facts read back from ProntoView's own views (triples, class counts, the practice hierarchy, the first practice's relations, shapes and provenance, the ontology's version and imports) equal the kit's.
- K-02: For the large fixture, its N-Triples match the kit's digest, and the triples, class counts, the practices in `d017` and the relations of `d017-p042` equal the kit's.
- K-03: Every edit of the kit, sent through ProntoView's server to an implementer's authoring service holding its fixture (Pronto's, when Pronto runs `prontoview conformance --pronto` in its own checks; change 034), gives the kit's outcome, refusals word for word; a refused edit leaves the revision unchanged and an accepted one is shown at the new revision.
- K-04: Whether a library pack loads, and why not, is Pronto's decision. With a Pronto checkout, every kit pack is checked through Pronto's authoring interface (contract 1.2.0, `POST /v1/packs/check`) and must give the kit's expectation, refusals word for word. Without one, green packs are shown from their manifests and red ones are reported as pending (changed by change 007).
- K-05: `prontoview conformance` runs the kit and exits non-zero on any failure or skipped part. Without `--pronto` the edits are reported as left to the implementer, not as skipped (change 034).

### Key entities

- **Contract lock** (`contract/lock.json`): the contract version, the archive's file name and its SHA-256 digest.
- **Contract archive**: the vocabulary, shapes, operation table with each operation's classes and input schema, the
  authoring interface's description and the kit, with a manifest of every file's digest.
- **Kit fixture**: a source and the facts a viewer must read from it; **kit edit**: an operation and Pronto's outcome;
  **kit pack**: a library pack and whether it loads.

## Success criteria

- SC-01: every push and pull request runs the kit with the large fixture, without Pronto, and fails on any difference or skip; Pronto runs the edits against itself.
- SC-02: each of the three planted defects (a wrong expectation, a wrong refusal, a wrong pack refusal) is caught.

## Acceptance

| Requirement | Evidence |
|---|---|
| C-01, C-02 | `tests/test_contract.py::test_the_pinned_archive_matches_its_lock_and_manifest`, `::test_a_changed_archive_is_refused` (a changed byte refused) and `::test_a_file_that_disagrees_with_the_manifest_is_refused_even_with_a_matching_lock` |
| C-03 | `tests/test_contract.py::test_a_record_outside_the_contracts_vocabulary_is_shown_read_only` |
| K-01 | `tests/test_conformance.py::test_the_fixtures_show_what_the_kit_expects` and `::test_a_planted_wrong_expectation_is_caught` |
| K-02 | `tests/test_conformance.py::test_the_large_fixture_shows_what_the_kit_expects`, run in `.github/workflows/ci.yml` where the large fixture is written |
| K-03 | `tests/test_conformance.py::test_every_kit_edit_goes_through_the_authoring_interface_with_the_recorded_outcome` and `::test_a_planted_wrong_refusal_is_caught` |
| K-04 | `tests/test_conformance.py::test_a_planted_wrong_pack_refusal_is_caught`; with Pronto, no pack is pending |
| K-05 | `.github/workflows/ci.yml` (the Conformance kit step, run on every change); `tests/test_conformance.py::test_the_fixtures_show_what_the_kit_expects` and `::test_a_planted_wrong_expectation_is_caught` |
| C-04 | `tests/test_tools.py::test_the_contract_is_built_here_from_its_source_and_matches_its_archive`, `::test_a_planted_change_to_the_contract_source_is_caught` and `::test_a_removed_operation_moves_the_major_version` |
| C-05 | `tests/test_large.py::test_the_large_fixture_written_here_matches_the_kit` and `::test_a_planted_change_to_the_recipe_is_refused` |
