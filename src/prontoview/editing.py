"""Editing an ontology file of your own: statements added and removed as one checked change, written back to the file,
with a history that can be undone.

A change names whole statements. A statement's subject and predicate are IRIs and its object an IRI or a literal;
statements about blank nodes are shown but not edited here, because a blank node has no name a change could give.
Every change is made against the revision it was read at, the SHA-256 of the file's bytes, so two changes cannot
overwrite each other. The file is written back in one normal form: Turtle with the file's own prefixes, statements in
the order they were read, new ones placed after the last statement about the same subject, blank nodes named in order
of first use. Comments and layout are not kept; the first change keeps a copy of the file as it was.

An implementer's records are never edited here: they go through its authoring interface (server.Authoring).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time

import pyoxigraph as ox

FORMATS = {'.ttl': ox.RdfFormat.TURTLE, '.nt': ox.RdfFormat.N_TRIPLES}
PREFIX = re.compile(rb'@prefix\s+([A-Za-z][\w.-]*)?:\s*<([^>]*)>\s*\.|PREFIX\s+([A-Za-z][\w.-]*)?:\s*<([^>]*)>', re.I)
RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
RDFS_LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'
MAX_STATEMENTS = 1000


class EditError(ValueError):
    """A change that is refused, with the reason in plain words."""


class StaleError(EditError):
    """The file changed since the revision the change was made against."""


def revision(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def editable_file(path: Path) -> bool:
    path = Path(path)
    return path.is_file() and path.suffix.lower() in FORMATS


NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$')
HEADERS = {
    'ontology': ('<{ns}> a owl:Ontology ;\n    dcterms:title {title}@en{description} .\n'),
    'vocabulary': ('<{ns}> a skos:ConceptScheme ;\n    dcterms:title {title}@en{description} .\n'),
    'taxonomy': ('<{ns}> a skos:ConceptScheme ;\n    dcterms:title {title}@en{description} .\n'),
}


def new_file(folder: Path, name: str, kind: str, title: str, namespace: str, description: str = '') -> Path:
    """Write a new, empty ontology or vocabulary: the prefixes it needs and a header naming it. Never overwrites."""
    if not NAME.match(name or ''):
        raise EditError('Name the file with letters, digits, hyphens and underscores only, such as my-ontology')
    if kind not in HEADERS:
        raise EditError('Choose ontology, taxonomy or vocabulary')
    title = ' '.join(str(title or '').split())
    if not title:
        raise EditError('Give the new file a title')
    namespace = str(namespace or '').strip()
    try:
        ox.NamedNode(namespace)
    except ValueError:
        raise EditError('Give the namespace as a full IRI, such as https://example.org/my-ontology#') from None
    if not re.match(r'^[a-z][a-z0-9+.-]*:', namespace) or not namespace.endswith(('#', '/')):
        raise EditError('Give the namespace as a full IRI ending in # or /, such as https://example.org/my-ontology#')
    path = Path(folder) / f'{name}.ttl'
    if path.exists():
        raise EditError(f'{path.name} already exists; choose another name')
    text = lambda value: json.dumps(value, ensure_ascii=False)
    words = ' '.join(str(description or '').split())
    header = HEADERS[kind].format(ns=namespace.rstrip('#/'), title=text(title),
                                  description=f' ;\n    dcterms:description {text(words)}@en' if words else '')
    body = (f'@prefix : <{namespace}> .\n@prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
            '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n@prefix skos: <http://www.w3.org/2004/02/skos/core#> .\n'
            '@prefix dcterms: <http://purl.org/dc/terms/> .\n\n' + header)
    ox.parse(body.encode(), format=ox.RdfFormat.TURTLE)  # refuse anything that would not read back
    with open(path, 'x', encoding='utf-8') as handle:
        handle.write(body)
    return path


def _term(value, role: str):
    """A statement part from its JSON form: {"iri": ...} or {"value": ..., "language"?: ..., "datatype"?: ...}."""
    if not isinstance(value, dict):
        raise EditError(f'The {role} must be an object naming an IRI or a value')
    try:
        if set(value) == {'iri'}:
            return ox.NamedNode(str(value['iri']))
        if role != 'object':
            raise EditError(f'The {role} of a statement must be an IRI')
        if not set(value) <= {'value', 'language', 'datatype'} or 'value' not in value or ('language' in value and 'datatype' in value):
            raise EditError('A value has text and either a language or a datatype, not both')
        if value.get('language'):
            return ox.Literal(str(value['value']), language=str(value['language']))
        if value.get('datatype'):
            return ox.Literal(str(value['value']), datatype=ox.NamedNode(str(value['datatype'])))
        return ox.Literal(str(value['value']))
    except (ValueError, TypeError) as exc:
        raise EditError(f'The {role} is not valid: {exc}') from None


def statement(item) -> ox.Triple:
    if not isinstance(item, dict) or set(item) != {'subject', 'predicate', 'object'}:
        raise EditError('A statement has exactly a subject, a predicate and an object')
    return ox.Triple(_term(item['subject'], 'subject'), _term(item['predicate'], 'predicate'), _term(item['object'], 'object'))


def as_json(triple: ox.Triple) -> dict:
    def part(term):
        if isinstance(term, ox.NamedNode):
            return {'iri': term.value}
        if isinstance(term, ox.BlankNode):
            return {'blank': term.value}
        out = {'value': term.value}
        if term.language:
            out['language'] = term.language
        elif term.datatype.value != 'http://www.w3.org/2001/XMLSchema#string':
            out['datatype'] = term.datatype.value
        return out
    return {'subject': part(triple.subject), 'predicate': part(triple.predicate), 'object': part(triple.object)}


def _read(path: Path) -> tuple[list[ox.Triple], dict[str, str]]:
    return read_bytes(path.read_bytes(), path)


def read_bytes(raw: bytes, path: Path) -> tuple[list[ox.Triple], dict[str, str]]:
    """The statements and prefixes of a file's bytes, read as the file at `path` would be."""
    try:
        quads = ox.parse(raw, format=FORMATS[path.suffix.lower()], base_iri=path.resolve().as_uri())
        triples = [ox.Triple(q.subject, q.predicate, q.object) for q in quads]
    except (SyntaxError, ValueError) as exc:
        raise EditError(f'{path.name} cannot be read: {exc}') from None
    prefixes = {}
    for match in PREFIX.finditer(raw):
        name = (match.group(1) or match.group(3) or b'').decode()
        prefixes[name] = (match.group(2) or match.group(4)).decode()
    # Blank nodes are named in order of first use, so saving twice gives the same bytes.
    names: dict[str, ox.BlankNode] = {}
    def stable(term):
        if isinstance(term, ox.BlankNode):
            if term.value not in names:
                names[term.value] = ox.BlankNode(f'b{len(names) + 1}')
            return names[term.value]
        return term
    return [ox.Triple(stable(t.subject), t.predicate, stable(t.object)) for t in triples], prefixes


