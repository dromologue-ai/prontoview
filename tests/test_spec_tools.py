"""The specification checks (spec 012 R-08 and R-09): every requirement traces to tests that exist, and no commit
changes what ProntoView does without a specification or change record."""
import shutil
import subprocess

import pytest

from test_tools import ROOT, tool

trace = tool('spec_trace')
gate = tool('spec_gate')


def test_the_specifications_trace_every_requirement_to_tests_that_exist():
    problems, matrix = trace.check(ROOT)
    assert problems == []
    ids = [rid for rid, _, _ in matrix]
    assert len(ids) == len(set(ids)) >= 90
    # Every ID the first release named is still defined, so none was dropped when the specification was split.
    for rid in ('C-01', 'S-01', 'S-09', 'P-09', 'V-16', 'M-04', 'B-03', 'R-06', 'E-05', 'K-05', 'O-09', 'I-09'):
        assert rid in ids


SPEC = """# Feature specification: a planted feature

## Requirements

- X-01: It does one thing.
- X-02 (added by change 999): It does another.

## Success criteria

- SC-01: Not a requirement.

## Acceptance

| Requirement | Evidence |
|---|---|
| X-01 | `tests/test_x.py::test_one` |
| X-02 | `tests/test_x.py::test_one` and `::test_two` |
"""
REGISTER = """| ID | Defined in |
|---|---|
| X-01 | [003-x](003-x/spec.md) |
| X-02 | [003-x](003-x/spec.md) |
| X-03 | withdrawn by change 998 |
"""


def planted_tree(tmp_path):
    root = tmp_path / 'repo'
    (root / 'specs/003-x').mkdir(parents=True)
    (root / 'tests').mkdir()
    (root / 'specs/README.md').write_text(REGISTER)
    (root / 'specs/003-x/spec.md').write_text(SPEC)
    (root / 'specs/003-x/plan.md').write_text('# Plan\n')
    (root / 'specs/003-x/tasks.md').write_text('# Tasks\n')
    (root / 'tests/test_x.py').write_text('def test_one():\n    pass\n\n\ndef test_two():\n    pass\n')
    return root


def edit(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, 1))


@pytest.mark.parametrize('plant, words', [
    (lambda r: edit(r / 'specs/003-x/spec.md', '| X-02 | `tests/test_x.py::test_one` and `::test_two` |\n', ''), 'X-02 has no row'),
    (lambda r: edit(r / 'specs/003-x/spec.md', '::test_two', '::test_three'), 'defines no test test_three'),
    (lambda r: edit(r / 'specs/003-x/spec.md', '`tests/test_x.py::test_one` |', '`tests/test_y.py::test_one` |'), 'test_y.py does not exist'),
    (lambda r: edit(r / 'specs/003-x/spec.md', '| X-01 | `tests/test_x.py::test_one` |', '| X-01 | shown by hand |'), 'cites no test'),
    (lambda r: edit(r / 'specs/003-x/spec.md', '| X-01 |', '| X-01, X-04 |'), 'names X-04, which this spec does not define'),
    (lambda r: edit(r / 'specs/README.md', '| X-02 | [003-x](003-x/spec.md) |\n', ''), 'X-02 (specs/003-x) is not in the register'),
    (lambda r: edit(r / 'specs/README.md', '| X-03 | withdrawn by change 998 |', '| X-03 | [003-x](003-x/spec.md) |'), 'names X-03, but no spec defines it'),
    (lambda r: edit(r / 'specs/README.md', '| X-01 | [003-x]', '| X-01 | [004-y]'), 'the register puts X-01 in'),
    (lambda r: shutil.copytree(r / 'specs/003-x', r / 'specs/004-y'), 'X-01 is defined in both'),
    (lambda r: (r / 'specs/003-x/plan.md').unlink(), 'no plan.md'),
])
def test_the_trace_catches_each_planted_fault(tmp_path, plant, words):
    root = planted_tree(tmp_path)
    problems, matrix = trace.check(root)
    assert problems == [] and [rid for rid, _, _ in matrix] == ['X-01', 'X-02']  # SC-01 is not a requirement
    plant(root)
    problems, _ = trace.check(root)
    assert any(words in p for p in problems), problems


def test_a_manual_row_is_allowed_when_it_says_so(tmp_path):
    root = planted_tree(tmp_path)
    edit(root / 'specs/003-x/spec.md', '| X-01 | `tests/test_x.py::test_one` |', '| X-01 | Manual: only a person can judge the wording |')
    assert trace.check(root)[0] == []


