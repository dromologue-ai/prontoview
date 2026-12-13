# Implementation plan: the Pronto contract and its conformance kit

**Spec**: [spec.md](spec.md) | **Changes**: 001, 002, 007, 013

## Summary

ProntoView must show Pronto's records faithfully without copying Pronto's rules. It pins Pronto's published viewer
contract by version and digest, verifies it before use, reads every Pronto rule from it, and proves itself against the
contract's conformance kit on every push.

## Technical context

**Language and version**: Python 3.11+
**Primary dependencies**: the standard library (`zipfile`, `hashlib`, `json`); pyoxigraph 0.5.13 for reading fixtures
**Storage**: `contract/` in the repository and the wheel (force-included as `prontoview/contract`)
**Testing**: pytest; the edit and pack checks run against an implementer's authoring service, which Pronto does in its own checks with `prontoview conformance --pronto` (change 034); here they run only when `PRONTO_CHECKOUT` is given
**Target platform**: the user's machine and CI
**Performance goals**: the large fixture is read within the budgets of spec 004
**Constraints**: no Pronto rule written by hand; Pronto never depends on ProntoView
**Scale**: the large fixture holds over a million statements

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Every C and K requirement has tests with planted defects |
| II. Pronto through its contract | This feature is that principle: the lock, the checks, the kit |
| III. Local first | Pronto's authoring service is reached locally; off the machine it must be HTTPS (spec 004 S-02) |
| IV. Source text is data | Fixture text is read as data |
| V. Text twin, WCAG 2.2 AA | Not affected |
| VI. Measured | The large fixture's budgets are measured in CI (spec 004) |
| VII. Read-only hosts | Not affected |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | The contract is pinned by digest; the contract's own files stay Apache 2.0 |
| X. Released from main | A new pin is proposed by the daily job (spec 012 R-02) and released like any change |

## Project structure

- Owns: `src/prontoview/contract.py`, `src/prontoview/conformance.py`, `contract/`, `tests/test_contract.py`,
  `tests/test_conformance.py`.
- Extends: `src/prontoview/cli.py` (`contract`, `conformance`), `.github/workflows/ci.yml` (the kit step).

## Design

- The lock names the archive and its digest; every file is checked against the archive's manifest as well, so a file
  swapped inside a re-digested archive is still caught. A hand-written copy of Pronto's operation fields was refused:
  it would drift on Pronto's first release.
- Forms for Pronto records are filled from Pronto's `GET /v1/records` and packs are judged by `POST /v1/packs/check`
  (contract 1.2.0, change 007), so ProntoView guesses neither.
- A skipped part of the kit fails the run: a green run must mean every part was checked.

## Complexity tracking

None.
