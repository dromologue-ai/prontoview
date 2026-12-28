"""The viewer contract, and the vocabulary declarations it defines (change 036).

ProntoView owns the contract and names one version and the digest of its archive in `contract/lock.json`. The archive
holds the authoring interface, the schema of a vocabulary declaration, the schema of an implementer's edit cases and
the conformance kit. It holds no implementer's vocabulary: an implementer declares its own at `GET /v1/vocabulary`,
and ProntoView reads every role, operation and rule from that declaration. The archive is checked against the lock,
and every file against the archive's own manifest, before anything reads it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

import pyoxigraph as ox

PACKAGED = Path(__file__).resolve().parent / 'contract'
CHECKOUT = Path(__file__).resolve().parents[2] / 'contract'
FORMAT = '2.0'
_IRI = re.compile(r'^https?://[^\s<>"{}|\\^`]+$')
_NAME = re.compile(r'^[a-z][a-z0-9-]*$')
_VERSION = re.compile(r'^\d+\.\d+\.\d+$')
_FIELDS = ('declaration', 'name', 'prefix', 'namespace', 'version', 'version_iri', 'roles', 'operations', 'records', 'shapes')
_REQUIRED = _FIELDS[:8]
_PARTS = ('records', 'vocabulary', 'taxonomy')
_ROLES = ('definition', 'hierarchy', 'provenance', 'record')


class ContractError(ValueError):
    """The pinned contract cannot be trusted."""


class DeclarationError(ValueError):
    """A vocabulary declaration that does not meet the contract's format."""


def default_folder() -> Path:
    return CHECKOUT if (CHECKOUT / 'lock.json').exists() else PACKAGED


@dataclass(frozen=True)
class Vocabulary:
    """An implementer's vocabulary, as its declaration states it: the properties that play each role a viewer reads,
    the operations its authoring service accepts, where its record files are, and its SHACL shapes."""
    name: str
    prefix: str
    namespace: str
    version: str
    version_iri: str
    definition: tuple = ()
    hierarchy: tuple = ()           # (property IRI, True when the subject is the child)
    provenance: tuple = ()
    record: tuple = ()
    operations: tuple = field(default=(), repr=False)
    records: dict | None = field(default=None, repr=False)
    shapes: str = field(default='', repr=False)

    @property
    def roles(self) -> dict:
        """The roles as the index stores them, so a change of role builds a new index."""
        return {'definition': list(self.definition), 'hierarchy': [[p, child] for p, child in self.hierarchy],
                'provenance': list(self.provenance)}

    def shapes_turtle(self) -> list[tuple[str, bytes]]:
        return [(f'{self.name}-shapes.ttl', self.shapes.encode())] if self.shapes else []

    def covers(self, text: str) -> dict:
        """Whether a record's vocabulary version is one this declaration covers: the same major version."""
        pattern = re.escape(self.version_iri).replace(re.escape(self.version), r'(\d+\.\d+\.\d+)')
        versions = sorted(set(re.findall(pattern, text)))
        if not versions:
            return {'covered': False, 'reason': f'The record names no version of the {self.name} vocabulary, so it is shown read-only.'}
        outside = [v for v in versions if v.split('.')[0] != self.version.split('.')[0]]
        if outside:
            return {'covered': False, 'reason': f'The record is written against {self.name} {", ".join(outside)}, which the '
                                                f'declared version {self.version} does not cover, so it is shown read-only.'}
        return {'covered': True, 'vocabulary': versions[-1]}

    def describe(self) -> dict:
        return {'name': self.name, 'namespace': self.namespace, 'version': self.version, 'version_iri': self.version_iri}


def _iri(value, what: str) -> str:
    if not isinstance(value, str) or not _IRI.match(value):
        raise DeclarationError(f'{what} names a property or class by its full IRI: {value!r} does not')
    return value


def _relative(value) -> str:
    path = PurePosixPath(value) if isinstance(value, str) and value and '\\' not in value else None
    if path is None or path.is_absolute() or '..' in path.parts:
        raise DeclarationError(f'A records path must stay inside the records folder: {value!r}')
    return value


