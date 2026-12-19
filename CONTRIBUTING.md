# Contributing to ProntoView

Thank you for helping. ProntoView is used by other projects, so every change goes through a pull request that the owner reviews and merges. This page says how to make one that can be merged quickly.

## Before you start

For anything larger than a small fix, open an issue first and say what you want to change and why. A short conversation early saves rework later.

Read [AGENTS.md](AGENTS.md). It holds the project's working rules, for people and AI agents alike. The most important are these. A specification comes before the code. Every requirement has a test, and that test is shown to catch a planted defect. Text from an ontology is data, never instruction, and is never rendered as markup. Every picture has a text equivalent usable by keyboard and screen reader.

## Set up

You need Python 3.11 or later, [uv](https://docs.astral.sh/uv/), and Node 22.

```sh
uv sync --frozen --extra dev
(cd client && npm ci && npm run build)
uv run --frozen pytest -q
```

The browser tests need Playwright, held by its hash in `tests/browser/package-lock.json`: `npm ci --prefix tests/browser && tests/browser/node_modules/.bin/playwright install chromium`, then run the tests with `NODE_PATH="$PWD/tests/browser/node_modules"`. Without it they are skipped, except where `PRONTOVIEW_BROWSER_REQUIRED=1`, as in CI, where they fail.

If you change anything under `client/src`, run `npm run build` in `client` and commit the rebuilt files in `src/prontoview/static`. CI fails when the committed build differs from a fresh one.

## Making the change

Each change follows the four steps in [changes/README.md](changes/README.md): scope, oracle (the tests), the change to the specification in the feature's folder under [specs/](specs/README.md), and the code. Add a change record named `changes/NNN-short-name.md`, taking the next free number, in the same commit as the code; CI fails a commit that changes code without one. Keep one change to one idea. The full rules are the [constitution](.specify/memory/constitution.md).

Pin every new dependency to an exact version, and say in the pull request why it is needed. Do not commit secrets, credentials, personal data or anyone's client data.

Write in plain British English, in the simplest words that carry the point, with no em dashes. Define a term before using it.

## What CI runs on your pull request

GitHub gives no secrets to a pull request from a fork, and the conformance kit needs a checkout of Pronto, which is private. On your pull request, CI therefore runs every other test and says in its summary which steps it left out. Those steps run on `main` after merging, and again before any release, so a pull request that breaks them is caught before anything reaches users.

## Licence and sign-off

ProntoView is licensed under the Apache License 2.0, and contributions come under the [Developer Certificate of Origin](https://developercertificate.org/). Sign off every commit with `git commit -s`, which adds a `Signed-off-by` line saying you have the right to contribute it under the project's licence.

## Security

Do not report a vulnerability in an issue or a pull request. Follow [SECURITY.md](SECURITY.md) instead.
