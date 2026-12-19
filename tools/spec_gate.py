"""Fail a change to ProntoView's behaviour that carries no specification or change record (constitution, principle I).

Every commit in the range that touches what ProntoView does (its code, its client, the builder kit, the skills it ships,
the pinned contract, its tools or its workflows) must, in the same commit, add or change a change record in
`changes/` or a specification in `specs/`. A commit that only moves a pin or mends a typo may say why it needs neither
in a `Spec-exempt: <reason>` trailer, which stays in the history for anyone to read. A commit by Dependabot that touches
only the pin files (the Python and client manifests and locks, and the workflows' pinned Actions) moves pins and nothing
else, and passes as it is (change 037). Merge commits are not judged: the commits they bring in are.

    python3 tools/spec_gate.py BASE HEAD     judge every commit after BASE up to HEAD
    python3 tools/spec_gate.py HEAD          judge one commit

A BASE of forty zeros (a new branch) or one the checkout does not hold judges HEAD alone.
"""
from __future__ import annotations

import re
import subprocess
import sys

BEHAVIOUR = ('src/', 'client/src/', 'client/package.json', 'client/package-lock.json', 'builder/', 'skills/',
             'contract/', 'tools/', '.github/workflows/', 'pyproject.toml', 'uv.lock',
             'tests/browser/package.json', 'tests/browser/package-lock.json')
RECORD = re.compile(r'^(changes/\d{3}-[^/]+\.md|specs/.+\.md|\.specify/memory/constitution\.md)$')
EXEMPT = re.compile(r'^Spec-exempt:\s*\S.*$', re.MULTILINE)
DEPENDABOT = re.compile(r'^(\d+\+)?dependabot\[bot\]@users\.noreply\.github\.com$')
# Change 071: the browser tests' Playwright lockfile is a pin file too.
PINS = re.compile(r'^(pyproject\.toml|uv\.lock|(client|tests/browser)/package(-lock)?\.json|\.github/workflows/[^/]+\.ya?ml)$')


def git(*args: str, cwd: str | None = None) -> str:
    return subprocess.run(['git', *args], check=True, capture_output=True, text=True, cwd=cwd).stdout


def commits(base: str | None, head: str, cwd: str | None = None) -> list[str]:
    if base and set(base) != {'0'}:
        try:
            git('cat-file', '-e', f'{base}^{{commit}}', cwd=cwd)
            return git('rev-list', '--no-merges', '--reverse', f'{base}..{head}', cwd=cwd).split()
        except subprocess.CalledProcessError:
            pass
    return git('rev-list', '--no-merges', '-1', head, cwd=cwd).split()


def judge(sha: str, cwd: str | None = None) -> str | None:
    """None when the commit passes; otherwise why it does not."""
    files = [f for f in git('diff-tree', '--no-commit-id', '--name-only', '-r', '--root', sha, cwd=cwd).splitlines() if f]
    behaviour = [f for f in files if f.startswith(BEHAVIOUR)]
    if not behaviour:
        return None
    if any(RECORD.match(f) for f in files):
        return None
    if DEPENDABOT.match(git('log', '-1', '--format=%ae', sha, cwd=cwd).strip()) and all(PINS.match(f) for f in files):
        return None
    if EXEMPT.search(git('log', '-1', '--format=%B', sha, cwd=cwd)):
        return None
    shown = ', '.join(behaviour[:5]) + (f' and {len(behaviour) - 5} more' if len(behaviour) > 5 else '')
    return f'changes {shown} with no change record in changes/, no specification in specs/ and no Spec-exempt trailer'


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (1, 2):
        print(__doc__, file=sys.stderr)
        return 2
    base, head = (None, args[0]) if len(args) == 1 else (args[0], args[1])
    failed = 0
    for sha in commits(base, head):
        why = judge(sha)
        subject = git('log', '-1', '--format=%h %s', sha).strip()
        if why:
            failed += 1
            print(f'FAIL {subject}: {why}')
        else:
            print(f'ok   {subject}')
    if failed:
        print(f'\n{failed} commit(s) change behaviour without a specification or change record. Add the change record '
              '(changes/NNN-name.md) or the specification delta to the same commit, or, for a pin or a typo, a '
              '"Spec-exempt: <reason>" trailer. See .specify/memory/constitution.md, principle I.')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
