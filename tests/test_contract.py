"""The pinned viewer contract: one version, checked by digest before anything reads it (design: staying in step)."""
import gzip
import io
import json
import shutil
import tarfile
from pathlib import Path

import pytest

from prontoview import contract

ROOT = Path(__file__).resolve().parents[1]


def test_the_pinned_archive_matches_its_lock_and_manifest():
    pinned = contract.load()
    assert pinned.version == json.loads((ROOT / 'contract/lock.json').read_text())['version']
    assert pinned.manifest['contract_version'] == pinned.version
    assert pinned.manifest['licence'] == 'Apache-2.0'
    assert {op['name'] for op in pinned.operations} >= {'save-practice', 'remove-practice', 'save-discipline'}
    assert '/v1/operations/{operation}' in pinned.openapi['paths']
    assert pinned.expectations['fixtures']['example']['triples'] > 0


def _copy(tmp_path):
    folder = tmp_path / 'contract'
    shutil.copytree(ROOT / 'contract', folder)
    return folder


def _repack(archive: Path, name: str, data: bytes):
    with tarfile.open(archive) as old:
        members = [(m, old.extractfile(m).read()) for m in old.getmembers()]
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buffer, mtime=0) as packed, tarfile.open(fileobj=packed, mode='w') as new:
        for member, content in members:
            content = data if member.name == name else content
            member.size = len(content)
            new.addfile(member, io.BytesIO(content))
    archive.write_bytes(buffer.getvalue())


def test_a_changed_archive_is_refused(tmp_path):
    folder = _copy(tmp_path)
    archive = folder / json.loads((folder / 'lock.json').read_text())['archive']
    archive.write_bytes(archive.read_bytes() + b'\0')
    with pytest.raises(contract.ContractError, match='digest'):
        contract.load(folder)


def test_a_file_that_disagrees_with_the_manifest_is_refused_even_with_a_matching_lock(tmp_path):
    folder = _copy(tmp_path)
    lock = json.loads((folder / 'lock.json').read_text())
    archive = folder / lock['archive']
    _repack(archive, 'operations.json', b'{"operations": []}\n')
    import hashlib
    lock['sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    (folder / 'lock.json').write_text(json.dumps(lock))
    with pytest.raises(contract.ContractError, match='operations.json'):
        contract.load(folder)


def test_a_record_outside_the_contracts_vocabulary_is_shown_read_only():
    pinned = contract.load()
    iri = pinned.manifest['vocabulary']['version_iri']
    own = pinned.manifest['vocabulary']['version']
    assert pinned.covers(f'<x> <y> <{iri}> .')['covered'] is True
    future = iri.replace(own, f'{int(own.split(".")[0]) + 1}.0.0')
    verdict = pinned.covers(f'<x> <y> <{future}> .')
    assert verdict['covered'] is False and 'read-only' in verdict['reason']
    assert pinned.covers('<x> <y> <z> .')['covered'] is False
