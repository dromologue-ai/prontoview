# 031 Spec-driven specifications for the whole of ProntoView

Tier: standard. 13 December 2026. No version change: no code that ships changes. Asked for by the owner on 13 December
2026, 11:39: "make sure all of prontoview has very comprehensive SDD specs, constitution etc."

## Scope

Makes true: ProntoView is specified in the manner of GitHub's Spec Kit. A constitution,
`.specify/memory/constitution.md`, writes down ten principles already in force (specification first; Pronto through its
contract with nothing copied by hand; local first and closed by default, S-01 and S-02; source text is data, S-03;
a text twin at WCAG 2.2 AA; measured budgets; hosted and published views read-only; the three site addresses; Apache 2.0,
the DCO and pinned dependencies; small changes released from `main`). `.specify/templates/` holds the spec, plan and
tasks templates. The one specification of the first release is split into ten feature folders, 003 to 012, each with
`spec.md` (user stories with acceptance scenarios, requirements, key entities, success criteria and an Acceptance table
naming tests), `plan.md` (technical context, a constitution check, structure, design decisions with the simpler way
refused) and `tasks.md` (the work by change, tests first, and what is open). Every requirement keeps its ID and its
words. `specs/README.md` holds a register of every ID and its folder. Change 030's folder,
`specs/edit-items-through-their-owner`, is folded into `specs/008-editing` with I-01 to I-09 and given per-test
evidence. Requirements that existed only as behaviour are written down: MCP-01 to MCP-05 (named M-01 to M-05 in change
009, which clashed with the map's IDs and were never written), H-01 to H-04 for `prontoview publish` (change 027) and
R-07 for releasing on its own (change 026). R-08 and R-09 are new.

Two checks make principle I enforceable, in a new `specs` job in `ci.yml`, which the release waits on:

- `tools/spec_trace.py` (R-08) fails when a feature folder lacks a file, an ID is defined twice or disagrees with the
  register, the register names an ID no spec defines and that is not withdrawn, a requirement has no evidence, or
  evidence cites a file or test that does not exist.
- `tools/spec_gate.py` (R-09) fails any commit in a push or pull request that changes code, the client, the kit, the
  skills, the contract, the tools, the workflows or the dependency files without a change record or specification in
  the same commit, unless it carries a `Spec-exempt: <reason>` trailer. The daily contract job's commits carry one.

Would be wrong if: any ID of the first release were dropped, renumbered or reworded; a cited test did not exist; a
planted fault in either check went uncaught; or the gate failed a commit that carries its record.

Builds on: every earlier change record; the practice in `AGENTS.md` and `changes/README.md`. Extends: `specs/`,
`.specify/`, `tools/`, `.github/workflows/ci.yml` and `contract-update.yml`, `AGENTS.md`, `README.md`,
`changes/README.md`, `tasks/todo.md`, `docs/data-authoring.md` (its link to I-01 to I-09).

## Oracle

- `tests/test_spec_tools.py::test_the_specifications_trace_every_requirement_to_tests_that_exist`: the trace is clean
  on the repository, with at least 90 IDs and every first-release ID still defined.
- `::test_the_trace_catches_each_planted_fault`: ten planted faults, each caught (a missing row, a missing test, a
  missing file, a row with no citation, a row naming an undefined ID, an unregistered ID, a registered ID no spec
  defines, an ID registered in another folder, an ID defined twice, a missing plan); `::test_a_manual_row_is_allowed_when_it_says_so`.
- `::test_the_gate_passes_a_change_with_its_record_and_fails_one_without` (five passing and three failing commits in a
  planted repository, including an empty trailer and a note that is not a record), `::test_the_gate_judges_a_new_branch_by_its_head`
  and `::test_the_gate_skips_merge_commits_and_judges_what_they_bring`.
- `tests/test_mcp.py::test_the_tools_are_exactly_those_the_spec_names_with_honest_hints`: the server's tools equal those
  MCP-02 and MCP-04 name, with read-only and destructive hints to match; a planted extra tool and a change tool marked
  as reading are caught.
- `tests/test_publish.py::test_publish_refuses_more_statements_than_a_page_can_hold`: H-04's limit, with a planted
  limit below the example's size.

Run against the whole history: the gate passes every earlier commit except three (`59f56ac`, `6be09a9`,
`a1b0fe7`), which changed the workflows or code with the record in a neighbouring commit. They are left as they are;
the gate judges only new pushes.

## Ship

Full suite: 159 passed, 5 skipped (the skips need the skill repository beside ProntoView, the large fixture or Pronto's
checkout, all given in CI). `tools/spec_trace.py`: 90 requirements, clean. `tools/spec_gate.py` on this commit: passes.
One run before that saw `tests/test_items.py::test_the_page_edits_an_item_through_its_owner` time out under the full
suite's load; it passed alone twice and in the next full run, and this change touches nothing it runs.

Verdict: every requirement now sits in one feature folder with its stories, plan, tasks and tests, and CI holds the
specifications and the code in step from here on. Next: a feature folder for the design's stages still open (remote
sources, the mappings view, compare), written before any of them is built.
