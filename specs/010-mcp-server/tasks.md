# Tasks: the MCP server for a model harness

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## Phase 1: tests first

- [x] T001 [US1] [US2] [US3] `tests/test_mcp.py` with the official client (change 009)
- [x] T002 The tool list held to this spec, with a planted extra tool (change 031)

## Phase 2: behaviour

- [x] T003 [US1] [US2] [US3] `src/prontoview/mcp_server.py` and `prontoview mcp` (change 009)
- [x] T004 `create_file`, `vocabulary_table` (change 012); `list_rules`, `rules`, `add_rule` (change 015)
- [x] T005 `map_data`, `data_on_ontology`, `check_data` (change 018)
- [x] T006 `archetypes`, `add_thing`, `review_list`, `review_decide`, `validate` (change 020)
- [x] T007 `wizard_start`, `wizard_answer`, `wizard_status`, `view_in_browser` (change 022)

## Phase 3: specification and release

- [x] T008 MCP-01 to MCP-05 written for the first time (change 031)

## Open

- [ ] The discovery-based protocol version (2026-07-28) once harnesses use it.
