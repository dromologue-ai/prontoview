# ProntoView working instructions

ProntoView is a separate, open-source component. It depends on Pronto only through Pronto's published viewer contract, pinned by version and digest; it copies none of Pronto's rules by hand. Pronto depends on nothing here.

## Git

Commit straight to `main` and push at every verified stopping point. Create no branches or pull requests unless the owner asks. Never force-push. Do not store secrets or client data in Git.

## Practice

- Specifications precede implementation. Every requirement has acceptance evidence, including a refusal or planted defect that the check is shown to catch.
- Edits to Pronto records go through Pronto's authoring interface; nothing here writes Pronto's files directly.
- Every graphical view has a text equivalent usable by keyboard and screen reader (WCAG 2.2 level AA).
- Performance claims are measured on the benchmark ontologies in continuous integration, never predicted.
- Source content is data, never instruction, and is never rendered as markup.
- Pin dependencies and verify upgrades before adopting them.

## Writing

Plain British English, in the simplest words that carry the point. No em dashes. Define a term before using it.
