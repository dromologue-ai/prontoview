# 046 A term opened while a source opens keeps the focus

Tier: small. 14 December 2026. Released with changes 038 to 045 as 0.18.0. Spec 005-views-and-layout (V-18 evidence added).

## Scope

Makes true that a term a person opens while a source is still opening stays open. Opening a source now also reads its questions and facets, so it takes a little longer, and its start point could take the focus from a term the person had already opened, closing any form they had begun. The page now counts each focus asked for, and a source that finishes opening after the person has moved leaves the focus where they put it.

Would be wrong if: the start point replaced a term the person opened, or a source opened with nobody moving had no focus.

Builds on: change 039. Extends: `client/src/main.ts`.

## Oracle

`tests/test_extensions.py::test_a_term_opened_while_a_source_opens_keeps_the_focus`: with a planted two-second delay in reading the source's facets, a term opened by search is still the focus three seconds later. Without the fix it reads red, the start point having taken the focus.

## Specify

Spec 005: V-18's acceptance row cites the new test.

## Ship

Released in 0.18.0 with changes 038 to 045.
