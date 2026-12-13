## What this changes and why

<!-- One or two sentences. Link the issue, if there is one. -->

## Change record

<!-- The record in changes/, such as changes/040-short-name.md, and the requirement it adds or changes in its folder under specs/. -->

## Evidence

<!-- The tests that decide it, and the planted defect each is shown to catch. -->

## Checks

- [ ] `uv run --frozen pytest -q` and `python3 tools/spec_trace.py` pass locally.
- [ ] Every commit is signed off (`git commit -s`).
- [ ] If `client/src` changed, the rebuilt `src/prontoview/static` is committed.
- [ ] Every new dependency is pinned to an exact version, and the reason is given above.
- [ ] No secrets, credentials, personal data or client data are included.
- [ ] Every new picture has a text equivalent usable by keyboard and screen reader.
