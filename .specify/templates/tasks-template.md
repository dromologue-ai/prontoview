# Tasks: [FEATURE NAME]

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Format: `- [x] T001 [P] [US1] What, in which file (change NNN)`. `[P]` marks a task that can run beside others; `[USn]`
names the user story. Tests come before the behaviour they decide. A task is ticked only when its change is pushed.

## Phase 1: tests first

- [ ] T001 [US1] Write `tests/test_x.py::test_name` with its planted defect (change NNN)

## Phase 2: behaviour

- [ ] T002 [US1] [The least code to pass T001] in `src/prontoview/x.py` (change NNN)

## Phase 3: specification and release

- [ ] T003 Record the change in `changes/NNN-name.md`, update `spec.md` and the register (change NNN)

## Open

- [ ] [Work not yet started, with why it waits]
