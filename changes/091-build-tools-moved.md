# 091 Build tools moved to their latest releases

Tier: small. 28 December 2026. Spec 012-releases-and-ci (R-20 added). No release of its own: it changes no package code.

## Scope

**Problem.** Dependabot moves the Actions, the Python packages and the npm packages, but not the versions of uv and
Node that the workflows name, so uv stood at 0.11.32 and Node at 22. The packages that the locked ones bring in had
fallen behind too.

**Hypothesis.** If the workflows name one version of each, a move is one change made everywhere, and a workflow left
behind is found by a test.

**Would be wrong if**: the committed client build differed under the new Node, or a test failed on the new packages.

**Builds on**: changes 032 and 071.

## Oracle

`tests/test_workflows.py::test_the_workflows_name_one_version_of_uv_and_of_node`, which is shown a workflow left at an
older version of each and names both.

## Specify

Spec 012: R-20 added, with its acceptance row and its line in the register; the plan names the versions in use.

## Ship

uv 0.14.0 and Node 26 (long-term support) in every workflow. The lock file takes the latest of every package the pinned
ones bring in, among them Starlette 1.11.2, sse-starlette 5.0.0 and Uvicorn 0.58.0. The direct pins were already the
latest. The client builds to the same bytes as before.

**Verdict.** Read on 30 December 2026; merged at 13:13 UTC on 28 December, with no release of its own; the first
release built with the new tools was 0.40.0. The hypothesis held. Every release from 0.40.0 to 0.48.0 was built with
uv 0.14.0 and Node 26, `ci` found the committed client build the same each time, and the 41 tests of
`tests/test_workflows.py` pass on the main branch at 0.48.0, the one that names a workflow left behind among them.
Neither thing that would have shown the change wrong arose.
