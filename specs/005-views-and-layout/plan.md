# Implementation plan: views, layout and the look

**Spec**: [spec.md](spec.md) | **Changes**: 003, 004, 011, 012, 014, 016, 023, 025

## Summary

A browser client that holds no copy of the ontology, draws only what is asked for, gives every picture a text twin, and
wears the Dromopronto look with every colour pair at WCAG 2.2 AA.

## Technical context

**Language and version**: TypeScript 5.9.3, bundled by esbuild 0.25.10 into `src/prontoview/static/app.js` (committed)
**Primary dependencies**: none at run time beyond the bundle; n3 2.13.12 for drafts (spec 008); IBM Plex Sans, IBM Plex
Mono and Newsreader from `@fontsource`, shipped as `.woff2` under the SIL Open Font Licence
**Storage**: none; positions a person moved last for the visit
**Testing**: pytest drives Playwright 1.55.0 through Node scripts in `tests/browser/`
**Target platform**: current Chromium, Firefox and Safari
**Performance goals**: 60 frames a second panning the map at 50,000 tiles
**Constraints**: no inline script, no markup from source text, no font or script from another origin
**Scale**: about ten terms read at a time; groups split past ten

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each P, V and M requirement has a browser or unit test |
| II. Pronto through its contract | Pronto records' shapes come from the contract |
| III. Local first | The page talks only to its own origin |
| IV. Source text is data | Text is set with `textContent`; only relative or http(s) addresses become links |
| V. Text twin, WCAG 2.2 AA | The picture and its twin, the map and its twin, are built from one list; contrast is computed in tests |
| VI. Measured | The map's frame rate is measured on every run |
| VII. Read-only hosts | The same page runs read-only on hosts (spec 011) |
| VIII. Three site addresses | The masthead menu (spec 011 V-09) |
| IX. Open and pinned | Fonts are OFL and bundled; client dependencies pinned in `client/package.json` |
| X. Released from main | CI fails when the committed build differs from a fresh one |

## Project structure

- Owns: `client/src/main.ts`, `ring.ts`, `map.ts`, `dom.ts`, `api.ts`, `src/prontoview/static/`, `tests/test_page.py`,
  `tests/test_look.py`, `tests/browser/page.cjs`, `crowd.cjs`, `radial.cjs`, `map.cjs`, `vocab.cjs`.
- Extends: `src/prontoview/views.py` for the table and map answers.

## Design

- Radial layout with collision: labels push each other apart, and a label cut short keeps its full text in its title
  and the twin (changes 011, 012). A force-directed layout was refused: it moves on every visit and hides overlaps
  rather than removing them.
- Every node is a button laid over the drawing, so keyboard and screen reader reach the same things the pointer does.
- WebGL with a 2D canvas fallback; panning changes only the view transform.

## Complexity tracking

None.
