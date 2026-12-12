# 025 The host's menus and ProntoView's own look

Version 0.11.0. 12 December 2026.

## Scope

A host's frame may now carry `groups` (up to six labelled lists of links, a link marked `paid` drawn apart), a same-site
`logo` path and a `section_label`. ProntoView draws one masthead row: the brand, which opens the host's menu on hover,
focus or tap; then the section's name and the current page, which open the section's pages the same way. CSS alone opens
both, so a host's no-script policy holds. The band of section links is gone. Anything else in a frame is dropped by
`clean_frame`, and a logo that is not a same-site path is refused.

ProntoView now looks like itself inside a host: a plum masthead where the Dromopronto site's is orange, an orange diamond
mark, a plum-tinted rail, and a ProntoView tag closing the row when a host frames it under another name. Selection and the
one action stay orange. Every text and ground pair still meets WCAG 2.2 AA.

## Evidence

`tests/test_look.py` checks the plum band, the frame's groups, logo and section name, and refuses a planted external and a
protocol-relative logo. `tests/site/site.cjs` checks the live site has no band and the plum masthead. Full suite 105 passed.
