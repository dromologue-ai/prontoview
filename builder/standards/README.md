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
`notations` names the open notations the viewer draws in: VOWL 2 (change 056) and the UML profile for OWL of
the OMG Ontology Definition Metamodel (change 060);
they are listed for reference and held to by tests, not fetched or locked.

Two things keep the store current and the work compliant with it.

- `prontoview validate` checks an ontology, shape file or data file against the stored copies: parsing, terms, SHACL, the builder's own rules, records broken on purpose, round trips, and with ROBOT the OWL 2 DL profile and a reasoner.
- Adopting a newer specification or a watched successor is a decision for a person, made by editing `manifest.yaml`, in a pull request like any other change.

This store's home is ProntoView (change 034).

Each vocabulary keeps its own licence, recorded in `manifest.yaml`.
