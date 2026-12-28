# Implementation plan: proposing changes through GitHub

**Spec**: [spec.md](spec.md) | **Changes**: 083, 084

## Summary

A person proposes a change to an ontology whose files belong to somebody else. The local server signs in to GitHub,
fetches the file to a working copy that the existing editor changes, writes the net change into the owner's text, and
opens the pull request.

## Technical context

**Language and version**: Python 3.11+ and TypeScript
**Primary dependencies**: none new; `urllib` for GitHub's REST API, pyoxigraph to read every piece of text
**Storage**: working copies under `github/` in ProntoView's cache, readable by the person only; the token in memory
**Testing**: pytest and Playwright against `tests/github_stand_in.py`; no test reaches GitHub
**Target platform**: the user's machine
**Performance goals**: the budgets do not move; nothing here runs until the person asks
**Constraints**: no secret in the repository or the package; no write to an existing branch
**Scale**: files of up to 20 MB each

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | Each requirement has a planted refusal |
| II. The contract is ours | Unchanged; an implementer's records are not edited this way |
| III. Local first and closed by default | Amended by change 083: a sign-in's token is held in memory. Nothing is sent until Submit |
| IV. Source text is data | The difference is shown as text; GitHub's words are shown as text; only `http(s)` addresses become links |
| V. Text twin, WCAG 2.2 AA | Every step is a form or a button; each new panel takes the focus and its outcome is announced; added and removed lines carry `+` and `-` as well as a colour |
| VI. Measured | Not affected |
| VII. Read-only hosts | None of it exists there |
| VIII. Three site addresses | The masthead is unchanged; GitHub's address comes from GitHub's answer and is checked |
| IX. Open and pinned | No new dependency; the client ID is public by design |
| X. Released from main | Unchanged |

## Project structure

- Owns: `src/prontoview/github.py`, `src/prontoview/patch.py`, `client/src/github.ts`, `tests/test_github.py`,
  `tests/test_patch.py`, `tests/github_stand_in.py`, `tests/browser/github.cjs`.
- Extends: `src/prontoview/server.py` (paths under `/api/github/`), `src/prontoview/cli.py` (`--github-client`),
  `client/src/main.ts` (the menu item and the line above the views).

## Design

- **An OAuth app, by the device flow.** The device flow finishes with a public client ID alone, so nothing secret has to
  ship in an open-source package. A GitHub App would ask for narrower rights, but its sign-in reaches only repositories
  where the app is installed, and the owners of the ontologies people wish to change will mostly not have installed it.
  The price is GitHub's broad `public_repo` permission, which the page states before the person agrees.
- **Not in a hosted page.** GitHub's sign-in cannot be finished by a page alone, so a hosted view would need a service
  that handles people's tokens. Refused for now; the local server needs none.
- **The change is written into the text, not the file rewritten.** The editor's normal form drops comments and moves
  statements, so a one-word change would show the owner a new file. `patch.py` finds where each statement stands with a
  small reader of Turtle's punctuation, leaves all meaning to the parser, and proves the result by reading it back.
- **The branch starts at the commit that was read**, rather than at the newest one, so the difference is exactly the
  person's change and a clash is GitHub's to find. Replaying the change on a newer file could join two edits silently.
- **Several files, one commit.** GitHub's contents call writes one file to a commit, so three files would be three commits
  and a failure between them would leave half a change with the owner. The files are written as one tree and one commit,
  and the branch moves to it at the last step, never by force.
- **Every changed file goes by default.** A forgotten file breaks an ontology whose rules name its terms, so files are
  ticked and the person unticks. A person sees each file's lines before any of it is sent.
- **Not over MCP.** A model harness can already edit files; sending something to another person under the user's name is
  left to the user's own hand.

## Complexity tracking

Principle III gains one sentence, on the token of a sign-in, by the owner's ruling recorded in change 083. The simpler
way, a token pasted from GitHub's settings, was refused as the only way because it asks a person to make and keep a
secret; it remains possible through the environment.
