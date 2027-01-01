# 097 An implementer's records, whole: add one, change the source, edit the vocabulary

Tier: large. 28 December 2026. Specs 018-implementer-operations (new, OP-01 to OP-07), 003-contract-and-conformance (C-09
added), 010-mcp-server (MCP-02 modified). Contract 2.1.0. Released as 0.44.0.

## Scope

**Problem.** The page offered an implementer's operation only on a record that was there. Nobody could add a first one; an
operation that named no class, such as one that changes the name and version, was never shown; and there was no way to
declare an operation on the vocabulary or the taxonomy that said what it was.

**Hypothesis.** If an operation can say whether it adds, which part it changes and what it starts from, then one form serves
a new record, the source as a whole and the vocabulary, and the page still holds none of the implementer's rules.

**Would be wrong if**: a refusal changed something or lost what was typed; the page needed a rule or a term of an
implementer's; or an implementer of contract 2.0 had to change before its records could be added to.

**Builds on**: changes 007 and 036 (operations and declarations). It closes the open task to create records from the page.

## Oracle

A real browser, by keyboard, works the reference implementer from the page alone, and the implementer is then asked what it
holds (`tests/test_operations.py`, `tests/browser/operations.cjs`). It runs twice, as contract 2.1 and as 2.0. Planted: a
refusal of each kind, a stale revision, eight unreadable starts and two bad declarations. The implementer's edit cases
cover the new operations.

## Specify

Specification 018 with its plan and tasks, C-09, and the register rows.

## Ship

`client/src/operations.ts` holds every form of an implementer's, taken out of `main.ts`; `Session.begin` asks what an
operation starts from; `Session.operate` names the record that was made. MCP gains `operation_inputs`. The contract's
additions are all optional.

Lessons, each now held by a test:

- **A form that is asked for late can land on the wrong term.** A record's forms were added to whatever the details showed
  when the answer came. They now have a place of their own, made with the term they belong to.
- **An old notice looks like a new one.** The browser test first waited for any "Accepted", which the last edit had left
  behind. It now waits for a notice that names another revision.

**Verdict.** Read on 30 December 2026; released as 0.44.0 at 20:05 UTC on 28 December. The hypothesis held against the
reference implementer, which was worked from the page alone by keyboard, as contract 2.1 and as contract 2.0. The
release's 687 tests passed, and the 16 tests of `tests/test_operations.py` pass again on the main branch at 0.48.0.
None of the things that would have shown the change wrong has been seen, and an implementer of contract 2.0 has had
nothing to change. No other implementer has yet been seen to declare an operation that adds a record; the first to do
so is the next evidence.
