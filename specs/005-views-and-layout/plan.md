# Implementation plan: views, layout and the look

**Spec**: [spec.md](spec.md) | **Changes**: 003, 004, 011, 012, 014, 016, 023, 025, 069

## Summary

A browser client that holds no copy of the ontology, draws only what is asked for, gives every picture a text twin, and
wears the Dromopronto look with every colour pair at WCAG 2.2 AA.

## Technical context

**Language and version**: TypeScript 5.9.3, bundled by esbuild 0.25.10 into `src/prontoview/static/app.js` (committed)
**Primary dependencies**: none at run time beyond the bundle; n3 2.13.12 for drafts (spec 008); IBM Plex Sans, IBM Plex
Mono and Newsreader from `@fontsource`, shipped as `.woff2` under the SIL Open Font Licence
**Storage**: none on the server; the chosen theme (change 069) is kept in the browser's local storage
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

- Owns: `client/src/main.ts`, `ring.ts`, `map.ts`, `dom.ts`, `api.ts`, `personal.ts`, `src/prontoview/personal.py`, `src/prontoview/static/`, `tests/test_page.py`,
  `tests/test_look.py`, `tests/browser/page.cjs`, `crowd.cjs`, `radial.cjs`, `map.cjs`, `vocab.cjs`.
- Extends: `src/prontoview/views.py` for the table and map answers.

## Design

- Radial layout with collision: labels push each other apart, and a label cut short keeps its full text in its title
  and the twin (changes 011, 012). A force-directed layout was refused: it moves on every visit and hides overlaps
  rather than removing them.
- Every node is a button laid over the drawing, so keyboard and screen reader reach the same things the pointer does.
- WebGL with a 2D canvas fallback; panning changes only the view transform.
- A person's own marks (change 053) are kept in a JSON file beside the source, never in it, so the ontology stays as its
  authors wrote it and the marks can be kept or shared apart from it. A file beside the source was chosen over the
  cache folder so the marks travel with the project and can be put under version control with it; over statements in a
  separate RDF graph so a person can read and mend them by hand. Moved terms are kept as fractions of the picture, so
  they land in the same place in a window of another size. Where the server cannot write, the browser keeps the same
  file.
- Light and dark (change 069). Each colour token is written once, as `light-dark(light, dark)`, and the root's
  `color-scheme` decides which side is used: `light dark` follows the device, and `data-theme="light"` or `"dark"` on
  the root, set by `client/src/theme.ts` from the person's choice, fixes it. Two other ways were weighed: a second
  block of tokens under a `prefers-color-scheme` query and again under a class, which writes every dark value twice
  and lets the two drift; and a second stylesheet, which a host would have to serve and allow. The device's theme is
  read by the stylesheet before any script runs, so a page that follows the device never shows the wrong theme first;
  a theme chosen against the device is set by the page's script, which may follow the first paint. The diagrams' sheet
  stays light, because VOWL and UML fix their colours against white. The picture's dots and lines and the map's tiles
  are drawn on a canvas, which the stylesheet cannot reach, so `ring.ts` and `map.ts` take dark colours of their own
  when the theme is dark and draw again when it changes. `light-dark()` needs a browser from 2024 on (Chromium 123,
  Firefox 120, Safari 17.5); an older one shows its own default colours.
- The actions (create, open a file, map data, download, delete, high contrast) sit in one menu beside the title, so the
  heading keeps only what is open and the controls that change the view.
- The picture follows VOWL 2 (change 056), the open notation for OWL ontologies, rather than a look of ProntoView's own,
  so a person who knows another VOWL tool reads it at once. The notation's colours and shapes are kept; its
  force-directed layout is not, since the radial layout keeps every label clear of every other (P-03). A link's label
  is one more label in that layout, placed half way along its line. Which element a term is, is worked out by the
  server (`notation.py`) and, for drafts, by the same rules in `local.ts`, so the page only draws.
- The links are a part of the tree of their own, so the hierarchy of classes holds classes alone, as an OWL hierarchy
  does. A class in no hierarchy is listed at the top of the classes, so the tree shows every class.

## Complexity tracking

None.
