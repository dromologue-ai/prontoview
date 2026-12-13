# 032 Pull requests and a hardened release

Tier: medium. 13 December 2026. No version change. Spec 012-releases-and-ci (R-01 amended; R-10 and R-11 added); constitution 2.0.0 (principle X redefined). Owner's rulings of 13 December 2026: "outside contributors should submit PR's and i will approve them and merge the branches", and, on the hardening plan, that his own pushes are exempt from the rule on `main`.

## Scope

Makes true: the path from a commit to a release no longer rests on one credential. Every workflow starts read-only; every Action is pinned to a commit hash; no checkout leaves a token on disk; no value is written into a shell script; the release is built and tested by a job that cannot write, and published by a job that runs no project code, records a provenance attestation for each file and alone holds the token that tells Pronto. A pull request from a fork runs every test it can and says what it left out, while `main` still fails without Pronto. Every change reaches `main` through a pull request the owner reviews; the working rules say so for agents and people alike, and the repository carries a contributing guide, a security policy, a code of conduct, issue and pull request templates, `CODEOWNERS` and Dependabot. The install lines name the current release, not `main`.

Would be wrong if: any planted fault listed under Evidence passed; or a release, the site check or the contract update stopped working.

Builds on: changes 005, 006 and 026. Extends: `.github/`, the working rules and the constitution's principle X, the contributor documents, the README and the wizard skill's install line. First written as change 030 on a branch while `main` took changes 030 and 031; renumbered when merged.

Applied in the owner's browser on 13 December 2026, since a session cannot change a repository's settings through the API: secret scanning and push protection; Dependabot alerts and security updates; private vulnerability reporting; and the ruleset "Protect main", which blocks force-pushes and deletion and asks for a pull request with an approval and the `test` check, with organisation and repository admins allowed to bypass it. The owner keeps PRONTO_READ_TOKEN and PRONTO_DISPATCH_TOKEN as they are, and gave transform@dromologue.ai as the code of conduct's contact.

Note on the exemption: an agent session that pushes with the owner's own GitHub account is, to GitHub, the owner, so the bypass covers it too. The working rules are what keep agents to pull requests.

## Oracle

`tests/test_workflows.py` reads every workflow and refuses twelve planted faults: an Action pinned by tag, a checkout that keeps its token, a value from Pronto's releases written into a script, a workflow that starts with write access, a build job that can write, a build job that holds Pronto's dispatch token, a publish job that runs project code, a release with no attestation, a `main` that passes without Pronto, a fork's pull request that always fails, Dependabot missing an ecosystem, and `CODEOWNERS` not naming the owner. It also refuses an install line that follows `main` or names another version. `tests/test_release_workflow.py` now also refuses a publish job that runs on a skipped run. Against the workflows as they were, `test_the_workflows_are_hardened` finds 30 faults.

## Ship

The Actions stay on the major versions in use, pinned to their latest patch (checkout 4.4.0, setup-uv 6.8.0, setup-node 4.4.0, upload-artifact 4.6.2, download-artifact 4.3.0), and attest-build-provenance 3.2.0 is new; Dependabot proposes later majors for review. The release notes say how to check an attestation. The `specs` job that change 031 added is held to the same rules. The workflows' own changes are exercised by the first pull request, the first merge to `main` and the first release after it.
