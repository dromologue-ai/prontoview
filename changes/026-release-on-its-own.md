# 026 Release on its own

No version change. 12 December 2026.

## Scope

Asked for by the owner on 12 December 2026: everything must work without his computer awake. A release used to need
someone to run the release workflow by hand or push a tag. Now, when `ci` passes on a push to `main` and the package's
version has no release yet, the release workflow releases that commit on its own: the whole suite and the kit, the
wheel, the web build, their digests, and the message to Pronto, as before. It does nothing when the version is already
released or a newer commit is on `main`. Running it by hand and pushing a tag still work. So a release is now made by
raising the version in `src/prontoview/__init__.py` and pushing.

## Evidence

`tests/test_release_workflow.py` reads the workflow and refuses five planted faults: a trigger on another workflow, a
release after failed checks, a version released twice, a tag on another commit than the one checked, and a skipped run
that still publishes. Against the workflow as it was, all six tests fail. The push of this change is itself a run where
0.11.0 is already released, so the workflow must skip.
