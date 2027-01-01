# Tasks: hosted and published views

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] The reproducible web build and `ReadOnlyViewer` (change 005)
- [x] T002 [US1] The site check with planted defects (changes 010, 011, 012, 014, 015, 016)
- [x] T003 [US1] The site check fails loudly (change 017) and holds the served release (change 019)
- [x] T004 [US2] `tests/test_publish.py` with planted settings (change 027)
- [x] T005 [US2] The 50,000-statement limit with a planted limit (change 031)
- [x] T006 [US3] The three sites and no host frame (change 028)

## Phase 2: behaviour

- [x] T007 [US1] `prontoview.hosted.ReadOnlyViewer` and `tools/web_build.py` (change 005)
- [x] T008 [US1] The host's frame and look (change 014), then the brand's menus (change 025)
- [x] T009 [US2] `prontoview publish` (change 027)
- [x] T010 [US3] ProntoView's own menu (change 028)

## Phase 3: specification and release

- [x] T011 This folder; H-01 to H-04 written (change 031)

## Changes 040 to 045: readings on a published site, and its measured size

- [x] T012 `publish.py`: readings worked out and written beside each source, linked files copied (changes 040 to 043)
- [x] T013 `tests/test_published_size.py` and `tests/browser/size.cjs`: the largest site measured against its budgets; the limit raised to 200,000 statements (change 045)

## Change 059: build your own

- [x] T014 [US4] `client/src/guide.ts`, the Build your own panel and `#build`; `docs/build-your-own.md`; the site check's skills step; `tests/test_guide.py` and `tests/browser/guide.cjs` (change 059)

## Change 067: the title links back to the site

- [x] T015 `client/src/main.ts`: the brand is a link to the host's own site where it names one; `tests/browser/official.cjs` and `tests/browser/published.cjs` (change 067)


## Change 080: failures that recurred

- [x] T016 `tools/served_release.py` and `tests/site/site.cjs` wait through 502, 503 and 504 for up to ten minutes; `tests/test_served_release.py` and `tests/test_site.py` (R-06) (change 080)

## Change 100: arriving from a step of another page

- [x] T017 `client/src/arrival.ts`: a way back to the reader's own page, judged as the browser resolves it (V-66) (change 100)
- [x] T018 `hosted.py`, `publish.py`, `server.py`: framing by the same origin where it is asked for, and the compact form (V-67, V-68) (change 100)

## Open

- [ ] Hosted sources from the Pronto hub's API with the person's own sign-in (design stage 5).

## Change 103: a host's own colours

- [x] T019 `src/prontoview/look.py`, `hosted.py`, `publish.py`, `cli.py`: a look checked, worked out and given to the page; `tests/test_host_look.py` (V-69, V-70) (change 103)
- [x] T020 `client/src/theme.ts`, `ring.ts`, `map.ts` and `app.css`: the look worn, and put aside for the person's own choice; `tests/browser/look.cjs` (V-69, V-71) (change 103)
