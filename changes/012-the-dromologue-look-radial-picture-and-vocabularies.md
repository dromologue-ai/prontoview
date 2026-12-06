# 012 The dromologue.ai look, a radial picture you can rearrange, and vocabularies as tables

Tier: standard. 6 December 2026. Spec 002-first-release (P-03 changed; P-08, P-09 and V-01 to V-08 added; R-06 strengthened). The owner reviewed the hosted viewer on 6 December 2026 and asked for these, and for all of the viewer's behaviour to stay in ProntoView, with Pronto only a consumer of its releases and the open-source download fully working on its own:

1. the standard dromologue.ai look;
2. a test that the layout never overlaps items (the Calderbank demo's starting Dataset view did), and a radial layout;
3. nodes a person can move, in the manner of a force layout;
4. Calderbank labelled as a fictional example of a working ontology;
5. vocabularies shown differently from ontologies, as a simple table of names, definitions and synonyms;
6. users able to make their own vocabulary and ontology in the tool;
7. a link back to the Pronto site from the hosted view.

## Scope
Makes true: the page wears the site's tokens and type (navy, one bronze action, paper, Newsreader, IBM Plex Sans and Mono) under an ink masthead. The picture is radial: the focus at the centre and every other term evenly round it, each side as near its own direction as it can be, in one ring or two; labels that would touch push each other apart, and where the window is too small a crowded label is cut shorter, never laid over another. Any term can be dragged, or moved with Alt and an arrow key, and the others make room; Reset layout puts them back. Each source says what it is (title, description, ontology or vocabulary), read from its header or given by the host or `--about`; the page shows this above everything and groups the picker by kind. Four views (Picture, Table, Map, Text) are offered for every source; a vocabulary opens as the table. `--workspace` opens a folder of the person's own files and lets the page, the command line (`prontoview new`) and the MCP server (`create_file`) make new, empty ontologies and vocabularies there; the table and an empty source offer a form to add a term with its definition, synonyms and parent. A host gives the page a link home (`ReadOnlyViewer(home=..., home_label=...)`, by default `../`). Search now finds synonyms: the index had put each term's definition in the column meant for its synonyms (index version 4 rebuilds every cache).
Would be wrong if: any two labels overlap on a crowded first view or after a drag; a drag opens the term; a vocabulary opens as a picture; a new file can be written outside the workspace or over another file; the hosted build offers any edit; Pronto needs to hold any viewer rule.
Builds on: changes 003 (the focus view), 008 (editing a file), 009 (MCP), 010 and 011 (the site check).
Extends: `client/src/ring.ts` (rewritten), `client/src/main.ts`, `client/src/api.ts`, `src/prontoview/static/app.css` (rewritten), `views.py` (`about`, `table`), `server.py` (`Session` about, home, workspace, `create`, `POST /api/new`), `editing.py` (`new_file`), `hosted.py`, `cli.py` (`--workspace`, `--about`, `new`), `mcp_server.py` (`vocabulary_table`, `create_file`), `index.py` (the synonym column).

## Oracle
`tests/test_page.py::test_the_starting_view_is_radial_and_terms_can_be_dragged_without_overlap`, at two window sizes, on a first view as crowded as the Calderbank demo's: the build before this change shows three overlaps there; this one none, before or after a drag or a key move. `test_a_vocabulary_is_made_in_the_page_and_filled_from_its_table` makes a vocabulary, adds a term from its table and reads the file back. `tests/test_sources.py` covers kinds, the table, the host's words and link, and refused new files (bad names, kinds, titles and namespaces, existing files, no workspace, read-only) with nothing written; it also shows synonyms are now found. `tests/test_mcp.py` makes a vocabulary and reads its table over MCP. `tests/site/site.cjs` now also fails when the demo is not called fictional, when there is no link home, when labels overlap at the start or after a drag, or when a vocabulary is not a table; `tests/test_site.py` shows it catches a host that neither labels its demo nor links home.

## Ship
Release v0.4.0. Pronto takes it on the release dispatch. Pronto describes its own sources by passing `about` and `home_label` to `ReadOnlyViewer` (asked of the service architecture thread); until that lands and the hub is redeployed, the site check reports the two missing labels. Fonts: the site's faces are used where installed, because the page loads nothing from elsewhere.
