# 084 Several files in one pull request

Tier: medium. 28 December 2026. Spec 014-github-proposals (G-10 new; G-06 extended). Released as 0.35.0.

## Scope

**Problem.** Change 083 sends one file to a pull request. Many ontologies keep their terms, their rules and their example
records in separate files, so one change to the ontology became several pull requests, each of which may be wrong without
the others.

**Hypothesis.** If Review and submit gathers every changed file of the same branch, then the owner receives one pull
request holding one commit with the whole change, and the person still decides what is in it.

**In.** Every changed copy of one branch of one repository, shown file by file with a box to leave one out; one commit;
later files joining the open pull request, or a new one on request; a button that opens another file of the same
repository. **Out.** Adding, renaming or deleting a file in the repository; one pull request across two repositories or
branches; submitting over MCP.

**Would be wrong if**: the owner ever saw some of the files without the others; a file was sent that the person had not
been shown; or a submission undid a change somebody else had made.

**Builds on**: the working copies and the text patch of change 083.

## Oracle

`tests/github_stand_in.py` now keeps blobs, trees and commits as Git does, and refuses to move a branch that is not
moved forwards. Planted in `tests/test_github.py`:

- a refusal at each of the three steps of making the commit, after which no branch is left;
- changed files that must stay behind: of another repository, of another branch, one already taken, one declined;
- a version of a file other than the one shown, and a file that is not among them;
- files the owner changed between the times the person opened them, with and without a version that fits them all;
- a commit by somebody else on the pull request's branch, on the same file and beside it;
- a file that cannot be written, which must not hold up the others.

The browser test changes two files and submits both together.

## Specify

G-10, user story 4 and its edge cases; G-06 now says that what is sent is what was shown. The plan's "one file to a pull
request" is replaced by its reasons for one commit and for ticking every file by default.

## Ship

`github.py`: `_group` finds the files and the pull request they join, `_start` the commit they start from, and `_commit`
makes one tree and one commit. `client/src/github.ts` shows each file. 0.35.0: the package version, the skills pack,
`RELEASE` in `client/src/guide.ts` and the install lines move to it.

The calls that read files were tried with GitHub itself, and those that write were compared with GitHub's published
description of its API. No pull request of several files has been made with GitHub itself yet (T012).

**Verdict.** Read on 30 December 2026; released as 0.35.0 at 09:45 UTC on 28 December. The hypothesis held against the
stand-in, and is not yet settled with GitHub itself. The release's 532 tests passed before it was published, and the
70 tests of `tests/test_github.py` and `tests/test_patch.py` pass again on the main branch at 0.48.0: the owner is
sent every chosen file in one commit or none, and nothing that the person was not shown. None of the three things that
would have shown the change wrong has been seen, and no issue has been reported. The next Scope is task T012 of spec
014: one pull request of several files with GitHub itself.
