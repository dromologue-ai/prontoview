# ProntoView open work

This file holds open work only. The order follows the design's first release (specs/001-design/spec.md).

- [x] Pin Pronto's viewer contract (change 001; 1.1.0 from Pronto main, as Pronto has no release yet).
- [x] Add the daily job that proposes an update when Pronto releases a new contract (change 005; it finds nothing until Pronto's releases carry the contract archive).
- [ ] Ask Pronto to name, in the operation table, the vocabulary class each operation kind edits, and drop the client's own mapping (change 003).
- [ ] Ask Pronto for a pack-check path in the authoring interface, so the kit's red packs can be judged (change 002).
- [x] Stage 1: the server and index over files, search, the tree, the focus view and the detail panel, reading the contract (changes 002 and 003).
- [ ] Stage 2: editing through Pronto's authoring interface and the conformance kit pass (changes 002, 003); the specialised practice, measure, taxonomy, rules and provenance views remain.
- [ ] Stage 3: the map and `prontoview bench` are done and the budgets are met on the 1.2M-statement fixture (change 004); the Gene Ontology and NCBI taxonomy runs in continuous integration remain.
- [ ] Owner: add repository secrets PRONTO_READ_TOKEN (read dromologue-pronto, for CI and releases) and PRONTO_DISPATCH_TOKEN (send repository_dispatch to dromologue-pronto) to this repository.
- [ ] Index building peaks near 1 GB in Oxigraph's bulk loader; load in smaller batches for small laptops.
- [ ] Create new records from the page (the forms edit existing ones today).
- [ ] Stage 4: editing general ontologies through validated RDF Patch, with history, undo, compare and changesets.
- [ ] Stage 5: the mappings view, several open sources, and remote sources (SPARQL, TrustGraph, the Pronto hub).
- [ ] Stage 6: parity with Pronto's built-in pages, after which Pronto retires them.
- [ ] Stage 7: the read-only build hosted on the Pronto site.
- [ ] Make the repository public with the first release, with a trademark policy for the names.
