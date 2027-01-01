# ProntoView specifications

ProntoView is built specification first, in the manner of GitHub's Spec Kit. The rules every change keeps are the
constitution, [.specify/memory/constitution.md](../.specify/memory/constitution.md). The design ProntoView follows is
[001-design](001-design/spec.md). Each feature area has its own folder, holding:

- `spec.md`: what the feature does and why, as user stories with acceptance scenarios, numbered requirements, and an
  Acceptance table that names the tests showing each requirement holds;
- `plan.md`: how it is built, with the constitution checked principle by principle;
- `tasks.md`: the work, tests first, each task naming the change record that did it, and what is still open.

Each change to ProntoView has its record in [changes/](../changes/README.md). A new folder starts from
[.specify/templates/](../.specify/templates/). `python3 tools/spec_trace.py --matrix` prints every requirement with its
folder and its tests.

## Feature areas

| Folder | What it covers |
|---|---|
| [003-contract-and-conformance](003-contract-and-conformance/spec.md) | The viewer contract ProntoView owns, built and checked, the vocabulary declarations it defines, and its conformance kit |
| [004-server-and-index](004-server-and-index/spec.md) | Sources, the on-disk index, search, tree, focus and detail, the loopback server's security, the budgets |
| [005-views-and-layout](005-views-and-layout/spec.md) | The page: picture, text twin, table, map, radial layout, dragging, the look in light and dark and its contrast, addresses, grouping by class, pictures and documents, a person's own marks |
| [006-layers-and-mapping](006-layers-and-mapping/spec.md) | Ontology and data layers; mapping data onto an ontology; comparing two data sources, with their notes |
| [007-shacl-rules-and-conformance](007-shacl-rules-and-conformance/spec.md) | SHACL rules shown in words, defined by form, and data checked against them |
| [008-editing](008-editing/spec.md) | An implementer's records through its authoring service, one's own files, drafts in the browser, items of data through their owner |
| [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) | The builder kit and its home, Skill-O through its validator, archetypes, review, `validate`, the wizard, the shipped skills |
| [010-mcp-server](010-mcp-server/spec.md) | The MCP server for a model harness |
| [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) | The read-only web build for hosts, the daily site check, `prontoview publish`, ProntoView's own masthead |
| [012-releases-and-ci](012-releases-and-ci/spec.md) | CI, releases, building the contract, and the specification checks |
| [013-questions-and-facets](013-questions-and-facets/spec.md) | Questions a source declares, their answers drawn as a table, heat map or diagram, facets and start points |
| [014-github-proposals](014-github-proposals/spec.md) | Signing in with GitHub, editing an ontology kept in a repository, and proposing the change to its owner |
| [015-data-reading](015-data-reading/spec.md) | A source opened as data, for a person not looking at its ontology: its facets first, tables with columns, a page for each item |
| [016-saving](016-saving/spec.md) | Signing in to a service a host names, saving drafts there, and opening them on another computer |
| [017-graph-files](017-graph-files/spec.md) | Files of data as graphs: things, properties and relationships drawn, followed, changed and saved in five open formats, and checked against the ontology they name; new graphs; parts of a larger graph, their changes handed over as a list; a graph kept in a database |
| [018-implementer-operations](018-implementer-operations/spec.md) | An implementer's operations with no record chosen: adding a record, changing the source as a whole, and editing its vocabulary and taxonomy |

## Register

Every requirement ID ever used, and the folder that defines it. An ID is never renumbered or reused; one that stops
applying stays here, marked withdrawn with the change that withdrew it. `tools/spec_trace.py` fails the build when this
table and the specifications disagree. I-01 to I-09 were first written in `specs/002-first-release` by change 030 and
moved by change 031. MCP-01 to MCP-05 were named M-01 to M-05 in change 009, which clashed with the map's IDs, and were
first written down by change 031. `SC-NN` numbers a success criterion inside one spec and is never a requirement ID.

