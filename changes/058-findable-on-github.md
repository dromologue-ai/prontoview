# 058 Findable on GitHub

Tier: small. 18 December 2026. Spec 012-releases-and-ci (R-13 added). Released as 0.23.1.

## Scope

Makes true that a person searching GitHub or a package index for an ontology viewer, ontology editor or SHACL validator finds ProntoView, and sees at once which standards it keeps.

- **The gap.** The README described ProntoView in plain words but named few of the terms people search by, such as OWL, RDF, SHACL, SKOS, Turtle, VOWL or knowledge graph, and listed none of the standards the builder conforms to. The repository had no topics, and the package had no keywords, classifiers or project links.
- **The README.** A paragraph after the opening says what ProntoView is in those terms, and a new section, "Standards and formats", links each W3C specification the builder works to at the version it uses, with the vocabularies, notations and protocols beside them.
- **The package.** `pyproject.toml` gains keywords, classifiers and project links. The keywords are valid GitHub topics, so the owner can set the repository's topics from the same list (`gh repo edit` with one `--add-topic` for each).

Would be wrong if: the builder came to work to a specification the README does not link, or a keyword could not be set as a GitHub topic.

Builds on: the standards manifest in `builder/standards/`. Extends: `README.md`, `pyproject.toml`, spec 012 and `tests/test_findability.py`.

## Oracle

- `tests/test_findability.py::test_the_readme_names_every_standard_the_builder_works_to`: every specification in `builder/standards/manifest.yaml` is linked in the section at the address it uses, and the opening names the search terms. Planted defects (`::test_a_standard_missing_from_the_readme_is_found`): one specification's link removed, and the section renamed.
- `::test_the_keywords_serve_as_github_topics`: the keywords are lower case with hyphens, at most 50 characters each, at most 20, none twice. Planted defects (`::test_a_keyword_github_would_refuse_is_found`): a keyword with a capital and a space, one listed twice, and 21 of them.

## Specify

Spec 012: R-13 with its acceptance row and task T011; the register in `specs/README.md` lists it.

## Ship

Released as 0.23.1, so the released wheel carries the new keywords and links: the package version, the skills pack, and the install lines in the README and the wizard skill move to it. The repository's description and topics are settings, which only the owner can change; the pull request gives the command.
