# Standards

The standards the ontology builder works to, kept here so that every check runs
against a known copy and nothing is fetched at check time.

`manifest.yaml` is written by hand. It names each W3C specification the builder
conforms to, with the version it uses and the successors it watches; each
vocabulary file a standard publishes, with its source and licence; any web page
a standard is published as, and any reference tool on PyPI. `lock.json` is
written by `tools/standards.py --update` and never by hand: the digest, size and
date of every stored file, and the latest W3C version of every specification.
`vocabularies/` holds the vocabulary files exactly as their sources served them.

Three things keep the store current and the repository compliant with it.

- `python3 /Users/justinarbuckle/code/dromologue-practices/tools/standards.py --verify` checks the stored copies against `lock.json`. `tools/check.py` runs it.
- `python3 /Users/justinarbuckle/code/dromologue-practices/tools/compliance.py` checks every ontology, shape file and Turtle example in the repository against the stored copies: parsing, terms, SHACL, the builder's own rules, records broken on purpose, round trips, the OWL 2 DL profile and a reasoner. `tools/check.py` runs it when rdflib and pySHACL are installed; CI always does, with ROBOT, so nothing is skipped on main.
- `.github/workflows/standards.yml` runs every Monday. It fetches the standards, and commits the new copies to main only when the compliance check still passes. Otherwise it opens an issue. It also opens an issue when a watched successor becomes a W3C Recommendation or a pinned tool has a new release, because adopting one is a decision for a person, made by editing `manifest.yaml`.

The same store, with the builder kit and the checks, is copied into ProntoView by `tools/builder_kit.py --sync-to`, and ProntoView's tests fail if its copy drifts from this one.

Each vocabulary keeps its own licence, recorded in `manifest.yaml`.
