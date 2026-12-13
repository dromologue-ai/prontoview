# 033 Hostile files refused early

Tier: small. 13 December 2026. No version change. Spec 004-server-and-index (S-10 and S-11 added). First written as change 031 on a branch; renumbered when merged. From the review of 13 December 2026.

## Scope

Makes true: a gzip-compressed source may unpack only so far (4 GiB, or `PRONTOVIEW_MAX_UNPACKED`), so a small file cannot unpack without end; and no file makes ProntoView reach another machine, as the README promises. The validator's reader, rdflib, fetches a JSON-LD context given by address; `validate` now refuses such a file before reading it. The index's reader, Oxigraph, fetches nothing already. The development dependency pytest moves from 8.4.2 to 9.0.3, which fixes advisory PYSEC-2026-1845.

Would be wrong if: a compressed source past the limit were opened or left an index behind; a JSON-LD context were fetched by `validate`; or a context given inline were refused.

Builds on: changes 002 and 020. Extends: `src/prontoview/index.py` and `src/prontoview/builder.py`. The kit's `builder/ontology_check.py` is a locked copy of the skill's and is not changed; the guard sits in ProntoView's own call to it, and the skill should take the same guard upstream.

## Oracle

`tests/test_input_limits.py`: a 1.4 MB source refused under a 100 kB limit, with nothing left in the cache, and opened under a raised one; an unreadable setting falls back to the default. A local listener shows that rdflib fetches a remote context when handed the file (the planted defect: if rdflib ever stops, the test says the guard can be retired), and that after the guard `validate` refuses the file and the listener receives nothing. Contexts and imports are found at the top, in lists, inside a graph and in a nested node, and an inline context is not refused.

## Ship

The whole suite passes locally: 137 passed and 12 skipped (the steps that need Pronto or the large fixture).
