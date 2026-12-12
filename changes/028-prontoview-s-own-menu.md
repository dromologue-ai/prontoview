# 028 ProntoView's own menu: three sites and nothing else

Version 0.13.0. 12 December 2026.

## Scope

Makes true: the owner's request of 12 December 2026, 21:28. On the hosted viewer the brand opened the whole Dromopronto menu,
and a "Tools · The viewer" menu sat beside it. ProntoView is downloaded and run on people's own machines, so it must not carry
a host's menu or hard-code any site's address except three. The masthead is now always ProntoView's own: the diamond and the
name, which open a menu of Dromopronto (https://dromopronto.ai/), Skill-O (https://skill-ontology.ai/) and dromologue.ai
(https://dromologue.ai/) on hover, focus or tap, with CSS alone. A host's `frame` is accepted, so older hosts keep working,
and not drawn; `clean_frame` is removed. The host's link back to its own site (V-07) stays.

Would be wrong if: any host's menu or section pages appeared in the masthead; the build named any other address on those
three sites; or the menu needed a script to open.

Builds on: change 025 (the menus that open from the brand), change 014 (the frame, now withdrawn). Extends: `renderFrame` and
`SITES` in `client/src/main.ts`, `Session.frame` (always None), the change 028 block of `app.css`, spec V-09 (changed),
`docs/hosting.md`.

## Evidence

`tests/test_look.py`: the menu's three addresses in order; no other address on dromopronto.ai or skill-ontology.ai in the
built `app.js`, and dromologue.ai only as the site and its namespace IRIs; a planted host frame not kept. `tests/test_site.py`
passes a host frame and sees only ProntoView's three links; `tests/site/site.cjs` checks the same on the live site.
Full suite: 122 passed, 2 skipped.