| ID | Defined in |
|---|---|
| A-01 | [016-saving](016-saving/spec.md) |
| A-02 | [016-saving](016-saving/spec.md) |
| A-03 | [016-saving](016-saving/spec.md) |
| A-04 | [016-saving](016-saving/spec.md) |
| A-05 | [016-saving](016-saving/spec.md) |
| A-06 | [016-saving](016-saving/spec.md) |
| A-07 | [016-saving](016-saving/spec.md) |
| C-01 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-02 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-03 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-04 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-05 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-06 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-07 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-08 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| C-09 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| K-01 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| K-02 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| K-03 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| K-04 | withdrawn by change 036 |
| K-05 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| K-06 | [003-contract-and-conformance](003-contract-and-conformance/spec.md) |
| S-01 | [004-server-and-index](004-server-and-index/spec.md) |
| S-02 | [004-server-and-index](004-server-and-index/spec.md) |
| S-03 | [004-server-and-index](004-server-and-index/spec.md) |
| S-04 | [004-server-and-index](004-server-and-index/spec.md) |
| S-05 | [004-server-and-index](004-server-and-index/spec.md) |
| S-06 | [004-server-and-index](004-server-and-index/spec.md) |
| S-07 | [004-server-and-index](004-server-and-index/spec.md) |
| S-08 | [004-server-and-index](004-server-and-index/spec.md) |
| S-09 | [008-editing](008-editing/spec.md) |
| S-10 | [004-server-and-index](004-server-and-index/spec.md) |
| S-11 | [004-server-and-index](004-server-and-index/spec.md) |
| V-01 | [004-server-and-index](004-server-and-index/spec.md) |
| V-02 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-03 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-04 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-05 | [008-editing](008-editing/spec.md) |
| V-06 | [008-editing](008-editing/spec.md) |
| V-07 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-08 | [004-server-and-index](004-server-and-index/spec.md) |
| V-09 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-10 | [007-shacl-rules-and-conformance](007-shacl-rules-and-conformance/spec.md) |
| V-11 | [007-shacl-rules-and-conformance](007-shacl-rules-and-conformance/spec.md) |
| V-12 | [008-editing](008-editing/spec.md) |
| V-13 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-14 | [006-layers-and-mapping](006-layers-and-mapping/spec.md) |
| V-15 | [006-layers-and-mapping](006-layers-and-mapping/spec.md) |
| V-16 | [007-shacl-rules-and-conformance](007-shacl-rules-and-conformance/spec.md) |
| V-17 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-18 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-19 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-20 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-21 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-22 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-23 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-24 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-25 | [006-layers-and-mapping](006-layers-and-mapping/spec.md) |
| V-26 | [006-layers-and-mapping](006-layers-and-mapping/spec.md) |
| V-27 | [006-layers-and-mapping](006-layers-and-mapping/spec.md) |
| V-28 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-29 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-30 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-31 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-32 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-33 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-34 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-35 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-36 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-37 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-38 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-39 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-40 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-41 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-42 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-43 | [008-editing](008-editing/spec.md) |
| V-44 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-45 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-46 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-47 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-48 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-49 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-50 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-51 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-52 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-53 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-54 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-55 | [008-editing](008-editing/spec.md) |
| V-56 | [008-editing](008-editing/spec.md) |
| V-57 | [008-editing](008-editing/spec.md) |
| V-58 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-59 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-60 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-61 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-62 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-63 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-64 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-65 | [005-views-and-layout](005-views-and-layout/spec.md) |
| V-66 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-67 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-68 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-69 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-70 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| V-71 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| P-01 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-02 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-03 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-04 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-05 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-06 | [008-editing](008-editing/spec.md) |
| P-07 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-08 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-09 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-10 | [005-views-and-layout](005-views-and-layout/spec.md) |
| P-11 | [005-views-and-layout](005-views-and-layout/spec.md) |
| M-01 | [005-views-and-layout](005-views-and-layout/spec.md) |
| M-02 | [005-views-and-layout](005-views-and-layout/spec.md) |
| M-03 | [005-views-and-layout](005-views-and-layout/spec.md) |
| M-04 | [005-views-and-layout](005-views-and-layout/spec.md) |
| B-01 | [004-server-and-index](004-server-and-index/spec.md) |
| B-02 | [004-server-and-index](004-server-and-index/spec.md) |
| B-03 | [005-views-and-layout](005-views-and-layout/spec.md) |
| E-01 | [008-editing](008-editing/spec.md) |
| E-02 | [008-editing](008-editing/spec.md) |
| E-03 | [008-editing](008-editing/spec.md) |
| E-04 | [008-editing](008-editing/spec.md) |
| E-05 | [008-editing](008-editing/spec.md) |
| I-01 | [008-editing](008-editing/spec.md) |
| I-02 | [008-editing](008-editing/spec.md) |
| I-03 | [008-editing](008-editing/spec.md) |
| I-04 | [008-editing](008-editing/spec.md) |
| I-05 | [008-editing](008-editing/spec.md) |
| I-06 | [008-editing](008-editing/spec.md) |
| I-07 | [008-editing](008-editing/spec.md) |
| I-08 | [008-editing](008-editing/spec.md) |
| I-09 | [008-editing](008-editing/spec.md) |
| I-10 | [008-editing](008-editing/spec.md) |
| I-11 | [008-editing](008-editing/spec.md) |
| O-01 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-02 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-03 | [007-shacl-rules-and-conformance](007-shacl-rules-and-conformance/spec.md) |
| O-04 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-05 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-06 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-07 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-08 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-09 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-10 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-11 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-12 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-13 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-14 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-15 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-16 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-17 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-18 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| O-19 | [009-ontology-builder-and-wizard](009-ontology-builder-and-wizard/spec.md) |
| Q-01 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-02 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-03 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-04 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-05 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-06 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-07 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-08 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| Q-09 | [013-questions-and-facets](013-questions-and-facets/spec.md) |
| G-01 | [014-github-proposals](014-github-proposals/spec.md) |
| G-02 | [014-github-proposals](014-github-proposals/spec.md) |
| G-03 | [014-github-proposals](014-github-proposals/spec.md) |
| G-04 | [014-github-proposals](014-github-proposals/spec.md) |
| G-05 | [014-github-proposals](014-github-proposals/spec.md) |
| G-06 | [014-github-proposals](014-github-proposals/spec.md) |
| G-07 | [014-github-proposals](014-github-proposals/spec.md) |
| G-08 | [014-github-proposals](014-github-proposals/spec.md) |
| G-09 | [014-github-proposals](014-github-proposals/spec.md) |
| G-10 | [014-github-proposals](014-github-proposals/spec.md) |
| MCP-01 | [010-mcp-server](010-mcp-server/spec.md) |
| MCP-02 | [010-mcp-server](010-mcp-server/spec.md) |
| MCP-03 | [010-mcp-server](010-mcp-server/spec.md) |
| MCP-04 | [010-mcp-server](010-mcp-server/spec.md) |
| MCP-05 | [010-mcp-server](010-mcp-server/spec.md) |
| H-01 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| H-02 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| H-03 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| H-04 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| H-05 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| R-01 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-02 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-03 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-04 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| R-05 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-06 | [011-hosted-and-published-views](011-hosted-and-published-views/spec.md) |
| R-07 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-08 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-09 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-10 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-11 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-12 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-13 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-14 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-15 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-16 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-17 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-18 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-19 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-20 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-21 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| R-22 | [012-releases-and-ci](012-releases-and-ci/spec.md) |
| D-01 | [015-data-reading](015-data-reading/spec.md) |
| D-02 | [015-data-reading](015-data-reading/spec.md) |
| D-03 | [015-data-reading](015-data-reading/spec.md) |
| D-04 | [015-data-reading](015-data-reading/spec.md) |
| D-05 | [015-data-reading](015-data-reading/spec.md) |
| D-06 | [015-data-reading](015-data-reading/spec.md) |
| D-07 | [015-data-reading](015-data-reading/spec.md) |
| D-08 | [015-data-reading](015-data-reading/spec.md) |
| D-09 | [015-data-reading](015-data-reading/spec.md) |
| GF-01 | [017-graph-files](017-graph-files/spec.md) |
| GF-02 | [017-graph-files](017-graph-files/spec.md) |
| GF-03 | [017-graph-files](017-graph-files/spec.md) |
| GF-04 | [017-graph-files](017-graph-files/spec.md) |
| GF-05 | [017-graph-files](017-graph-files/spec.md) |
| GF-06 | [017-graph-files](017-graph-files/spec.md) |
| GF-07 | [017-graph-files](017-graph-files/spec.md) |
| GF-08 | [017-graph-files](017-graph-files/spec.md) |
| GF-09 | [017-graph-files](017-graph-files/spec.md) |
| GF-10 | [017-graph-files](017-graph-files/spec.md) |
| GF-11 | [017-graph-files](017-graph-files/spec.md) |
| GF-12 | [017-graph-files](017-graph-files/spec.md) |
| GF-13 | [017-graph-files](017-graph-files/spec.md) |
| GF-14 | [017-graph-files](017-graph-files/spec.md) |
| GF-15 | [017-graph-files](017-graph-files/spec.md) |
| GF-16 | [017-graph-files](017-graph-files/spec.md) |
| GF-17 | [017-graph-files](017-graph-files/spec.md) |
| GF-18 | [017-graph-files](017-graph-files/spec.md) |
| GF-19 | [017-graph-files](017-graph-files/spec.md) |
| OP-01 | [018-implementer-operations](018-implementer-operations/spec.md) |
| OP-02 | [018-implementer-operations](018-implementer-operations/spec.md) |
| OP-03 | [018-implementer-operations](018-implementer-operations/spec.md) |
| OP-04 | [018-implementer-operations](018-implementer-operations/spec.md) |
| OP-05 | [018-implementer-operations](018-implementer-operations/spec.md) |
| OP-06 | [018-implementer-operations](018-implementer-operations/spec.md) |
| OP-07 | [018-implementer-operations](018-implementer-operations/spec.md) |
