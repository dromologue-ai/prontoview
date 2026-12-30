# 087 Every edit kept

Tier: medium. 28 December 2026. Spec 008-editing (V-55 added). Released with change 088 (0.38.0).

## Scope

**Problem.** Edits made in the browser were lost without a word. On release 0.35.0, an ontology of 1,000 classes (157 KB)
kept six edits and lost the seventh and every later one; one of 3,000 classes kept a single edit; one of 10,000 did not
open, and the page said nothing.

**Root cause.** Each change kept every statement as it was before it, so a draft grew by its own size with every edit, in
a store that holds about 5 MB of text. When the store refused, the error was thrown past the form that had made the
change, to the browser's console, where no visitor looks.

**Hypothesis.** If a draft is kept in the browser's database, a change keeps only what it did, and the page waits to hear
that the browser has kept it, then no edit is lost, and one that cannot be kept is said to be so.

**Would be wrong if**: an edit reported as saved were gone after a reload; undo gave back anything but what was there; a
draft of an earlier release were lost; or an edit in one tab undid one made in another.

**Builds on**: change 016 (drafts in the browser).

## Oracle

`tests/browser/keeping.cjs`, judged by `tests/test_drafts.py`, as the requirement's evidence lists. The faults were first
seen on the live site with ontologies of 1,000, 3,000 and 10,000 classes, which is the red run.

## Specify

V-55, its register row and its evidence; the plan's line on storage.

## Ship

`client/src/keep.ts` holds the database. Every function that changes a draft now answers once the browser has kept it.

Lesson: a store that can refuse must be asked, and its refusal must reach the person whose work it is. The tests before
this edited drafts of a few statements, which no store refuses; a test of keeping needs the size that people bring.

**Verdict.** Read on 30 December 2026; released in 0.38.0 at 12:06 UTC on 28 December. The hypothesis held. The fault
was first seen with ontologies of 1,000, 3,000 and 10,000 classes, and the test that edits drafts of those sizes
passed in the release's run of 545 tests and passes again on the main branch at 0.48.0: every edit is there after a
reload, undo gives back what was there, and an edit that cannot be kept is said to be so. None of the things that
would have shown the change wrong has been seen, and no issue has been reported.
