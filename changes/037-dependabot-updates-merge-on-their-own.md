# 037 Dependabot's updates merge on their own

Tier: small. 14 December 2026. Version 0.17.0. Requirements R-11 changed and R-12 added (spec 012); constitution 2.1.0.

## Scope

Makes true: on the owner's ruling of 14 December 2026, dependencies are always moved to the latest versions Dependabot proposes, without waiting for a review. A new workflow, `dependabot-merge`, approves each pull request that Dependabot opens and sets it to merge once the required `test` check passes. An update that fails the tests, or that changes the committed client build, never merges and waits for the owner. The workflow runs only for Dependabot's own pull requests, on the `pull_request` event (never `pull_request_target`), checks out nothing and runs no project code; its token can approve and merge and nothing else. `tools/spec_gate.py` passes a Dependabot commit that touches only the pin files, so these merges need no change record.

This release also adopts the updates that were waiting: pyoxigraph 0.5.14, rdflib 7.6.0 with pySHACL 0.40.2 and owlrl 7.6.2, PyYAML 6.0.4, pytest 9.2.0, hatchling 1.33.0, esbuild 0.28.2 and TypeScript 7.0.2 in the client (whose committed build is rebuilt), and the six pinned Actions (checkout 7.0.1, setup-uv 10.4.2, setup-node 7.2.0, upload-artifact 7.0.2, download-artifact 8.0.2, attest-build-provenance 4.2.2). The workflow test now finds the pinned lines it plants faults in by pattern, so a moved pin no longer breaks it.

Would be wrong if: a pull request opened by anyone but Dependabot were approved; the merge did not wait for ci; the merge workflow ran code; a Dependabot commit that reached past the pin files, or a person's pin move without a record, passed the gate; or any test failed on the new versions.

Needs the owner, once, in the repository's settings: "Allow auto-merge" (General), and "Allow GitHub Actions to create and approve pull requests" (Actions, General). Without them the workflow fails and the update waits for review, as before.

Builds on: changes 031 (the gate) and 032 (Dependabot, the ruleset on `main`). Extends: `.github/workflows/`, `.github/dependabot.yml`, `tools/spec_gate.py`, `pyproject.toml`, `uv.lock`, `client/package.json`, `client/package-lock.json`, `src/prontoview/static/`.

## Oracle

`tests/test_workflows.py`: the hardened workflows include the merge; planted faults are each found (a guard that lets others' pull requests in, `pull_request_target`, a merge that does not wait for ci, a step that runs code, the workflow missing). `tests/test_spec_tools.py::test_the_gate_passes_dependabot_moving_pins_and_nothing_else`: three Dependabot pin moves pass; a bot commit that also changes code, a person's pin move and a look-alike author each fail. The whole suite, the conformance kit and the budgets run on the new versions in ci.

## Specify

Spec 012 R-11 and R-12, its Acceptance rows and tasks, the register, the constitution's principle X (2.1.0), `AGENTS.md`, and the version notes in the plans of specs 003, 004, 006, 007, 008 and 009.

## Ship

Version 0.17.0; the install lines in the README and the wizard skill name v0.17.0, and the skill pack moves with it. Later Dependabot merges do not raise the version: they reach dependents with the next release.
