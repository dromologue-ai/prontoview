# Feature specification: [FEATURE NAME]

**Folder**: `specs/NNN-name/` | **Status**: Draft, Active or Withdrawn | **Changes**: [the change records that made or moved it]

[One paragraph: what this feature area does and for whom. Define each term before using it.]

## User scenarios and testing

### User story 1: [title] (priority P1)

[The journey in plain words.]

**Why this priority**: [the value, and what depends on it]

**Independent test**: [how this story alone is shown to work]

**Acceptance scenarios**:

1. **Given** [the state], **when** [the action], **then** [the outcome].
2. **Given** [a planted defect or a refused input], **when** [the action], **then** [the refusal, and nothing changes].

### Edge cases

- [What happens at the boundary, on bad input, at scale, offline.]

## Requirements

Each requirement has an ID made of a letter prefix and two digits, unique across every spec and listed in the register,
`specs/README.md`. IDs are never renumbered; a changed requirement says which change changed it.

- X-01: [ProntoView does one testable thing.]
- X-02 (added by change NNN): [...]

### Key entities

- **[Entity]**: [what it is and what it holds, without implementation]

## Success criteria

- SC-01: [a measurable outcome, such as a budget met on the benchmark ontologies, or a planted defect caught]

## Acceptance

Every requirement above has a row. Cite tests as `tests/file.py::test_name` (a following `::test_name` in the same cell
belongs to the same file), workflows as `.github/workflows/name.yml`, tools as `tools/name.py`. Evidence only a person can
give starts with `Manual:` and says why. `tools/spec_trace.py` checks this table on every push.

| Requirement | Evidence |
|---|---|
| X-01 | `tests/test_x.py::test_name`, with [the planted defect it catches] |
