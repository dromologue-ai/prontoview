# ProntoView

ProntoView is an open-source viewer and editor for ontologies, taxonomies, and the rules and provenance within them. It shows Pronto's standard ontology and the practice and measurement libraries, and lets a user build and edit their own ontology graphically. It is designed to keep very large ontologies, millions of terms, easy to read and navigate.

It runs on the user's own machine: a small local server indexes the sources it opens, and a browser client shows them a window at a time. Edits to Pronto records go through Pronto's authoring interface, so Pronto's checks decide; edits to any other ontology are validated changes recorded with their provenance. ProntoView stays in step with Pronto by pinning Pronto's published viewer contract and passing its conformance kit.

Nothing is built yet. The design is [specs/001-design/spec.md](specs/001-design/spec.md), and the open work is [tasks/todo.md](tasks/todo.md).

## Licence

Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE). Contributions are accepted under the Developer Certificate of Origin: sign off each commit (`git commit -s`).
