# 014 The Pronto site's look, its typefaces and its frame

Tier: medium. 7 December 2026. Spec 002-first-release (P-09 changed, V-09 added, R-06 extended). Owner's request of 7 December 2026: "the prontoview isnt in the style of the rest of the site and it needs to be."

## Scope
Makes true: the page wears the Pronto site's look, as `hub/src/pronto_hub/site.css` draws it: the dark ground (#0b0b0c), paper-white type, gold for the one action and the marks, square 2px corners, mono uppercase eyebrows and brand. Newsreader, IBM Plex Sans and IBM Plex Mono now ship with ProntoView as seven `.woff2` faces with `fonts.css` (written by `tools/fonts.py` from pinned Fontsource packages, all under the SIL Open Font Licence), so the page looks the same everywhere and still loads nothing from elsewhere. A host may pass a `frame`, its brand, product, sections and section pages, and the page draws them as the site's masthead; without one it names ProntoView. The source's kind, title and description sit in a workbench heading under the masthead, with the actions beside the title. The picture and the map take dark colours.
Would be wrong if: the page fetched anything from another origin, a link the host passes ran script, a vocabulary no longer opened as its table, or any earlier page test failed.
Builds on: changes 003, 010 and 012. Extends: `static/app.css`, `static/index.html`, `static/fonts.css` (new), `client/src/main.ts`, `client/src/ring.ts`, `client/src/map.ts`, `client/src/api.ts`, `server.py` (`clean_frame`, `Session(frame=)`), `hosted.py` (`ReadOnlyViewer(frame=)`), `tools/web_build.py`, `tools/fonts.py` (new), `NOTICE`.

## Asks of Pronto
The viewer page's policy must add `font-src 'self'`, and the viewer's static file types must include `.woff2` (`font/woff2`). Pronto should pass `frame` with the site's brand, its four sections (Explore current) and the Explore pages (Ontology viewer current).

## Oracle
`tests/test_site.py`: a stand-in host with a frame passes the site check, which now checks the dark ground, that the three typefaces load, that the site's navigation surrounds the viewer with the current section marked, and that a planted `javascript:` link in the frame becomes no link. Planted defects: a host whose policy refuses fonts (Pronto's policy before this change) fails "the site typefaces load"; a bare host fails "the site's navigation round the viewer". `tests/test_tools.py`: the web build carries the fonts.

## Ship
Pushed to main; released with the next version.
