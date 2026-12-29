"""Change 075: the ontology skills ProntoView ships are the latest their source publishes, checked before every release,
and taken in only when every file matches the published manifest."""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import shutil
import threading
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ontology_skills', ROOT / 'tools/ontology_skills.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
SIX = ['create-an-agent-skill', 'create-an-ontology', 'create-an-ontology-from-documents', 'extend-an-ontology',
       'map-an-ontology-to-data', 'test-an-ontology']


def publish(folder: Path, skills: Path, bump: str | None = None) -> dict:
    """Write a source site into folder from the skills in skills/, as the source publishes it."""
    (folder / 'downloads').mkdir(parents=True)
    manifest = {'skills': {}, 'bundle': '/downloads/all.zip'}
    with zipfile.ZipFile(folder / 'downloads/all.zip', 'w') as archive:
        for name in SIX:
            files = {}
            for p in sorted((skills / name).rglob('*')):
                if p.is_file() and '__pycache__' not in p.parts:
                    data = p.read_bytes()
                    if bump and name == bump and p.name == 'SKILL.md':
                        data += b'\nA newer line.\n'
                    rel = p.relative_to(skills / name).as_posix()
                    archive.writestr(f'{name}/{rel}', data)
                    files[rel] = hashlib.sha256(data).hexdigest()
            manifest['skills'][name] = {'version': '9.9.9' if name == bump else '1.1.0', 'files': files}
    (folder / 'downloads/skills.json').write_text(json.dumps(manifest), encoding='utf-8')
    return manifest


@pytest.fixture
def served(tmp_path):
    root = tmp_path / 'site'
    root.mkdir()
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield root, f'http://127.0.0.1:{server.server_port}'
    server.shutdown()
    server.server_close()


def test_the_copies_match_a_manifest_made_from_them(tmp_path):
    manifest = publish(tmp_path / 'site', ROOT / 'skills')
    assert tool.problems(manifest) == []


@pytest.mark.parametrize('plant, words', [
    (lambda m: m['skills']['test-an-ontology']['files'].update({'SKILL.md': '0' * 64}), 'test-an-ontology/SKILL.md differs from the latest'),
    (lambda m: m['skills']['create-an-ontology']['files'].update({'references/new.md': '0' * 64}), 'create-an-ontology/references/new.md is in the latest'),
    (lambda m: m['skills']['extend-an-ontology']['files'].pop('SKILL.md'), 'extend-an-ontology/SKILL.md is here but not in the latest'),
    (lambda m: m['skills'].update({'a-seventh-skill': {'version': '1.0.0', 'files': {'SKILL.md': '0' * 64}}}), 'a-seventh-skill 1.0.0 is published but not here'),
    (lambda m: m['skills'].clear(), 'the manifest lists no skills'),
])
def test_each_planted_difference_is_named(tmp_path, plant, words):
    manifest = publish(tmp_path / 'site', ROOT / 'skills')
    plant(manifest)
    assert any(words in p for p in tool.problems(manifest)), tool.problems(manifest)


def test_check_fails_on_a_newer_published_skill_and_update_takes_it(served, tmp_path, capsys):
    site, address = served
    repo = tmp_path / 'repo'
    shutil.copytree(ROOT / 'skills', repo / 'skills')
    publish(site, ROOT / 'skills', bump='map-an-ontology-to-data')
    manifest = json.loads(tool.fetch(address + tool.MANIFEST))
    assert tool.problems(manifest, repo) == ['map-an-ontology-to-data/SKILL.md differs from the latest map-an-ontology-to-data 9.9.9']
    (repo / 'skills/create-an-ontology/references/stray.md').write_text('left behind\n')
    assert 'map-an-ontology-to-data 9.9.9' in tool.update(address, repo)
    assert tool.problems(manifest, repo) == []
    assert not (repo / 'skills/create-an-ontology/references/stray.md').exists()
    assert (repo / 'skills/prontoview-ontology-wizard/SKILL.md').is_file()  # ProntoView's own skill is left alone