def _write(path: Path, triples: list[ox.Triple], prefixes: dict[str, str]):
    fmt = FORMATS[path.suffix.lower()]
    data = ox.serialize(triples, format=fmt, prefixes=prefixes if fmt == ox.RdfFormat.TURTLE else None)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name + '.')
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(data)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


class EditableFile:
    """One ontology file opened for editing, with its history kept under the cache folder."""

    def __init__(self, path: Path, history: Path):
        self.path = Path(path).resolve()
        if not editable_file(self.path):
            raise EditError('Only a Turtle (.ttl) or N-Triples (.nt) file can be edited')
        key = hashlib.sha256(str(self.path).encode()).hexdigest()[:24]
        self.history = Path(history) / key
        self.lock = threading.Lock()

    def revision(self) -> str:
        return revision(self.path)

    def changes(self) -> list[dict]:
        log = self.history / 'log.jsonl'
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def apply(self, base_revision: str, add: list, remove: list, note: str = '') -> dict:
        """Apply one change, or refuse it and change nothing. Returns the new revision and what changed."""
        if not isinstance(add, list) or not isinstance(remove, list):
            raise EditError('add and remove are lists of statements')
        if not add and not remove:
            raise EditError('The change adds and removes nothing')
        if len(add) + len(remove) > MAX_STATEMENTS:
            raise EditError(f'One change holds at most {MAX_STATEMENTS} statements')
        adding, removing = [statement(s) for s in add], [statement(s) for s in remove]
        with self.lock:
            current = self.revision()
            if base_revision != current:
                raise StaleError('The file changed since you read it; read it again and repeat the change')
            triples, prefixes = _read(self.path)
            present = set(triples)
            missing = [s for s in removing if s not in present]
            if missing:
                raise EditError('Not in the file, so it cannot be removed: ' + _show(missing[0]))
            gone = set(removing)
            already = [s for s in adding if s in present and s not in gone]
            if already:
                raise EditError('Already in the file: ' + _show(already[0]))
            kept = [t for t in triples if t not in gone]
            for new in dict.fromkeys(adding):
                last = max((i for i, t in enumerate(kept) if t.subject == new.subject), default=len(kept) - 1)
                kept.insert(last + 1, new)
            self.history.mkdir(parents=True, exist_ok=True)
            original = self.history / ('original' + self.path.suffix)
            if not original.exists():
                original.write_bytes(self.path.read_bytes())
            _write(self.path, kept, prefixes)
            entry = {'number': len(self.changes()) + 1, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                     'before': current, 'after': self.revision(), 'note': str(note)[:500],
                     'add': [as_json(s) for s in adding], 'remove': [as_json(s) for s in removing]}
            with (self.history / 'log.jsonl').open('a') as log:
                log.write(json.dumps(entry) + '\n')
            return {'revision': entry['after'], 'number': entry['number'], 'added': len(adding), 'removed': len(removing)}

    def undo(self, base_revision: str) -> dict:
        """Undo the last change, when the file is still as that change left it."""
        changes = [c for c in self.changes() if not c.get('undone') and 'undoes' not in c]
        if not changes:
            raise EditError('There is no change to undo')
        last = changes[-1]
        if last['after'] != base_revision:
            raise StaleError('The file changed after the last change; undo would lose that')
        result = self.apply(base_revision, last['remove'], last['add'], note=f'Undo change {last["number"]}')
        log = self.history / 'log.jsonl'
        entries = self.changes()
        for entry in entries:
            if entry['number'] == last['number']:
                entry['undone'] = True
            if entry['number'] == result['number']:
                entry['undoes'] = last['number']
        log.write_text(''.join(json.dumps(e) + '\n' for e in entries))
        return dict(result, undid=last['number'])


def _show(triple: ox.Triple) -> str:
    return f'{triple.subject} {triple.predicate} {triple.object}'
