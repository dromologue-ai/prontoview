"""Build the viewer contract ProntoView owns and publishes (change 034).

The contract's source is `contract/source/`: the authoring interface, the schema of a vocabulary declaration, the
schema of an implementer's edit cases and the conformance kit, with its fictional example vocabulary (change 036). `contract/record.json` holds the contract version, the digest of every artefact
and the summary a version change is judged by. `build` packs the source into one archive whose bytes depend only on
its content, so the archive in `contract/` and the one a release publishes are the same bytes. `record` moves the
version on by the strictest change since the last record: major for anything removed or renamed, minor for an
addition, patch for any other change. `check` fails when the archive or the record has fallen behind the source.

An implementer serves the authoring interface and its own vocabulary declaration, and pins the version it
conforms to; nothing here reads from any implementer.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / 'contract'
NAME = 'viewer-contract'


def _json(value) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode()


def source_files(folder: Path = CONTRACT / 'source') -> dict[str, bytes]:
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob('*'))
            if p.is_file() and p.relative_to(folder).as_posix() != 'manifest.json' and '__pycache__' not in p.parts}


def digest_of(files: dict[str, bytes]) -> str:
    """One digest of every artefact but the manifest, which names the contract version and so cannot be part of it."""
    lines = ''.join(f'{name} {hashlib.sha256(files[name]).hexdigest()}\n' for name in sorted(files) if name != 'manifest.json')
    return hashlib.sha256(lines.encode()).hexdigest()


def summary(files: dict[str, bytes]) -> dict:
    """What an implementer relies on by name: each path of the interface, each field of a declaration and of an edit case
    (`terms`), and the kit's files (`resources`). An implementer's operations are its own, declared at `GET /v1/vocabulary`,
    so the contract names none."""
    api = json.loads(files['authoring.openapi.json'])
    declaration = json.loads(files['declaration.schema.json'])
    edits = json.loads(files['edits.schema.json'])
    terms = {f'declaration.{name}' for name in declaration['properties']}
    terms |= {f'declaration.roles.{name}' for name in declaration['properties']['roles']['properties']}
    terms |= {f'declaration.records.{name}' for name in declaration['properties']['records']['properties']}
    terms |= {f'operation.{name}' for name in declaration['$defs']['operation']['properties']}
    terms |= {f'edit.{name}' for name in edits['properties']['edits']['items']['properties']}
    kit = sorted(name for name in files if name.startswith('kit/'))
    return {'terms': sorted(terms), 'resources': kit, 'paths': sorted(api['paths'])}


def next_version(previous: dict, current: dict, digest: str) -> str:
    if previous.get('version', '0.0.0') == '0.0.0':
        return '1.0.0'
    old = previous['summary']
    removed = added = False
    for key in ('terms', 'resources', 'paths'):
        removed |= bool(set(old.get(key, [])) - set(current[key]))
        added |= bool(set(current[key]) - set(old.get(key, [])))
    major, minor, patch = (int(part) for part in previous['version'].split('.'))
    if removed:
        return f'{major + 1}.0.0'
    if added:
        return f'{major}.{minor + 1}.0'
    if digest != previous.get('digest'):
        return f'{major}.{minor}.{patch + 1}'
    return previous['version']


def manifest(files: dict[str, bytes], version: str) -> bytes:
    declaration = json.loads(files['declaration.schema.json'])
    return _json({'contract': NAME, 'contract_version': version, 'licence': 'Apache-2.0',
                  'declaration': declaration['properties']['declaration']['const'],
                  'note': 'The contract holds no implementer\'s vocabulary; each implementer declares its own at GET /v1/vocabulary.',
                  'files': {name: hashlib.sha256(files[name]).hexdigest() for name in sorted(files)}})


def pack(files: dict[str, bytes], version: str) -> bytes:
    """One archive whose bytes depend only on its content: fixed order, times, owners and modes."""
    files = dict(files, **{'manifest.json': manifest(files, version)})
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buffer, mtime=0) as packed:
        with tarfile.open(fileobj=packed, mode='w', format=tarfile.PAX_FORMAT) as archive:
            for name in sorted(files):
                info = tarfile.TarInfo(name)
                info.size, info.mtime, info.mode, info.uid, info.gid, info.uname, info.gname = len(files[name]), 0, 0o644, 0, 0, '', ''
                archive.addfile(info, io.BytesIO(files[name]))
    return buffer.getvalue()


def record(contract: Path = CONTRACT) -> dict:
    """Move the version on by the strictest change since the last record, and rebuild the archive and the lock."""
    contract = Path(contract)
    files = source_files(contract / 'source')
    previous = json.loads((contract / 'record.json').read_text())
    current, digest = summary(files), digest_of(files)
    version = next_version(previous, current, digest)
    (contract / 'record.json').write_bytes(_json({'version': version, 'digest': digest, 'summary': current}))
    return write(contract)


def write(contract: Path = CONTRACT, out: Path | None = None) -> dict:
    """Write the archive at the recorded version, and the lock beside it when writing into the contract folder."""
    contract = Path(contract)
    files = source_files(contract / 'source')
    version = json.loads((contract / 'record.json').read_text())['version']
    data = pack(files, version)
    name = f'{NAME}-{version}.tar.gz'
    target = Path(out) if out else contract
    target.mkdir(parents=True, exist_ok=True)
    (target / name).write_bytes(data)
    result = {'contract': NAME, 'version': version, 'archive': name,
              'sha256': hashlib.sha256(data).hexdigest(), 'digest': digest_of(files)}
    if out is None:
        for old in list(contract.glob(f'{NAME}-*.tar.gz')) + list(contract.glob('pronto-viewer-contract-*.tar.gz')):
            if old.name != name:
                old.unlink()
        lock = json.loads((contract / 'lock.json').read_text()) if (contract / 'lock.json').exists() else {}
        lock.update(result, source='contract/source in this repository; ProntoView owns and publishes the contract')
        lock.pop('pinned', None)
        (contract / 'lock.json').write_text(json.dumps(lock, indent=2) + '\n')
    return result


def check(contract: Path = CONTRACT) -> list[str]:
    """What has fallen behind the source: the record's digest, the archive's bytes or the lock."""
    contract = Path(contract)
    files = source_files(contract / 'source')
    rec = json.loads((contract / 'record.json').read_text())
    lock = json.loads((contract / 'lock.json').read_text())
    problems = []
    if rec['digest'] != digest_of(files):
        problems.append('contract/source has changed since contract/record.json: run tools/contract_build.py record')
    data = pack(files, rec['version'])
    if lock.get('version') != rec['version'] or lock.get('sha256') != hashlib.sha256(data).hexdigest():
        problems.append('the archive and lock do not match contract/source: run tools/contract_build.py write')
    archive = contract / lock.get('archive', '')
    if not archive.is_file() or archive.read_bytes() != data:
        problems.append(f'{archive.name or "the archive"} is not the bytes contract/source packs to')
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('check')
    sub.add_parser('record')
    out = sub.add_parser('write')
    out.add_argument('--out', type=Path, help='Write the archive here (a release) instead of into contract/')
    args = parser.parse_args(argv)
    if args.command == 'check':
        problems = check()
        print('\n'.join(problems) or 'contract/source, record, archive and lock agree')
        return 1 if problems else 0
    print(json.dumps(record() if args.command == 'record' else write(out=args.out), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
