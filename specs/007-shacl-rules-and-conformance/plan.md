# Implementation plan: SHACL rules, shown, defined and checked

**Spec**: [spec.md](spec.md) | **Changes**: 015, 018, 020

## Summary

Make rules legible to non-specialists, writable without SHACL, and checkable on the user's own data in the browser and on
the server with identical results.

## Technical context

**Language and version**: Python 3.11+ (`src/prontoview/conform.py`, `rules.py`) and TypeScript (`client/src/conform.ts`,
`rules.ts`)
**Primary dependencies**: none at run time; pySHACL 0.40.2 and rdflib 7.6.0 in tests and the `validate` extra
**Storage**: rules are statements in the source; written through spec 008's editing
**Testing**: pytest; Node runs the page's checker on the same data
**Target platform**: local server, hosts, the browser
**Performance goals**: within spec 004's navigation budget for one term's rules
**Constraints**: no blank nodes written by the rule form; hosts use only `api/overview`, `api/term`, `api/search`
**Scale**: the Calderbank data's check runs on the hosted site

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each rule kind has a planted failure |
| II. Pronto through its contract | A Pronto record's rules are the contract's shapes |
| III. Local first | Checks of drafts run in the browser |
| IV. Source text is data | Messages and patterns are shown as text |
| V. Text twin | Rules are text first |
| VI. Measured | Covered by spec 004's budgets |
| VII. Read-only hosts | No form on a read-only source |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | pySHACL pinned as a test and `validate` dependency only |
| X. Released from main | Unchanged |

## Project structure

- Owns: `src/prontoview/conform.py`, `src/prontoview/rules.py`, `client/src/conform.ts`, `client/src/rules.ts`,
  `tests/test_rules.py`, `tests/browser/rules.cjs`.
- Extends: `tests/test_layers.py`, `tests/test_builder.py` for the check.

## Design

- A SHACL Core subset implemented twice (Python and TypeScript) was chosen over pySHACL at run time: pySHACL needs rdflib,
  which is too slow at scale and cannot run in the browser. The cost is two implementations, held equal by tests that
  run both on the same data and compare to pySHACL.

## Complexity tracking

| What bends | Why | Simpler way refused |
|---|---|---|
| Two checkers, one per language | Drafts are checked in the browser without a server | One server-side checker: published and hosted drafts would have no check |
