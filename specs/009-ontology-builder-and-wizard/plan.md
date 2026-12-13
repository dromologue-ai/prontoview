# Implementation plan: the ontology builder, the wizard and the shipped skills

**Spec**: [spec.md](spec.md) | **Changes**: 020, 021, 022, 024, 029

## Summary

ProntoView includes the build-an-ontology skill's builder, uses the same standards and stays in step with the skill by a
locked copy, never a fork.

## Technical context

**Language and version**: Python 3.11+ and TypeScript 5.9
**Primary dependencies**: rdflib 7.5.0, pySHACL 0.30.1 and PyYAML 6.0.3 in the `validate` extra; ROBOT optionally
**Storage**: `builder/` and `skills/` in the repository and the wheel; wizard state in the workspace
**Testing**: pytest; the official MCP client; Playwright
**Target platform**: a model harness over MCP, a terminal, the page
**Performance goals**: none beyond spec 004
**Constraints**: the copy is made only by the skill repository's `tools/builder_kit.py --sync-to`; never edited here
**Scale**: ontologies a team writes by hand

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | O requirements each have tests with planted defects |
| II. Nothing copied by hand | The kit is a locked copy, checked on every push and against the skill's own |
| III. Local first | The wizard and `view_in_browser` run on the person's machine |
| IV. Source text is data | Typed answers become literals, never Turtle |
| V. Text twin | Archetype colours are always said in words too |
| VI. Measured | Not affected |
| VII. Read-only hosts | The builder edits only local files or drafts |
| VIII. Three site addresses | Not affected |
| IX. Open, attributed | The archetypes are credited to Coad, Lefebvre and De Luca everywhere they appear |
| X. Released from main | A kit resync bumps the version and releases |

## Project structure

- Owns: `src/prontoview/builder.py`, `src/prontoview/wizard.py`, `builder/`, `skills/`, `tests/test_builder.py`,
  `tests/test_wizard.py`, `tests/browser/builder.cjs`, `docs/wizard.md`, `docs/agents.md`.
- Extends: `src/prontoview/cli.py` (`kit`, `validate`, `wizard`, `skills`), the MCP tools (spec 010).

## Design

- The kit's home is here (change 034): edit `builder/` or `skills/build-an-ontology`, run `tools/builder_kit.py --lock`,
  and release. dromologue-pronto and dromologue-skills take the skill from a release. There is one source of the kit,
  as before; it moved so that ProntoView takes from Skill-O alone, under Justin's one-route rule of 13 December 2026.

## Complexity tracking

None.
