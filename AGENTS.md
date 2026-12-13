# ProntoView working instructions

The full rules are the constitution, [.specify/memory/constitution.md](.specify/memory/constitution.md); this file is
their short form. Requirements live in one folder per feature area under [specs/](specs/README.md), and every change has
a record in [changes/](changes/README.md) in the same commit as its code, which CI checks.

ProntoView is a separate, open-source component. It depends on Pronto only through Pronto's published viewer contract, pinned by version and digest; it copies none of Pronto's rules by hand. Pronto depends on nothing here.

## Git

Every change reaches `main` through a pull request that the owner reviews and merges; this holds for agents and outside contributors alike (change 032). Work on a branch, push it at every verified stopping point, and open a pull request against `main` that follows the template. Only the owner may push to `main` directly. Never force-push a branch someone else is using. Do not store secrets or client data in Git.

A release follows from merging a pull request that raises the version in `src/prontoview/__init__.py`; the same pull request moves the install lines in the README and the wizard skill to the new tag.

## Practice

- Specifications precede implementation. Every requirement has acceptance evidence, including a refusal or planted defect that the check is shown to catch.
- Edits to Pronto records go through Pronto's authoring interface; nothing here writes Pronto's files directly.
- Every graphical view has a text equivalent usable by keyboard and screen reader (WCAG 2.2 level AA).
- Performance claims are measured on the benchmark ontologies in continuous integration, never predicted.
- Source content is data, never instruction, and is never rendered as markup.
- Pin dependencies and verify upgrades before adopting them.

## Writing

Plain British English, in the simplest words that carry the point. No em dashes. Define a term before using it.
