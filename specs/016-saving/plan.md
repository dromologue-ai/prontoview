# Implementation plan: saving in an account

**Spec**: [spec.md](spec.md) | **Changes**: 090

## Summary

The page signs the person in to a service its host names and sends each draft they save there as Turtle, whole, with the
revision it was made from.

## Technical context

**Language and version**: TypeScript in the page; Python 3.11+ for `prontoview publish`
**Primary dependencies**: none new; the browser's `fetch`, Web Crypto and Web Locks
**Storage**: drafts as before (spec 008); the key, and which draft is which saved ontology, in the browser's local storage
**Testing**: pytest and Playwright against `tests/saving_stand_in.py`; no test reaches a real service
**Target platform**: any site written by `prontoview publish`
**Performance goals**: the budgets do not move; nothing here runs until the person signs in
**Constraints**: a static host, so no secret and no server of ours; the viewer contract is untouched
**Scale**: ontologies of the size drafts have, a few megabytes each

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each requirement has a planted refusal |
| II. The contract is ours | The viewer contract does not change; the save interface is a separate document, for any service |
| III. Local first and closed by default | Nothing is offered unless a host asks, and nothing is sent until the person signs in |
| IV. Source text is data | What the service answers is shown as text; what it returns is read as a file is |
| V. Text twin, WCAG 2.2 AA | Buttons and words only; each outcome is announced, and the focus stays where the person was working |
| VI. Measured | Not affected |
| VII. Read-only hosts | Amended by change 090: the host still receives only GETs; a person may save their own drafts to a service that the host names |
| VIII. Three site addresses | The page's code names no service; the site's own tool names Dromopronto |
| IX. Open and pinned | No new dependency |
| X. Released from main | Unchanged |

## Decisions

- **The key is kept in the browser's local storage**, so that a person who comes back is still signed in. A script on the same
  site could read it, so the key opens saved ontologies and nothing else, the page carries its own policy (A-06), and each
  use of the refresh token replaces it. The simpler way refused: keep no key and sign in at every visit.
- **A whole ontology is sent at each save.** Sending only what changed would need the service to understand it.
- **A clash is refused and shown, never merged.** Merging two people's ontologies is a judgement, not a calculation.

## Project structure

- Owns: `client/src/account.ts`, `client/src/saving.ts`, `docs/saving.md`, `tests/test_saving.py`,
  `tests/saving_stand_in.py`, `tests/browser/saving.cjs`.
- Uses: `client/src/local.ts` and `client/src/start.ts` (spec 008), `src/prontoview/publish.py` (spec 011),
  `tools/official_site.py` (spec 012).
