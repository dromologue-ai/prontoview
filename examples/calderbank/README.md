# Calderbank, a fictional example

Calderbank is a made-up firm. These files are its ontology and its records, a worked example large enough to show what
ProntoView does with a real-sized model: some 3,800 terms in the ontology, with the SHACL rules a record must meet, and
some 4,000 records checked against them. Nothing here describes a real organisation, person or client.

| File | What it holds | Statements |
| --- | --- | --- |
| `vocabulary.ttl.gz` | The vocabulary: classes, properties and their definitions | 24,070 lines |
| `graph.ttl.gz` | The terms of the knowledge graph | 3,280 lines |
| `shapes.ttl.gz` | The SHACL shapes: what each kind of record must have | 15,188 lines |
| `records.nq.gz` | The firm's records, in N-Quads, mapped onto the ontology above | 35,714 lines |

The three Turtle files together are the ontology, 57,042 statements; the records are 35,714 more. Each file is gzipped
with `gzip -9n`, and ProntoView reads gzipped Turtle and N-Quads as they are.

ProntoView's own site opens Calderbank first in its viewer, one source with its records in it, beside the smaller tool library
of the builder kit. `tools/official_site.py` joins the three ontology files and the records, taken out of their named graphs, into one
Turtle file for `prontoview publish`, so the viewer's Data switch shows the records, and `tests/test_official_site.py` checks that no statement is lost on the way.

These files are under the Apache License 2.0, like the rest of this repository.
