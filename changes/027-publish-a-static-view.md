# 027 Publish a static view

Version 0.12.0. 12 December 2026.

## Scope

Asked for by the owner on 12 December 2026, so that the Skill-O site can show its worked example in ProntoView. That
site is a static site, with no server to run ProntoView's reading code, and until now every host had to run that code.

`prontoview publish OUT --source NAME=FILE ...` writes a static site into OUT: the page, its script, style and
typefaces, each source's Turtle, and `sources.json`, which names each source's file, title, description and kind, and
for data the source it is mapped onto. Any static host serves OUT as it is. The page the command writes carries a
`prontoview-published` meta tag naming that file; the page reads the files and answers every view in the browser, with
the same code that answers a draft, so the picture, table, map, text, rules and the check of data against its ontology's
rules all work. A published source is read-only: it is never kept in the browser's storage, never changed and never
deleted, and a change to one is refused. A visitor can still create or open their own drafts beside it.

The page the local server and a hosting site serve has no such tag, so it never asks for `sources.json`. Publishing is
for small sources: the command refuses more than 50,000 statements, and a large source still needs a host that runs
the reading code, as `docs/hosting.md` describes.

## Evidence

`tests/test_publish.py` publishes an ontology and data mapped onto it, serves the folder with a plain file server and
drives the page in Chromium: both sources are offered, the check of the data finds exactly the two planted faults (two
owners, a status outside the list) with their rules' messages, nothing is kept in the browser, the console shows no
error, and the host is asked only for the page, `sources.json` and the two files. Seven planted bad settings are refused
(a bad name, a missing file, data mapped onto a source not given, a mapping onto data, an unknown kind, a `javascript:`
home link, no source at all), as is a file that is not Turtle. A test checks the served page carries no published tag.
Full suite 122 passed, 2 skipped.
