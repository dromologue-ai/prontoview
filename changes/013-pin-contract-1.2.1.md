# 013 Pin viewer contract 1.2.1

Tier: small. 6 December 2026. Spec 002-first-release (C-01, unchanged in wording). Pronto published viewer-contract-v1.2.1 from 2a02b9a. Its only change from 1.2.0 is that the kit fixtures' example namespaces moved from example.org/pronto-demo/ to https://dromologue.ai/ns/examples/.

## Scope
Makes true: ProntoView pins contract 1.2.1 by its digest, and its own tests name the kit's new example namespaces. `tools/contract_update.py pin` now reads the release asset through the REST API, because `gh release download` is refused where GraphQL is not offered.
Would be wrong if: any fact, edit or pack of the 1.2.1 kit, or the large fixture, gives a different answer.
Builds on: changes 001, 005 and 007. Extends: `contract/`, `tools/contract_update.py`, `tests/test_server.py`, `tests/test_views.py`.

## Oracle
The whole suite with a Pronto checkout and the release's large fixture: the conformance kit passes on every fixture, edit and pack, with nothing pending.

## Ship
Release v0.4.1; Pronto takes it on the release dispatch.
Verdict: 63 tests pass with the large fixture and a Pronto checkout.
