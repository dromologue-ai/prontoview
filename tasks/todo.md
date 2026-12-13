# ProntoView open work

This file holds open work only. The order follows the design's first release (specs/001-design/spec.md).

- [x] Pin Pronto's viewer contract (change 001; 1.2.1 from Pronto's release viewer-contract-v1.2.1 since change 013; the daily job proposes later releases).
- [x] Add the daily job that proposes an update when Pronto releases a new contract (change 005; it finds nothing until Pronto's releases carry the contract archive).
- [x] Pronto names each operation's classes, gives a record's inputs and checks packs (Pronto changes 063 and 064); the client's mapping and its own field guessing are gone and every kit pack is judged (change 007).
- [x] Stage 1: the server and index over files, search, the tree, the focus view and the detail panel, reading the contract (changes 002 and 003).
- [ ] Stage 2: editing through Pronto's authoring interface and the conformance kit pass (changes 002, 003); the specialised practice, measure, taxonomy, rules and provenance views remain.
- [ ] Stage 3: the map and `prontoview bench` are done and the budgets are met on the 1.2M-statement fixture (change 004); the Gene Ontology and NCBI taxonomy runs in continuous integration remain.
- [x] Owner's secrets PRONTO_READ_TOKEN and PRONTO_DISPATCH_TOKEN in place; v0.1.0 released 6 December 2026.
- [x] Owner, in dromologue-pronto's settings: the repository variable VIEWER_REPOSITORY and the secret VIEWER_READ_TOKEN, so Pronto takes each release (Pronto change 064).
- [ ] Index building peaks near 1 GB in Oxigraph's bulk loader; load in smaller batches for small laptops.
- [ ] Create new records from the page (the forms edit existing ones today).
- [ ] Stage 4: editing general ontologies through validated RDF Patch, with history, undo, compare and changesets.
- [ ] Stage 5: the mappings view, several open sources, and remote sources (SPARQL, TrustGraph, the Pronto hub).
- [ ] Stage 6: parity with Pronto's built-in pages, after which Pronto retires them.
- [x] Stage 7: the read-only build hosted on the Pronto site, checked daily as the acceptance test (changes 010 to 012).
- [ ] Pronto passes `about` and `home_label` for its sources, so the site calls Calderbank fictional, shows its vocabulary as a table and says Back to Pronto (asked 6 December 2026).
- [ ] Ship the site's fonts with the web build once hosts allow `font-src 'self'`.
- [ ] Remember a dragged layout between visits.
- [x] The repository is public, and outside contributions come as pull requests that the owner reviews and merges (change 030, 13 December 2026).
- [ ] A trademark policy for the names ProntoView, Pronto, Dromopronto, Skill-O and dromologue.ai (the owner's to decide).
- [ ] Owner, in the repository's settings: secret scanning and push protection, Dependabot alerts and security updates, private vulnerability reporting, and a ruleset on `main` (no force-push or deletion; a pull request with an approval and the `test` check; the owner may bypass), as change 030 lists.
- [ ] Owner: make PRONTO_READ_TOKEN and PRONTO_DISPATCH_TOKEN fine-grained tokens, each limited to dromologue-ai/dromologue-pronto with the least access it needs.
