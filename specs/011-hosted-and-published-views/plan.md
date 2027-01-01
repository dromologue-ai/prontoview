# Implementation plan: hosted and published views

**Spec**: [spec.md](spec.md) | **Changes**: 005, 010, 012, 014, 017, 019, 025, 027, 028

## Summary

One page, three places: the local server, a host running ProntoView's reading code read-only, and a static folder read
in the browser. The live hosted viewer on Dromopronto is ProntoView's acceptance test.

## Technical context

**Language and version**: Python 3.11+ and TypeScript 5.9
**Primary dependencies**: as specs 004 and 005
**Storage**: none on the host beyond the sources it chooses to serve
**Testing**: pytest; Playwright against a stand-in host and a plain file server; the live site daily
**Target platform**: Dromopronto (Python), any static host (Skill-O's site)
**Performance goals**: publishing limited to 50,000 statements, so the browser reads them quickly
**Constraints**: hosts get no new path for any feature: `api/overview`, `api/term`, `api/search` only
**Scale**: large sources need a host running the reading code

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | H requirements written for change 027's behaviour, each with tests |
| II. Pronto through its contract | Pronto takes each release as a consumer; it names no viewer in its files |
| III. Local first | A published view reads only its own folder |
| IV. Source text is data | Host-supplied titles and links are text; only relative or http(s) links |
| V. Text twin | Same page, same twins |
| VI. Measured | The 50,000-statement limit |
| VII. Read-only hosts | This feature is that principle |
| VIII. Three site addresses | The masthead menu, checked on the build and the live site |
| IX. Open and pinned | Typefaces shipped; Playwright pinned |
| X. Released from main | The site check finds the served release (change 019) |

## Project structure

- Owns: `src/prontoview/hosted.py`, `src/prontoview/publish.py`, `tools/web_build.py`, `tools/served_release.py`,
  `tests/test_publish.py`, `tests/test_site.py`, `tests/test_served_release.py`, `tests/site/site.cjs`,
  `tests/browser/published.cjs`, `docs/hosting.md`, `.github/workflows/site.yml`, and from change 059
  `client/src/guide.ts`, `tests/test_guide.py`, `tests/browser/guide.cjs` and `docs/build-your-own.md`.

## Design

- Published views reuse the draft code path in the browser, so no second reader exists.
- A host's menu is accepted and not drawn (change 028): the page runs on people's own machines and must not carry
  another site's navigation.

- The guide downloads skills from the release's own assets on GitHub rather than from the host, so every host offers
  them without serving more files, and what the page offers is what that release published (change 059).

- A published site has no server to send a header, and a policy written in a page cannot refuse frames, so the page's script
  looks at the pages round it: one it cannot read is of another origin (change 100).

- A look is worked out in Python alone and given to the page as values for its tokens, so a pair is judged in one place, before
  the page is served, and the page needs no rule for it (change 103).

## Complexity tracking

None.
