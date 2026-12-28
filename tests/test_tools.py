"""The release tools: the web build is reproducible and names what the host must serve; the viewer contract is built
here from its source (change 034), its archive and lock never fall behind it, and its version moves by the strictest
change."""
import gzip
import hashlib
import importlib.util
import io
import json
import shutil
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def tool(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_web_build_is_reproducible_read_only_and_carries_no_token(tmp_path):
    web = tool('web_build')
    first, second = web.write(tmp_path / 'a'), web.write(tmp_path / 'b')
    assert first.read_bytes() == second.read_bytes()
    with tarfile.open(first) as archive:
        names = set(archive.getnames())
        manifest = json.loads(archive.extractfile('manifest.json').read())
        page = archive.extractfile('index.html').read()
    fonts = {'static/' + p.name for p in (ROOT / 'src/prontoview/static').glob('*.woff2')}
    assert len(fonts) == 7 and names == {'index.html', 'manifest.json', 'static/app.js', 'static/formats.js', 'static/app.css', 'static/fonts.css', *fonts}
    assert manifest['read_only'] is True and 'api/edit' not in manifest['api'] and 'api/record' not in manifest['api']
    # Every path the manifest lists is one a read-only host answers (changes 040 to 044 added five).
    from prontoview.hosted import READ_ONLY
    assert {path.removeprefix('api/') for path in manifest['api']} <= READ_ONLY
    assert {'api/questions', 'api/question', 'api/facets', 'api/file', 'api/compare'} <= set(manifest['api'])
    assert b'{{token}}' not in page and b'src="static/app.js"' in page


def test_the_contract_is_built_here_from_its_source_and_matches_its_archive():
    build = tool('contract_build')
    assert build.check() == []
    lock = json.loads((ROOT / 'contract/lock.json').read_text())
    files = build.source_files()
    assert hashlib.sha256(build.pack(files, lock['version'])).hexdigest() == lock['sha256']
    assert build.digest_of(files) == lock['digest'] and 'Pronto release' not in lock['source']


def test_a_planted_change_to_the_contract_source_is_caught(tmp_path):
    build = tool('contract_build')
    folder = tmp_path / 'contract'
    shutil.copytree(ROOT / 'contract', folder)
    target = folder / 'source/kit/vocabulary.ttl'
    target.write_bytes(target.read_bytes() + b'\n# planted\n')
    assert any('contract/source has changed' in p for p in build.check(folder))
    told = build.record(folder)
    assert build.check(folder) == []
    major, minor, patch = (int(x) for x in json.loads((ROOT / 'contract/record.json').read_text())['version'].split('.'))
    assert told['version'] == f'{major}.{minor}.{patch + 1}'


def test_a_removed_path_moves_the_major_version():
    build = tool('contract_build')
    previous = json.loads((ROOT / 'contract/record.json').read_text())
    current = json.loads(json.dumps(previous['summary']))
    current['paths'].remove('/v1/records')
    major = int(previous['version'].split('.')[0])
    assert build.next_version(previous, current, 'x') == f'{major + 1}.0.0'
    current = json.loads(json.dumps(previous['summary']))
    current['terms'].append('declaration.invented')
    assert build.next_version(previous, current, 'x').split('.')[1] == str(int(previous['version'].split('.')[1]) + 1)

def test_the_kit_lives_here_and_a_planted_change_is_named(monkeypatch, tmp_path):
    kit = tool('builder_kit')
    assert kit.verify() == []
    assert json.loads((ROOT / 'builder/KIT-LOCK.json').read_text())['home'] == 'https://github.com/dromologue-ai/prontoview'
    copy = tmp_path / 'repo'
    shutil.copytree(ROOT / 'builder', copy / 'builder')
    from prontoview import builder
    for name in builder.ONTOLOGY_SKILLS:
        shutil.copytree(ROOT / 'skills' / name, copy / 'skills' / name)
    monkeypatch.setattr(kit, 'BUILDER', copy / 'builder')
    monkeypatch.setattr(kit, 'SHARED', [(copy / 'builder' / s.relative_to(ROOT / 'builder'), d) if 'builder' in s.parts
                                        else (copy / s.relative_to(ROOT), d) for s, d in kit.SHARED])
    target = copy / 'builder/kit/archetype-shapes.ttl'
    target.write_text(target.read_text() + '\n# planted\n')
    assert kit.verify() == ['kit/archetype-shapes.ttl: differs from KIT-LOCK.json; run tools/builder_kit.py --lock']
