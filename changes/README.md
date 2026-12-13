# Change records

Every change to ProntoView runs through four steps, and its record here says what each step did and what showed it: what the change builds on and extends, what it tests, and what it pushed. A change is one hypothesis, and it starts in the specification.

1. **Scope.** What the change should make true, how we would know it did not, what it builds on and what it extends.
2. **Oracle.** The tests that decide it, written before the behaviour, including a refusal or planted defect each check is shown to catch.
3. **Specify.** The delta to the living specification: the feature folder's `spec.md`, `plan.md` and `tasks.md` under `specs/`, and the register in `specs/README.md` for a new ID.
4. **Ship.** The least code that turns the oracle green; the tests the change can affect, run before pushing; the commit; the verdict and the next change.

Name each record `NNN-short-name.md`, numbered in order and never renumbered.

The record goes in the same commit as the code it describes: `tools/spec_gate.py` fails, in CI, any commit that changes code, the client, the kit, the skills, the contract, the tools or the workflows without a record or specification beside it. A commit that only moves a pin or mends a typo may instead carry a `Spec-exempt: <reason>` trailer. The rules behind this are the constitution, [.specify/memory/constitution.md](../.specify/memory/constitution.md).