def declaration(data) -> Vocabulary:
    """Read a vocabulary declaration, refusing one that does not meet the format of contract 2 (declaration.schema.json),
    with the reason in plain words."""
    if not isinstance(data, dict):
        raise DeclarationError('The declaration is not a JSON object')
    unknown = sorted(set(data) - set(_FIELDS))
    if unknown:
        raise DeclarationError('The declaration names a field the format does not have: ' + ', '.join(unknown))
    for name in _REQUIRED:
        if name not in data:
            raise DeclarationError(f'The declaration has no {name}')
    if data['declaration'] != FORMAT:
        raise DeclarationError(f'The declaration is format {data["declaration"]!r}; this viewer reads format {FORMAT}')
    if not isinstance(data['name'], str) or not _NAME.match(data['name']):
        raise DeclarationError('A vocabulary name uses lowercase letters, digits and hyphens, starting with a letter')
    if not isinstance(data['prefix'], str) or not re.match(r'^[a-z][a-z0-9]*$', data['prefix']):
        raise DeclarationError('A prefix uses lowercase letters and digits, starting with a letter')
    namespace = data['namespace']
    if not isinstance(namespace, str) or not _IRI.match(namespace) or namespace[-1] not in '#/':
        raise DeclarationError('The namespace must be an http or https IRI ending in # or /')
    version = data['version']
    if not isinstance(version, str) or not _VERSION.match(version):
        raise DeclarationError('The version must be three numbers, such as 1.0.0')
    version_iri = data['version_iri']
    if not isinstance(version_iri, str) or not _IRI.match(version_iri) or version not in version_iri:
        raise DeclarationError('The version IRI must hold the version, so a record says which version it names')
    roles = data['roles']
    if not isinstance(roles, dict) or set(roles) - set(_ROLES):
        raise DeclarationError('The roles are definition, hierarchy, provenance and record')
    definition = tuple(_iri(p, 'A definition role') for p in roles.get('definition', []))
    provenance = tuple(_iri(p, 'A provenance role') for p in roles.get('provenance', []))
    record = tuple(_iri(p, 'A record role') for p in roles.get('record', []))
    hierarchy = []
    for entry in roles.get('hierarchy', []):
        if not isinstance(entry, dict) or set(entry) != {'property', 'child'} or entry['child'] not in ('subject', 'object'):
            raise DeclarationError('A hierarchy role names a property and says whether the child is its subject or its object')
        hierarchy.append((_iri(entry['property'], 'A hierarchy role'), entry['child'] == 'subject'))
    operations, seen = [], set()
    if not isinstance(data['operations'], list):
        raise DeclarationError('The operations are a list')
    for op in data['operations']:
        if not isinstance(op, dict) or not isinstance(op.get('name'), str) or not _NAME.match(op['name']):
            raise DeclarationError('An operation name uses lowercase letters, digits and hyphens, starting with a letter')
        if op['name'] in seen:
            raise DeclarationError(f'Operation {op["name"]} is listed twice')
        seen.add(op['name'])
        for c in op.get('classes', []):
            _iri(c, f'Operation {op["name"]}')
        if op.get('part', 'records') not in _PARTS:
            raise DeclarationError(f'Operation {op["name"]} changes the records, the vocabulary or the taxonomy, not {op["part"]!r}')
        for key, kind, words in (('adds', bool, 'true or false'), ('title', str, 'text'), ('description', str, 'text')):
            if key in op and not isinstance(op[key], kind):
                raise DeclarationError(f'Operation {op["name"]} gives {key} as {words}')
        if op.get('adds') and not op.get('classes'):
            raise DeclarationError(f'Operation {op["name"]} adds a record and names no class of record')
        fields = (op.get('input') or {}).get('properties')
        if not isinstance(fields, dict):
            raise DeclarationError(f'Operation {op["name"]} has no input properties')
        for key, schema in fields.items():
            if not isinstance(schema, dict) or schema.get('type') not in ('string', 'array') or \
                    (schema['type'] == 'array' and (schema.get('items') or {}).get('type', 'string') != 'string'):
                raise DeclarationError(f'Operation {op["name"]} has an input a form cannot hold: {key}')
        # What an operation leaves out is filled in here, once, so the page and the MCP server read it alike (change 097).
        operations.append(dict(op, classes=op.get('classes') or [], title=op.get('title') or op['name'].replace('-', ' '), part=op.get('part', 'records'),
                               adds=op.get('adds', bool(op.get('classes')) and not op['name'].startswith('remove'))))
    records = data.get('records')
    if records is not None:
        if not isinstance(records, dict) or not isinstance(records.get('files'), list) or not records['files'] \
                or set(records) - {'files', 'current', 'revisions'}:
            raise DeclarationError('The records name their files, and may name the current revision and the revisions folder')
        for path in records['files'] + [records[k] for k in ('current', 'revisions') if k in records]:
            _relative(path)
    shapes = data.get('shapes', '')
    if shapes:
        try:
            ox.parse(shapes.encode(), format=ox.RdfFormat.TURTLE)
        except (SyntaxError, ValueError, AttributeError) as exc:
            raise DeclarationError(f'The shapes are not Turtle: {exc}') from None
    return Vocabulary(name=data['name'], prefix=data['prefix'], namespace=namespace, version=version, version_iri=version_iri,
                      definition=definition, hierarchy=tuple(hierarchy), provenance=provenance, record=record,
                      operations=tuple(operations), records=records, shapes=shapes or '')


def read_declaration(path: Path) -> Vocabulary:
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except ValueError as exc:
        raise DeclarationError(f'{Path(path).name} is not JSON: {exc}') from None
    return declaration(data)


def record_files(folder: Path, vocabulary: Vocabulary) -> list[Path]:
    """The record files of an implementer's records folder, as its declaration names them: from the active revision's
    folder when the declaration names a current revision and that folder exists, otherwise from the folder itself."""
    folder = Path(folder)
    if not vocabulary.records:
        raise ValueError(f'The {vocabulary.name} declaration names no record files, so a records folder cannot be read')
    base = folder
    current, revisions = vocabulary.records.get('current'), vocabulary.records.get('revisions')
    if current and revisions and (folder / current).is_file():
        try:
            revision = json.loads((folder / current).read_text()).get('revision', '')
        except (ValueError, AttributeError):
            revision = ''
        if isinstance(revision, str) and re.fullmatch(r'[0-9a-f]{64}', revision) and (folder / revisions / revision).is_dir():
            base = folder / revisions / revision
    files = [base / name for name in vocabulary.records['files'] if (base / name).is_file()]
    if not files:
        raise ValueError(f'{folder} holds none of the record files the {vocabulary.name} declaration names')
    return files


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
    def openapi(self) -> dict:
        return self.json('authoring.openapi.json')

    @property
    def expectations(self) -> dict:
        return self.json('kit/expectations.json')

    @property
    def example(self) -> Vocabulary:
        """The kit's example vocabulary, Shelf: fictional, and the declaration the kit's fixtures are read with."""
        return declaration(self.json('kit/declaration.json'))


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
