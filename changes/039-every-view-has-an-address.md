# 039 Every view has an address

Tier: small. 14 December 2026. Released with changes 038 and 040 to 045 as 0.18.0. Spec 005-views-and-layout (V-18 to V-20 added).

## Scope

Makes true that a person can bookmark, reload or send exactly what they are looking at, and go back and forward through what they looked at. Until now the page kept its state only in memory, so a reload or a shared link opened the first source's starting view.

The page writes the source, layer, view, focus, class, table filter, question and compared source after `#` in its address (`client/src/address.ts`), reads them when it opens and when a person goes back or forward, and adds a step for each new place but replaces it while the same view is refined. With no address, the first focus is the source's first start point (change 040).

Would be wrong if: a reloaded address opened another view, back did not return to the last place, typing in a filter filled the history, the session token appeared in the address, or a published site's source could not be named by its name.

Builds on: change 003 (the browser client). Extends: `client/src/main.ts`.

## Oracle

`tests/test_extensions.py::test_the_page_offers_every_new_reading` in a real browser: the first address names its source and start point and no token; an address opens a question; choosing another adds a step; back returns to the first; an address opens a class's table; an address opens a term on a published site.

## Specify

Spec 005: V-18 to V-20 with their acceptance row, task T014, and the register.

## Ship

Released in 0.18.0 with changes 038 and 040 to 045.