def test_update_refuses_a_zip_that_does_not_match_its_manifest(served, tmp_path):
    site, address = served
    repo = tmp_path / 'repo'
    shutil.copytree(ROOT / 'skills', repo / 'skills')
    publish(site, ROOT / 'skills')
    with zipfile.ZipFile(site / 'downloads/all.zip', 'a') as archive:
        archive.writestr('test-an-ontology/SKILL.md', b'tampered\n')
    before = (repo / 'skills/test-an-ontology/SKILL.md').read_bytes()
    with pytest.raises(SystemExit, match='does not match the manifest'):
        tool.update(address, repo)
    assert (repo / 'skills/test-an-ontology/SKILL.md').read_bytes() == before


@pytest.mark.parametrize('plant, words', [
    (lambda m: m['skills'].update({'prontoview-ontology-wizard': m['skills']['test-an-ontology']}), 'skills/pack.yaml does not list'),
    (lambda m: m['skills'].update({'..': m['skills']['test-an-ontology']}), 'skills/pack.yaml does not list'),
    (lambda m: m['skills']['test-an-ontology']['files'].update({'../../src/x.py': '0' * 64}), 'outside its skill'),
    (lambda m: m['skills']['test-an-ontology']['files'].update({'/etc/x': '0' * 64}), 'outside its skill'),
    (lambda m: m.update({'bundle': '@elsewhere.test/all.zip'}), 'as its zip'),
])
def test_update_refuses_a_manifest_that_reaches_outside_the_six_and_writes_nothing(served, tmp_path, plant, words):
    site, address = served
    repo = tmp_path / 'repo'
    shutil.copytree(ROOT / 'skills', repo / 'skills')
    manifest = publish(site, ROOT / 'skills', bump='create-an-ontology')
    plant(manifest)
    (site / 'downloads/skills.json').write_text(json.dumps(manifest), encoding='utf-8')
    before = {p: p.read_bytes() for p in (repo / 'skills').rglob('*') if p.is_file()}
    with pytest.raises(SystemExit, match=words):
        tool.update(address, repo)
    assert {p: p.read_bytes() for p in (repo / 'skills').rglob('*') if p.is_file()} == before


def test_an_unreachable_source_is_named_in_plain_words():
    with pytest.raises(SystemExit, match='could not be read'):
        tool.fetch('http://127.0.0.1:9/downloads/skills.json')


def test_the_command_exits_non_zero_on_a_difference(served):
    site, address = served
    publish(site, ROOT / 'skills', bump='test-an-ontology')
    assert tool.main(['check', '--source', address]) == 1
    (site / 'downloads/skills.json').unlink()
    (site / 'downloads/all.zip').unlink()
    (site / 'downloads').rmdir()
    publish(site, ROOT / 'skills')
    assert tool.main(['check', '--source', address]) == 0


def test_only_a_change_that_raises_the_version_is_checked_in_ci(tmp_path):
    import subprocess
    repo = tmp_path / 'repo'
    (repo / 'src/prontoview').mkdir(parents=True)
    init = repo / 'src/prontoview/__init__.py'
    init.write_text('__version__ = "1.0.0"\n')
    git = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.org', *a], cwd=repo,  # noqa: E731
                                    check=True, capture_output=True)
    git('init', '-q')
    git('add', '.')
    git('commit', '-q', '-m', 'one')
    assert tool.version_changed('HEAD', repo) is False
    init.write_text('"""A new docstring."""\n__version__ = "1.0.0"\n')
    assert tool.version_changed('HEAD', repo) is False  # an edit that keeps the version is no release
    init.write_text('__version__ = "1.1.0"\n')
    assert tool.version_changed('HEAD', repo) is True
    # Change 102: a version raised but not yet released is released by the next merge, so that change is checked as well.
    git('commit', '-q', '-am', 'two')
    assert tool.version_changed('HEAD', repo) is False and tool.unreleased(repo) is True
    git('tag', 'v1.1.0')
    assert tool.unreleased(repo) is False
    assert tool.version_changed('', repo) is True and tool.version_changed('0' * 40, repo) is True