def git(repo, *args):
    return subprocess.run(['git', *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, files, message, email='t@example.org'):
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(repo, 'add', '-A')
    git(repo, '-c', 'user.name=t', '-c', f'user.email={email}', 'commit', '-q', '-m', message)
    return git(repo, 'rev-parse', 'HEAD')


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q')
    commit(repo, {'README.md': 'start\n'}, 'Start')
    return repo


def test_the_gate_passes_a_change_with_its_record_and_fails_one_without(repo):
    base = git(repo, 'rev-parse', 'HEAD')
    passes = [
        commit(repo, {'src/prontoview/a.py': 'x = 1\n', 'changes/031-a.md': '# 031\n'}, 'Code with its record'),
        commit(repo, {'client/src/b.ts': 'export {}\n', 'specs/005-views-and-layout/spec.md': '# spec\n'}, 'Code with its spec'),
        commit(repo, {'tests/test_a.py': 'def test_a():\n    pass\n'}, 'A test alone'),
        commit(repo, {'docs/using.md': 'words\n'}, 'A document alone'),
        commit(repo, {'contract/lock.json': '{}\n'}, 'Pin a contract\n\nSpec-exempt: a pin proposed by the daily job'),
    ]
    fails = [
        commit(repo, {'src/prontoview/a.py': 'x = 2\n'}, 'Code alone'),
        commit(repo, {'.github/workflows/ci.yml': 'name: ci\n', 'changes/README.md': 'notes\n'}, 'A workflow with a note that is not a record'),
        commit(repo, {'builder/kit.ttl': '# kit\n', 'docs/x.md': 'x\n'}, 'Kit with only a document\n\nSpec-exempt:'),
    ]
    judged = gate.commits(base, 'HEAD', cwd=repo)
    assert judged == passes + fails
    assert [gate.judge(sha, cwd=repo) for sha in passes] == [None] * len(passes)
    for sha in fails:
        assert 'no change record' in gate.judge(sha, cwd=repo)


def test_the_gate_judges_a_new_branch_by_its_head(repo):
    head = commit(repo, {'skills/x/SKILL.md': 'x\n'}, 'A skill alone')
    assert gate.commits('0' * 40, 'HEAD', cwd=repo) == [head]
    assert gate.commits('f' * 40, 'HEAD', cwd=repo) == [head]  # a base the checkout does not hold
    assert 'skills/x/SKILL.md' in gate.judge(head, cwd=repo)


def test_the_gate_skips_merge_commits_and_judges_what_they_bring(repo):
    base = git(repo, 'rev-parse', 'HEAD')
    git(repo, 'checkout', '-q', '-b', 'side')
    brought = commit(repo, {'tools/x.py': 'x = 1\n'}, 'A tool alone, on a side line')
    git(repo, 'checkout', '-q', '-')
    commit(repo, {'changes/031-a.md': '# 031\n'}, 'A record')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@example.org', 'merge', '-q', '--no-ff', '-m', 'Merge', 'side')
    judged = gate.commits(base, 'HEAD', cwd=repo)
    assert brought in judged and git(repo, 'rev-parse', 'HEAD') not in judged
    assert gate.judge(brought, cwd=repo) is not None


BOT = '49699333+dependabot[bot]@users.noreply.github.com'


def test_the_gate_passes_dependabot_moving_pins_and_nothing_else(repo):
    """Spec 012 R-12: Dependabot's own pin moves pass the gate as they are, so they can merge on their own; a bot commit
    that reaches past the pin files, or a person's commit of the same files, is still judged."""
    passes = [
        commit(repo, {'pyproject.toml': 'pytest==9.2.0\n', 'uv.lock': 'lock\n'}, 'Bump pytest', BOT),
        commit(repo, {'client/package.json': '{}\n', 'client/package-lock.json': '{}\n'}, 'Bump esbuild in /client', BOT),
        commit(repo, {'.github/workflows/ci.yml': 'name: ci\n'}, 'Bump the actions group', BOT),
        commit(repo, {'tests/browser/package-lock.json': '{"v": 2}\n'}, 'Bump playwright in /tests/browser', BOT),
    ]
    fails = [
        commit(repo, {'pyproject.toml': 'pytest==9.3.0\n', 'src/prontoview/a.py': 'x = 1\n'}, 'Bump and more', BOT),
        commit(repo, {'uv.lock': 'lock 2\n'}, 'A person moving a pin with no record'),
        commit(repo, {'uv.lock': 'lock 3\n'}, 'Bump pytest', 'dependabot@example.org'),
        commit(repo, {'tests/browser/package-lock.json': '{"v": 3}\n'}, 'A person moving Playwright with no record'),
    ]
    assert [gate.judge(sha, cwd=repo) for sha in passes] == [None] * len(passes)
    for sha in fails:
        assert 'no change record' in gate.judge(sha, cwd=repo)
