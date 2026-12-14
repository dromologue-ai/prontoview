# Implementation plan: the viewer contract and its conformance kit

**Spec**: [spec.md](spec.md) | **Changes**: 001, 002, 007, 013, 034, 036

## Summary

ProntoView must show an implementer's records faithfully without copying the implementer's rules. It owns the viewer
contract, pins it by version and digest, verifies it before use, and reads each implementer's vocabulary from the
declaration the implementer serves. It proves itself against the contract's conformance kit on every push, and an
implementer proves its service by running its own edit cases through ProntoView.

## Technical context

**Language and version**: Python 3.11+
**Primary dependencies**: the standard library (`tarfile`, `hashlib`, `json`); pyoxigraph 0.5.14 for reading fixtures and shapes
**Storage**: `contract/` in the repository and the wheel (force-included as `prontoview/contract`)
**Testing**: pytest; the edit cases run against `tests/reference_service.py`, a small implementer of the example vocabulary, so they run on every change
**Target platform**: the user's machine and CI
**Performance goals**: the large fixture is read within the budgets of spec 004
**Constraints**: no implementer's rule or term written by hand; no implementer depends on anything but a ProntoView release
**Scale**: the large fixture holds over a million statements

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Every C and K requirement has tests with planted defects |
| II. Implementers through the contract | This feature is that principle: the lock, the checks, the declaration, the kit |
| III. Local first | An authoring service is reached locally; off the machine it must be HTTPS (spec 004 S-02) |
| IV. Source text is data | Fixture text and declarations are read as data |
| V. Text twin, WCAG 2.2 AA | Not affected |
| VI. Measured | The large fixture's budgets are measured in CI (spec 004) |
| VII. Read-only hosts | Not affected |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | The contract is pinned by digest; the contract's own files stay Apache 2.0 |
| X. Released from main | A contract change is released like any change |

## Project structure

- Owns: `src/prontoview/contract.py`, `src/prontoview/conformance.py`, `contract/`, `tests/test_contract.py`,
  `tests/test_conformance.py`, `tests/reference_service.py`, `tests/reference/edits.json`.
- Extends: `src/prontoview/cli.py` (`contract`, `conformance`), `src/prontoview/index.py` (declared roles),
  `.github/workflows/ci.yml` (the kit step).

## Design

- The lock names the archive and its digest; every file is checked against the archive's manifest as well, so a file
  swapped inside a re-digested archive is still caught.
- Contract 2.0.0 (change 036) carries no implementer's vocabulary. Until then the contract held one implementer's
  vocabulary, shapes, operation table and pack formats, so the viewer could serve that implementer alone and any change
  to its vocabulary needed a new contract. Now the implementer declares its vocabulary and ProntoView reads it, so the
  two stay distinct: the contract says how to declare, and the implementer says what.
- The declaration is checked by hand-written rules in `contract.py` that agree with `declaration.schema.json` on every
  structural defect the kit plants, so the base install needs no JSON Schema library. Two rules the schema cannot say
  (a version IRI holding its version, an operation listed once) are checked here alone.
- Forms are filled from the implementer's `GET /v1/records`, so ProntoView guesses no field rule.
- The kit's example vocabulary, Shelf, is fictional and lives under `example.org`, so the kit says nothing about any
  real implementer.
- A skipped part of the kit fails the run: a green run must mean every part was checked.

## Complexity tracking

None.
