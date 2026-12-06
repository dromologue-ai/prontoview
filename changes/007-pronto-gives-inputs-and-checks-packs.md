# 007 Pronto gives the inputs and checks the packs

Tier: standard. 6 December 2026. Spec 002-first-release (P-06 and K-04 changed). Builds on Pronto changes 063 and 064.

## Scope
Makes true: ProntoView follows Pronto's contract 1.2.0. The edit forms are chosen by the classes each operation names and filled with the inputs Pronto gives for the record, so ProntoView holds no copy of Pronto's naming or field rules and a save drops nothing it does not show. With a Pronto checkout, the conformance kit checks every library pack through Pronto, so no pack is pending.
Would be wrong if: a form sent back unchanged alters the record; a form appears for a record no operation edits; a pack's check differs from the kit; or a planted wrong refusal passes.
Builds on: changes 002, 003 and 005; Pronto spec 023 V2-10 and V2-11.
Extends: `contract/lock.json` (1.2.0, digest 6926bc6e…, from Pronto main at 6a37729, as Pronto has published no contract release yet); `Authoring.record` and `check_pack`; `/api/record?iri=`; `conformance._packs`; the client's `operationForm`, which now keeps inputs Pronto gives no value for in a closed "Other inputs" section; the client's own class mapping and field guessing, removed.

## Oracle
`tests/test_server.py::test_a_form_is_filled_from_prontos_inputs_and_saving_them_changes_nothing`, `tests/test_page.py::test_a_pronto_record_is_edited_from_the_inputs_pronto_gives` (a real browser) and `tests/test_conformance.py` (no pack pending; a planted wrong pack refusal caught). Red run against the previous source with the new pin: 3 failed.

## Ship
Whole suite: 35 passed, 2 skipped (the large fixture, which CI supplies). `prontoview conformance --pronto` passes with 8 edits and no pack pending.
Verdict: the viewer now asks Pronto instead of guessing. Released as v0.2.0.
