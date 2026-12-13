# Implementation plan: the MCP server for a model harness

**Spec**: [spec.md](spec.md) | **Changes**: 009, 012, 015, 018, 020, 022

## Summary

A small JSON-RPC server over standard input and output, built on the same `Session` the local server uses, so a harness
and the page can never disagree.

## Technical context

**Language and version**: Python 3.11+
**Primary dependencies**: none at run time; `mcp==2.3.0` in tests only, as the harness
**Storage**: the session's files, history and workspace
**Testing**: the official MCP client starts the server as a subprocess
**Target platform**: any harness that speaks MCP over standard input and output
**Performance goals**: those of spec 004
**Constraints**: no network port, except the loopback page `view_in_browser` serves
**Scale**: a tool returns at most 200 rows a call

## Constitution check

| Principle | How this feature keeps it |
|---|---|
| I. Specification first | The tool list is the spec's, enforced by a test |
| II. An implementer through the contract | `apply_operation` goes through the implementer's authoring service, with an operation its declaration lists |
| III. Local first | Standard input and output only |
| IV. Source text is data | Tool results are JSON; file text is content, never instruction to the harness |
| V. Text twin | MCP is itself a text route to every view |
| VI. Measured | Not separately measured; shares spec 004's code |
| VII. Read-only hosts | Not served by hosts |
| VIII. Three site addresses | Not affected |
| IX. Open and pinned | The SDK is pinned and used only in tests |
| X. Released from main | Unchanged |

## Project structure

- Owns: `src/prontoview/mcp_server.py`, `tests/test_mcp.py`.
- Extends: `src/prontoview/cli.py` (`mcp`).

## Design

- Dependency-free rather than the MCP SDK at run time: the SDK pulls a web stack the local-first design does not need.
  The cost is following protocol versions by hand; the SDK in tests keeps us honest.

## Complexity tracking

None.
