# 043 Pictures and documents beside a source

Tier: medium. 14 December 2026. Released with changes 038 to 042, 044 and 045 as 0.18.0. Spec 005-views-and-layout (V-22 to V-24 added).

## Scope

Makes true that a term's pictures and documents are shown with it, safely. A term's `foaf:depiction`, `foaf:img` or `schema:image` is a picture, and its `foaf:page`, `schema:subjectOf` or `dcat:downloadURL` a document. A picture beside the source is shown, with its name as its text alternative; a document beside it is offered to open; an address on the web is a link the person opens, never fetched by ProntoView; anything else is named and not shown.

ProntoView reads a file only when a term of the source names it, it lies in a folder the source or its ontology is read from, it is of a listed kind and it is no larger than 8 MB. Publishing copies such files into the site under `files/NAME/`, up to 64 MB in all, and names them by their place in the site, so no folder of the publisher's computer reaches it. Hosts answer through `api/file`, which refuses an address on the web.

Would be wrong if: a file no term names, one outside the source's folders or one on the web were read; a missing file were offered; a file larger than the limit were read; or a published site named a folder on the publisher's computer.

Builds on: change 040. Extends: `readings.py`, `server.py`, `hosted.py`, `publish.py`, `client/src/readings.ts`, `client/src/main.ts`, `client/src/local.ts`.

## Oracle

`tests/test_readings.py`: the platform's picture and charter shown, its web page a link, a missing picture and one outside the folder named and not shown; a file no term names, one outside, one on the web and one missing each refused; a planted small limit refuses a file. `tests/test_publish.py::test_a_published_site_carries_its_readings_and_no_local_path`. In a real browser, the picture shown, the charter downloaded and the published site's copy shown.

## Specify

Spec 005: V-22 to V-24 with their acceptance rows; task T016.

## Ship

Released in 0.18.0.
