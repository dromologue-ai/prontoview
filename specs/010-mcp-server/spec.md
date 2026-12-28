# Feature specification: the MCP server for a model harness

**Folder**: `specs/010-mcp-server/` | **Status**: Active | **Changes**: 009, 012, 015, 018, 020, 022, 097

The **Model Context Protocol** (MCP) lets a model harness, such as Claude Code or Claude Desktop, call tools on the
person's machine. `prontoview mcp` is a dependency-free MCP server over standard input and output that gives a harness
every reading and every edit the page offers, through the same session and the same refusals. The owner asked on 6
December 2026 that every change to an ontology in ProntoView also be possible from a harness.

Change 009 recorded its requirements as M-01 to M-05, which clashed with the map's M-01 to M-04 and were never written
into the specification. They are written here for the first time, under the prefix MCP.

## User scenarios and testing

### User story 1: read an ontology from my harness (priority P1)

**Acceptance scenarios**:

1. **Given** `prontoview mcp FILE`, **when** the harness lists tools and calls `search`, `describe_term` and
   `neighbours`, **then** it gets the same answers the page gets.

### User story 2: change my file from my harness, and only when I said so (priority P1)

**Acceptance scenarios**:

1. **Given** `--edit`, **when** the harness changes a file, is refused on a stale revision and undoes, **then** the file
   is as the page would leave it.
2. **Given** no `--edit`, **when** the harness tries a change, **then** it is refused and nothing changes.

### User story 3: change an implementer's record from my harness (priority P2)

**Acceptance scenarios**:

1. **Given** `--records F --authoring URL`, **when** the harness applies an operation, **then** it goes through the
   implementer's authoring service, and a refusal comes back in the implementer's words.

### Edge cases

- An unknown method gives JSON-RPC error -32601; an unknown tool -32602; a notification gets no reply.
- An unsupported protocol version is answered with the newest the server speaks.

## Requirements

- MCP-01 (written by change 031, from change 009): `prontoview mcp SOURCES [--edit] [--workspace DIR] [--records F
  --authoring URL] [--vocabulary FILE]` serves MCP over standard input and output and opens no network port. It negotiates the protocol
  version, answering with the client's version when it is one of `2025-11-25`, `2025-06-18` and `2025-03-26`, and with
  the newest otherwise, and answers JSON-RPC errors with their standard codes.
- MCP-02 (written by change 031): The server offers exactly these reading tools, each marked read-only and not
  destructive: `list_sources`, `search`, `describe_term`, `data_on_ontology`, `check_data`, `neighbours`, `children`,
  `vocabulary_table`, `list_rules`, `rules`, `file_history`, `list_operations`, `record_inputs`, `operation_inputs`, `archetypes`,
  `review_list`, `validate`, `wizard_status`, `view_in_browser`, `item_form` (added by change 030, I-07) and `graph_changes` (added by change 098); `operation_inputs` was added by change 097. Each gives the answer the page's matching view gives.
- MCP-03 (written by change 031, from change 009): Without `--edit` (or `--workspace` for a new file) no tool changes a
  file, and a change tool says why.
- MCP-04 (written by change 031): The server offers exactly these change tools, each marked destructive: `map_data`,
  `add_rule`, `create_file`, `change_file`, `undo_file_change`, `apply_operation`, `add_thing`, `review_decide`,
  `wizard_start`, `wizard_answer`, `edit_item`, `add_item` and `forget_pending` (added by change 030, I-07), and
  `classify_hierarchy` (added by change 049, O-13), and `mark_part`, `save_to_database` and `read_database` (added by change 098). Each makes the same statements, and meets the same refusals, as the page's matching
  form (specs 006 to 009 and 017); a refused change alters nothing.
- MCP-05 (written by change 031, from change 009; changed by change 036): An implementer's record is changed only by
  `apply_operation`, through its authoring service, with an operation its vocabulary declaration lists, and its refusal
  is returned in its own words.

### Key entities

- **Tool**: a name, a description, an input schema and hints (`readOnlyHint`, `destructiveHint`, `openWorldHint` false).

## Success criteria

- SC-01: the official MCP client (Python SDK 2.3.0) drives every story as a subprocess.
- SC-02: a tool added to or removed from the server without this spec changing fails the build.

## Acceptance

| Requirement | Evidence |
|---|---|
| MCP-01 | `tests/test_mcp.py::test_protocol_errors_and_version_negotiation` (a planted unknown version, method and tool) |
| MCP-02, MCP-04 | `tests/test_mcp.py::test_the_tools_are_exactly_those_the_spec_names_with_honest_hints` (a planted extra tool is caught), `::test_a_harness_reads_and_edits_a_file_and_undoes_it` and `::test_a_harness_makes_a_vocabulary_adds_a_term_and_reads_it_as_a_table`; `tests/test_rules.py::test_a_rule_is_defined_on_a_class_in_the_page_shown_in_words_and_removed` for `add_rule`; `tests/test_wizard.py::test_a_harness_builds_an_ontology_step_by_step_and_it_passes_every_check` for the wizard tools |
| MCP-03 | `tests/test_mcp.py::test_without_edit_a_harness_can_read_but_not_change_a_file` |
| MCP-05 | `tests/test_mcp.py::test_a_harness_edits_an_implementers_record_through_its_authoring_service` (the reference implementer in `tests/reference_service.py`) |
