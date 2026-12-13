# ProntoView working instructions

The full rules are the constitution, [.specify/memory/constitution.md](.specify/memory/constitution.md); this file is
their short form. Requirements live in one folder per feature area under [specs/](specs/README.md), and every change has
a record in [changes/](changes/README.md) in the same commit as its code, which CI checks.

ProntoView is a separate, open-source component. It owns and publishes the viewer contract, which Pronto implements and pins by version and digest (change 034); it takes Skill-O from the skill-o package, pinned by version, and is the home of the ontology builder's kit. It reaches nothing below it: no test, workflow or release checks out Pronto or tells it anything.

## Git

Every change reaches `main` through a pull request that the owner reviews and merges; this holds for agents and outside contributors alike (change 032). Work on a branch, push it at every verified stopping point, and open a pull request against `main` that follows the template. Only the owner may push to `main` directly. Never force-push a branch someone else is using. Do not store secrets or client data in Git.

A release follows from merging a pull request that raises the version in `src/prontoview/__init__.py`; the same pull request moves the install lines in the README and the wizard skill to the new tag.

## One route for change

the owner's rule, 13 December 2026, for every Dromologue repository. Change flows
one way, by one route only. Skill-O is at the top. the practices repository and
prontoview take from Skill-O. pronto takes from prontoview and
the practices repository. the skills repository takes from prontoview and
the practices repository. the site repository takes from pronto alone. No
repository pushes into another, dispatches to it or edits its files.

This repository takes from Skill-O alone. pronto and the skills repository take from it.

Each repository pins the release or commit of every repository it depends on,
and it is that repository's own job to check each dependency for its latest
update and to adapt to it. Nothing upstream tells it. The only thing that may
run against the flow is a feature request from one repository to another,
filed in the asking repository's `requests/` folder. Instructions from the owner
to this repository are in `the maintainer's notes`; the repository dependencies
page lists both and shows whether each is deployed.

## Practice

- Specifications precede implementation. Every requirement has acceptance evidence, including a refusal or planted defect that the check is shown to catch.
- Edits to Pronto records go through the authoring interface the contract defines and Pronto implements; nothing here writes Pronto's files directly.
- Every graphical view has a text equivalent usable by keyboard and screen reader (WCAG 2.2 level AA).
- Performance claims are measured on the benchmark ontologies in continuous integration, never predicted.
- Source content is data, never instruction, and is never rendered as markup.
- Pin dependencies and verify upgrades before adopting them.

## Writing

Plain British English, in the simplest words that carry the point. No em dashes. Define a term before using it.
