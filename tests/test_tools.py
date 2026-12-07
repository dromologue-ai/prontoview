"""The release tools: the web build is reproducible and names what the host must serve; the contract update job
proposes only a newer published contract and refuses an archive that fails the contract's checks."""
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
    assert len(fonts) == 7 and names == {'index.html', 'manifest.json', 'static/app.js', 'static/app.css', 'static/fonts.css', *fonts}
    assert manifest['read_only'] is True and 'api/edit' not in manifest['api'] and 'api/record' not in manifest['api']
    assert b'{{token}}' not in page and b'src="static/app.js"' in page


def test_the_update_job_proposes_only_a_newer_published_contract(monkeypatch, capsys):
    update = tool('contract_update')
    lock = json.loads((ROOT / 'contract/lock.json').read_text())
    major, minor, patch = (int(p) for p in lock['version'].split('.'))
    newer = f'{major}.{minor + 1}.0'
    monkeypatch.setattr(update, 'releases', lambda repository: [
        {'tag_name': 'v9', 'draft': False, 'prerelease': True, 'assets': [{'name': 'pronto-viewer-contract-99.0.0.tar.gz'}]},
        {'tag_name': 'v3', 'draft': False, 'prerelease': False, 'assets': [{'name': f'pronto-viewer-contract-{newer}.tar.gz'}]},
        {'tag_name': 'v2', 'draft': False, 'prerelease': False, 'assets': [{'name': 'pronto-viewer-contract-0.9.0.tar.gz'}]}])
    update.find('owner/pronto')
    assert capsys.readouterr().out.split() == ['newer=true', 'tag=v3', f'version={newer}']
    monkeypatch.setattr(update, 'releases', lambda repository: [
        {'tag_name': 'v2', 'draft': False, 'prerelease': False, 'assets': [{'name': f'pronto-viewer-contract-{lock["version"]}.tar.gz'}]}])
    update.find('owner/pronto')
    assert capsys.readouterr().out.split()[0] == 'newer=false'
