# 009 An MCP server for a model harness

Tier: standard. 6 December 2026. Spec 002-first-release (M-01 to M-05 added). The owner asked on 6 December 2026 that every change to ontologies in ProntoView also be possible over MCP from a model harness.

## Scope
Makes true: `prontoview mcp SOURCES [--edit] [--pronto F --authoring URL]` gives a model harness every reading and every edit the page offers, over standard input and output on the person's own machine, through the same session and the same refusals.
Would be wrong if: a tool can change a file without `--edit`, or a Pronto record other than through Pronto's authoring interface; a refused change alters anything; the server listens on a network port; or an edit the page offers has no tool.
Builds on: change 008 (the session's change, undo and history), change 007 (Pronto's record inputs and operations).
Extends: `src/prontoview/mcp_server.py` (new; a dependency-free JSON-RPC handshake server), `prontoview mcp`; `mcp==2.3.0` as a development dependency only, used by the tests as the harness; docs/using.md and the README.

## Oracle
`tests/test_mcp.py`: the official MCP client starts the server as a subprocess and reads, changes, undoes and is refused, and changes a Pronto record through Pronto's local service. Version negotiation and JSON-RPC errors are checked directly.

## Ship
Whole suite: 51 passed, 2 skipped.
Verdict: a harness can do over MCP all that the page does. Left open: the newer, discovery-based protocol (2026-07-28) once harnesses use it; a remote (HTTP) transport, which the local-first design does not need.
