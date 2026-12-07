# 015 SHACL rules, shown in plain words and defined in the page

Tier: medium. 7 December 2026. Spec 002-first-release (V-10 and V-11 added, R-06 extended). Owner's request of 7 December 2026: "prontoview must show the SHACL rules etc and alloow them to be defined."

## Scope
Makes true: a fifth view, Rules, lists the SHACL node shapes a source declares with the classes each targets, and opens each to say its rules in plain words. A term's detail panel shows the rules of every shape that bears on it (the term itself, or shapes targeting it or its types, with the contract's own shapes for a Pronto record), replacing the bare list of shape names. The server gives the statements a shape is made of (`views.rule_statements`, following blank nodes, lists and named property shapes); the page reads them (`client/src/rules.ts`) into phrases, so the same reader serves the server's sources and, from the next change, drafts kept in the browser. In an editable file, a class or a shape offers Add a rule; each rule is a named property shape with named list cells, so it can be removed and undone. The MCP server gains `list_rules`, `rules` and `add_rule`; `add_rule` (`src/prontoview/rules.py`) makes the same statements as the page's form.
Would be wrong if: a constraint were dropped without a word, a rule were written with a blank node, a read-only source offered a rule form, or the page's form and `add_rule` disagreed.
Builds on: changes 008, 009 and 012. Extends: `views.py` (`rule_statements`, `rules`, `shape_list`; `overview` and `detail`), `server.py` (`Session.rule`, `namespace`, `shape_store`), `rules.py` (new), `mcp_server.py`, `client/src/rules.ts` (new), `client/src/main.ts`, `client/src/api.ts`, `static/app.css`.

## Oracle
`tests/test_rules.py`: the overview lists the fixture's shape with its target; a class and its shape carry the same rules; every constraint of the fixture is said in the expected words, in a fixed order; an unknown constraint is still shown by name; in a real browser a rule is added to a class with a shape and to one without, removed again, and a read-only source offers no form; `add_rule` over MCP gives the page's statements. `tests/test_page.py`: a practice shows the contract's PracticeShape in words. `tests/test_site.py`: the site check reads the demo's rules, and a demo without shapes fails it. Tried on the Calderbank shapes (643 node shapes, nested sh:or, sh:not, qualified shapes and SPARQL constraints): each reads as nested plain-word lists.

## Ship
Pushed to main; released with the next version.
