# 005 Continuous integration, the contract update job and releases

Tier: standard. 6 December 2026. Specs: 001-design (staying in step), 002-first-release (R-01 to R-05).

## Scope
Makes true: every push runs the tests, the browser tests, the conformance kit and the budgets, and checks that the committed client build is current. A daily job proposes a new contract pin when Pronto releases one. A version tag publishes the wheel, a reproducible read-only web build, the kit's report and their digests, then tells Pronto through a repository dispatch event, so Pronto can take each release automatically, as the owner asked on 6 December 2026. A host can answer the web build's API with ProntoView's own read-only code.
Would be wrong if: the web build differs between two builds of one commit, carries a token or an edit path; the update job proposes an older, draft or pre-release contract; a host can reach an edit through the read-only viewer.
Builds on: changes 001 to 004; Pronto spec 023 V2-04 and V2-08.
Extends: `.github/workflows/ci.yml`, `contract-update.yml`, `release.yml`; `tools/web_build.py`, `tools/contract_update.py`; `src/prontoview/hosted.py`; `Session.answer`, now shared by the local server and hosts; relative paths in the page so it can be served under any address; the README and docs, with the Pronto site's ontology view as the worked example.

## Oracle
`tests/test_tools.py` (reproducible web build, no token, no edit path; the update job picks only a newer published contract), `tests/test_server.py::test_a_host_answers_the_web_build_read_only`.

## Specify
Added R-01 to R-05.

## Ship
The workflows need two repository secrets that only the owner can create: `PRONTO_READ_TOKEN` and `PRONTO_DISPATCH_TOKEN`. Until they exist, continuous integration fails at the conformance step, by design, because a skipped part of the kit is not a pass. The update job finds nothing until Pronto's releases carry the contract archive. Pronto's side, which receives the event, checks the build and deploys it for the hosted view, belongs to Pronto's own stage 8.
Verdict: release machinery in place, unexercised until the secrets exist and the first tag is pushed.
