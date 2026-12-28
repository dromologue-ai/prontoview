# Implementation plan: an implementer's operations with no record chosen

**Spec**: [spec.md](spec.md) | **Changes**: 097

## Summary

The contract gains optional words about an operation and one optional reading, what an operation starts from. The page
draws every form from them. Contract 2.1.0; an implementer of 2.0 needs no change.

## Technical context

**Language and version**: Python 3.11+ for the server, TypeScript for the page
**Primary dependencies**: none new
**Storage**: none here; the implementer's service keeps what is changed
**Testing**: pytest and Playwright against `tests/reference_service.py`, with and without starting inputs
**Performance goals**: the budgets of spec 004 do not move
**Constraints**: no implementer's term or rule in the code; hosted and published views stay read-only

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each requirement has its test, with planted refusals and bad answers |
| II. The contract is ours | The new reading and words are in the contract, optional, and every edit is a declared operation |
| III. Local first and closed by default | The one new path is on the local server, behind the same token |
| IV. Source text is data | Titles, hints, choices and refusals are set as text |
| V. Text twin, WCAG 2.2 AA | Ordinary labelled controls, worked by keyboard in the test; hints are tied to their inputs, outcomes are announced |
| VI. Measured | The benchmark is unchanged |
| VII. Read-only hosts | No form and no path |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | Nothing added |
| X. Released from main | Unchanged |

## Decisions

- **The vocabulary is edited by operations, not by sending its document back.** The contract can serve a whole document,
  but a page that wrote one would have to know its layout, which is the implementer's.
- **A class or a concept is a record.** An operation names `owl:Class` or `skos:Concept`, and the forms of spec 008 then
  serve it with nothing more.
- **The page does not stop a form with a required input left empty.** The implementer decides, and says so in its words.
- **The new record is found, not announced.** The server compares the things of the operation's classes before and after,
  so an implementer of contract 2.0 needs to say nothing.

## Project structure

- Owns: `client/src/operations.ts`, `tests/test_operations.py`, `tests/browser/operations.cjs`.
- Uses: `src/prontoview/server.py` (`begin`, `operate`), `src/prontoview/contract.py`, `client/src/main.ts`.
