# 083 Propose a change through GitHub

Tier: large. 27 December 2026. Spec 014-github-proposals (new, G-01 to G-09). Constitution 2.3.0. Released as 0.34.0.

## Scope

**Problem.** An ontology on GitHub usually belongs to somebody else. To suggest a change, a person had to copy the file,
edit it, and know enough of Git to send it back; and ProntoView's own editor writes a file in a normal form, so the owner
would have seen every line as changed.

**Hypothesis.** If a person can sign in with GitHub, open an ontology from its repository, edit it with the forms they
already know and press Submit, then the owner receives a pull request that shows only what the person changed, whether or
not the person may write to the repository.

**In.** Signing in on the person's own computer; choosing a repository and a file; a working copy that outlives a
restart; the change written into the owner's text; a preview; the pull request, from a fork where one is needed; further
commits while it is open. **Out.** Hosted and published views, which stay read-only; several files in one pull request;
submitting over MCP; merging anything.

**Would be wrong if**: a pull request differed from the owner's file where the person changed nothing; the token reached
the page, a file or another host; anything was sent before Submit; or a branch the owner already had was written to.

**Builds on**: the editor and its history (change 003), the session token and origin checks (S-01, S-02). **Extends**:
the server, the command line, the page's menu, and the constitution.

**The constitution.** Principle III said that credentials for remote sources are read from the environment or a secret
store. On the owner's request of 27 December 2026 for signing in with GitHub, it now also allows a person to sign in from
the page, with the token held in the local server's memory alone. A minor change: 2.3.0.

## Oracle

`tests/github_stand_in.py` answers as GitHub does, holds a caller to their rights and logs what it is sent, so no test
reaches GitHub. Planted defects and refusals:

- `tests/test_patch.py`: a patch that loses a statement is found by reading it back and is not used; every editable
  Turtle file here is changed at random and followed; the working copy names a local folder and what is sent does not.
- `tests/test_github.py`: a sign-in page that is not GitHub's, a redirect to another host, a stale token, a false
  repository name, a path out of the repository, a refusal at each step of submitting, a request from another origin.
- `tests/browser/github.cjs`: the whole journey in a real browser, at a desktop's width and a phone's.

## Specify

New spec 014, G-01 to G-09, in the register. Constitution, principle III.

## Ship

`patch.py`, `github.py`, the paths under `/api/github/`, `--github-client`, `client/src/github.ts`, and a section of the
guide to using ProntoView. ProntoView is registered with GitHub as an OAuth app, and its public client ID
is in `github.py`; it is no secret. Released as 0.34.0: the package version, the skills pack, `RELEASE` in
`client/src/guide.ts` and the install lines move to it.

**Tried with GitHub itself** on 27 December 2026, before the release: a person signed in, added a class to an ontology in
a repository they may write to, and submitted it. The pull request held five added statements, in six added lines, and
changed no other line. The route through a fork has been tried only against the stand-in.

**Verdict.** Read on 29 December 2026; released as 0.34.0 at 20:07 UTC on 27 December. The hypothesis held for a person who
may write to the repository, and is not yet settled for one who may not. The first was tried with GitHub itself, and the
pull request showed only what the person had changed. The second, through a fork, has passed only against the stand-in.
None of the four things that would have shown the change wrong has been seen: the release's 526 tests passed, and the 73
tests of `tests/test_github.py` and `tests/test_patch.py` pass again on the main branch at 0.45.0. No issue has been
reported against the release. The next Scope is task T009 of spec 014: one pull request with GitHub itself, from a fork,
by a person who may not write to the repository.
