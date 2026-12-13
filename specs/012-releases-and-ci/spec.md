# Feature specification: continuous integration, releases and the specification checks

**Folder**: `specs/012-releases-and-ci/` | **Status**: Active | **Changes**: 005, 006, 026, 031

Every push to `main` runs the whole suite, the browser tests, the conformance kit, the budgets and the specification
checks. A **release** publishes the wheel, the reproducible web build, the skill zips, the kit's report and their
digests, and tells Pronto. This area also holds the two checks that keep ProntoView spec-driven: every requirement traces
to tests that exist, and no change to behaviour lands without a specification or change record.

## User scenarios and testing

### User story 1: a broken change cannot reach main unnoticed (priority P1)

**Acceptance scenarios**:

1. **Given** a push, **when** CI runs, **then** the tests, browser tests, kit, budgets and specification checks run, and
   the committed client build is compared with a fresh one.

### User story 2: release by raising the version (priority P1)

**Acceptance scenarios**:

1. **Given** a push to `main` that raises the package version, **when** `ci` passes, **then** the release workflow
   releases that commit; **given** the version is already released or a newer commit is on `main`, **then** it does
   nothing.
2. **Given** a release, **then** Pronto is sent `viewer-released` with the version, the web build's address and digest
   and the contract version.

### User story 3: stay in step with Pronto's contract (priority P2)

**Acceptance scenarios**:

1. **Given** Pronto publishes a newer contract, **when** the daily job runs, **then** it opens a pull request with the new
   pin and the kit's result; drafts and pre-releases are ignored.

### User story 4: specifications cannot fall behind the code (priority P1)

**Acceptance scenarios**:

1. **Given** a requirement with no evidence, evidence naming a test that does not exist, an ID defined twice or an ID
   missing from the register, **when** CI runs, **then** it fails and names it.
2. **Given** a commit that changes code with no change record or specification in the same commit, **when** CI runs,
   **then** it fails and names the commit, unless the commit carries a `Spec-exempt:` trailer.

### Edge cases

- A push that creates a branch has no base; the gate judges the head commit alone.
- Merge commits are not judged; the commits they bring are.
- Tests and documents may change alone.

## Requirements

- R-01: Every push runs the tests, the browser tests, the conformance kit and the budgets, and fails if the committed client build differs from a fresh one.
- R-02: A daily job reads Pronto's published releases and, when one carries a viewer contract newer than the pin, opens a pull request with the new pin and the kit's result. Drafts and pre-releases are ignored.
- R-03: A version tag publishes the wheel, the read-only web build, the kit's report and `SHA256SUMS`, after the whole suite and the kit pass.
- R-05: After publishing, the release sends Pronto a `viewer-released` repository dispatch event with the version, the web build's address and digest, and the contract version.
- R-07 (written by change 031, from change 026): When `ci` passes on a push to `main` and the package version has no
  release yet, the release workflow releases that commit on its own, as a tag push or a hand run does. It does nothing
  when the version is already released or a newer commit is on `main`.
- R-08 (added by change 031): `tools/spec_trace.py` runs on every push and fails when a feature folder lacks its spec,
  plan or tasks; a requirement is defined twice, is missing from the register or is registered in another folder; the
  register names an ID that no spec defines and that is not marked withdrawn; a requirement has no Acceptance row, or a
  row names a requirement its spec does not define; a row cites no test, workflow or tool and does not start with
  `Manual:`; or a cited file or test does not exist.
- R-09 (added by change 031): `tools/spec_gate.py` runs on every push and pull request over the commits it brings, and
  fails when a commit changes `src/`, `client/src/`, the client's package files, `builder/`, `skills/`, `contract/`,
  `tools/`, `.github/workflows/`, `pyproject.toml` or `uv.lock` without, in the same commit, a change record in
  `changes/`, a specification in `specs/` or the constitution, and without a `Spec-exempt: <reason>` trailer. Merge
  commits are not judged, and a base the checkout does not hold judges the head commit alone.

### Key entities

- **Release assets**: the wheel, `prontoview-web-X.Y.Z.tar.gz`, the skill zips, `conformance.json`, `SHA256SUMS`.
- **Register** (`specs/README.md`): every requirement ID ever used and the folder that holds it, or withdrawn.

## Success criteria

- SC-01: every planted fault in the release workflow, the trace and the gate is caught by a test.
- SC-02: a release needs nobody's computer awake.

## Acceptance

| Requirement | Evidence |
|---|---|
| R-01 | `.github/workflows/ci.yml` (the build comparison, tests, kit, budgets and specification checks); `tests/test_release_workflow.py::test_the_release_workflow_releases_on_its_own` holds the release to a green `ci` |
| R-02 | `tests/test_tools.py::test_the_update_job_proposes_only_a_newer_published_contract`; `.github/workflows/contract-update.yml` |
| R-03, R-05 | `.github/workflows/release.yml`; `tests/test_release_workflow.py::test_the_release_workflow_releases_on_its_own` |
| R-07 | `tests/test_release_workflow.py::test_the_release_workflow_releases_on_its_own` and `::test_a_planted_fault_is_found` (five planted faults) |
| R-08 | `tests/test_spec_tools.py::test_the_specifications_trace_every_requirement_to_tests_that_exist` and `::test_the_trace_catches_each_planted_fault` |
| R-09 | `tests/test_spec_tools.py::test_the_gate_passes_a_change_with_its_record_and_fails_one_without` and `::test_the_gate_judges_a_new_branch_by_its_head`; `.github/workflows/ci.yml` |
