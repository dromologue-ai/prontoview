"""The pinned Pronto viewer contract.

ProntoView names one contract version and the digest of its archive in `contract/lock.json`. Everything it knows
about Pronto's records (the operation table, the authoring interface, the vocabulary, the shapes and the conformance
kit) is read from that archive, never written here by hand. The archive is checked against the lock and every file
against the archive's own manifest before anything reads it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import tarfile

PACKAGED = Path(__file__).resolve().parent / 'contract'
CHECKOUT = Path(__file__).resolve().parents[2] / 'contract'


class ContractError(ValueError):
    """The pinned contract cannot be trusted."""


def default_folder() -> Path:
    return CHECKOUT if (CHECKOUT / 'lock.json').exists() else PACKAGED


@dataclass(frozen=True)
class Contract:
    version: str
    files: dict = field(repr=False)

    def json(self, name: str):
        return json.loads(self.files[name])

    def text(self, name: str) -> str:
        return self.files[name].decode()

    @property
    def manifest(self) -> dict:
        return self.json('manifest.json')

    @property
    def operations(self) -> list[dict]:
        return self.json('operations.json')['operations']

    @property
    def openapi(self) -> dict:
        return self.json('authoring.openapi.json')

    @property
    def expectations(self) -> dict:
        return self.json('kit/expectations.json')

    @property
    def namespace(self) -> str:
        return self.json('vocabulary/schema.json').get('namespace', 'https://dromologue.ai/ns/pronto#')

    def shapes_turtle(self) -> list[tuple[str, bytes]]:
        return [(name, data) for name, data in sorted(self.files.items())
                if name == 'vocabulary/shapes.ttl' or (name.startswith('vocabulary/shapes/') and name.endswith('.ttl'))]

    def covers(self, text: str) -> dict:
        """Whether a record's vocabulary is one this contract covers (Pronto spec 023 V2-04)."""
        vocabulary = self.manifest['vocabulary']
        own = vocabulary['version']
        pattern = re.escape(vocabulary['version_iri']).replace(re.escape(own), r'(\d+\.\d+\.\d+)')
        versions = sorted(set(re.findall(pattern, text)))
        if not versions:
            return {'covered': False, 'reason': 'The record names no Pronto vocabulary version, so it is shown read-only.'}
        outside = [v for v in versions if v.split('.')[0] != own.split('.')[0]]
        if outside:
            return {'covered': False, 'reason': f'The record is written against Pronto vocabulary {", ".join(outside)}, which '
                                                f'contract {self.version} (vocabulary {own}) does not cover, so it is shown read-only.'}
        return {'covered': True, 'vocabulary': versions[-1]}


def load(folder: Path | None = None) -> Contract:
    folder = Path(folder) if folder else default_folder()
    return _load(str(folder.resolve()))


@lru_cache(maxsize=4)
def _load(folder: str) -> Contract:
    lock = json.loads((Path(folder) / 'lock.json').read_text())
    raw = (Path(folder) / lock['archive']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != lock['sha256']:
        raise ContractError(f'The contract archive does not match the digest in the lock ({lock["archive"]})')
    files = {}
    import io
    try:
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
            for member in archive.getmembers():
                if not member.isfile() or member.name.startswith('/') or '..' in Path(member.name).parts:
                    raise ContractError(f'The contract archive holds an unsafe entry: {member.name}')
                files[member.name] = archive.extractfile(member).read()
    except tarfile.TarError as exc:
        raise ContractError('The contract archive cannot be read') from exc
    manifest = json.loads(files.get('manifest.json', b'{}'))
    listed = manifest.get('files', {})
    for name in sorted(set(files) - {'manifest.json'} | set(listed)):
        if name not in files or hashlib.sha256(files[name]).hexdigest() != listed.get(name):
            raise ContractError(f'{name} does not match the contract manifest')
    if manifest.get('contract_version') != lock['version']:
        raise ContractError('The contract manifest names a different version from the lock')
    return Contract(version=lock['version'], files=files)
