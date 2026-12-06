# 001 Pin Pronto's viewer contract

Tier: first. 6 December 2026. Specs: 001-design (staying in step), 002-first-release (C-01 to C-03).

## Scope
Makes true: ProntoView names one Pronto viewer contract, version 1.1.0, by the SHA-256 digest of its archive, and refuses to read a contract whose archive or any file disagrees with the lock or the archive's manifest.
Would be wrong if: a changed archive, or a file changed and repacked under a matching lock, is read without complaint; or a record outside the contract's vocabulary major version is offered for editing.
Builds on: Pronto spec 023 V2-01 to V2-04 and change 056 in Pronto, which added the operations path to the authoring interface and moved the contract to 1.1.0.
Extends: `contract/lock.json`, `contract/pronto-viewer-contract-1.1.0.tar.gz`, `src/prontoview/contract.py`.

## Oracle
`tests/test_contract.py`: the pinned archive matches its lock and manifest; an appended byte is refused by digest; a repacked `operations.json` with a matching lock is refused by the manifest; a record written against the next vocabulary major version, or naming none, is shown read-only.

## Specify
Added `specs/002-first-release/spec.md` C-01 to C-03.

## Ship
Pronto has published no release yet, so the archive was written from Pronto main at 3bc252c with `pronto viewer-contract --out`; the lock says so. The daily job that proposes a new pin from Pronto's releases follows in change 004.
Verdict: settled. Next: the server and its index.
