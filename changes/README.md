# Change records

Every change to ProntoView runs through four steps, and its record here says what each step did and what showed it: what the change builds on and extends, what it tests, and what it pushed. A change is one hypothesis, and it starts in the specification.

1. **Scope.** What the change should make true, how we would know it did not, what it builds on and what it extends.
2. **Oracle.** The tests that decide it, written before the behaviour, including a refusal or planted defect each check is shown to catch.
3. **Specify.** The delta to the living specification in `specs/`.
4. **Ship.** The least code that turns the oracle green; the tests the change can affect, run before pushing; the commit; the verdict and the next change.

Name each record `NNN-short-name.md`, numbered in order and never renumbered.
