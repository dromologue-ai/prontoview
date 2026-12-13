# Implementation plan: continuous integration, releases and the specification checks

**Spec**: [spec.md](spec.md) | **Changes**: 005, 006, 026, 031

## Summary

GitHub Actions run everything on every push; releases happen on their own from `main`; two small tools keep the
specifications and the code in step.

## Technical context

**Language and version**: GitHub Actions YAML; Python 3.11+ for the tools
**Primary dependencies**: actions/checkout v4, astral-sh/setup-uv v6 (uv 0.11.32), actions/setup-node v4 (Node 22),
Playwright 1.55.0
**Storage**: GitHub releases
**Testing**: pytest reads the workflows and runs the tools on planted repositories
**Target platform**: GitHub-hosted Ubuntu 24.04 runners
**Performance goals**: none
**Constraints**: tag pushes are refused from cloud sessions, so a release is made by raising the version; secrets
`PRONTO_READ_TOKEN` and `PRONTO_DISPATCH_TOKEN`
**Scale**: one release at a time (concurrency group `release`)

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | R-08 and R-09 enforce it |
| II. Pronto through its contract | The daily job proposes new pins; Pronto takes releases by dispatch |
| III. Local first | Not affected |
| IV. Source text is data | Not affected |
| V. Text twin | Not affected |
| VI. Measured | The budgets run in CI on the large fixture |
| VII. Read-only hosts | The web build is checked for no token and read-only paths |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | Actions and tools pinned |
| X. Released from main | Release on a version raise (R-07) |

## Project structure

- Owns: `.github/workflows/ci.yml`, `release.yml`, `contract-update.yml`, `tools/contract_update.py`,
  `tools/spec_trace.py`, `tools/spec_gate.py`, `tests/test_tools.py`, `tests/test_release_workflow.py`,
  `tests/test_spec_tools.py`, `specs/README.md`.

## Design

- The gate judges each commit, not the push as a whole, because the history is the record: a later commit that adds the
  record does not mend an earlier one that lacked it. A per-push check was refused for that reason.
- The gate's exemption is a commit trailer, visible forever in the history, rather than a list of paths: a path list
  would grow until it exempted everything.
- The trace checks that cited tests exist, not that they pass; the suite does that.
- The daily contract job's own commits carry a `Spec-exempt:` trailer, because a pin's change record is written when its
  pull request is reviewed.

## Complexity tracking

None.
