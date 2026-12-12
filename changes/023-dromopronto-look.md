# 023 ProntoView in the Dromopronto look

Tier: standard. 12 December 2026. Spec 002-first-release (P-09 and R-06 changed). Owner's request of 12 December 2026: "prontoview needs to be a bit more prefessional but it cant look weird when loaded by the site", and, on seeing the mock-up, "go with the orange for prontoview - update the prontoview repo".

## Scope
Makes true: ProntoView wears the look the Dromopronto site moved to the same day (Pronto change 157). The masthead is the site's burnt orange band with white type; the workspace is white with thin warm-grey lines and a pale rail for the hierarchy; orange marks only the one action and what is selected; plum marks labels, groups, rules and the data layer switch; IBM Plex Sans replaces Newsreader for headings and reading text. In the picture, terms are white pills on a faint dot grid and the focus is orange; the canvas dots and the map's tiles use light tints of the same colours. High contrast keeps dark text on the light ground.
Would be wrong if: a text and ground pair fell below WCAG 2.2 AA, in either contrast mode; the hosted page looked unlike the site around it; the radial layout overlapped or a dragged term did not stay where it was dropped; or the standalone download lost its own masthead.
Builds on: change 012 (radial layout), 014 (the site look, bundled fonts, the host frame). Extends: `src/prontoview/static/app.css` (the tokens, the high-contrast tokens, and a change 023 block), `client/src/ring.ts` and `client/src/map.ts` (canvas colours), `tests/site/site.cjs` (the look check).

The token names (`--gold`, `--gold-ink` and their kin) are kept so a host that sets them still works; their values are now the orange.

## Oracle
`tests/test_look.py`, four tests: the tokens are the site's orange, plum and white; seventeen text and ground pairs meet 4.5:1; the high-contrast pairs do too; and the earlier gold on white fails the same check (the planted defect). The radial test's two sizes still pass; it failed at 1024 by 700 with larger pills, which were reverted to the earlier padding. The site check now looks for the white ground and the orange masthead, and the rest of the suite is unchanged: 103 passed, 2 skipped.

## Ship
Release v0.9.0; Pronto takes it through its viewer-release dispatch and serves it at its next deploy.
