"""A small reference implementer of the authoring interface (contract 2), for the tests (change 036).

It serves the conformance kit's example vocabulary, Shelf, for a fictional library: its declaration at
`GET /v1/vocabulary`, the library as one resource, the inputs that keep each record as it is, and three operations.
Each accepted operation writes a new revision folder and points `current.json` at it, as the declaration's `records`
says. It holds every rule of its own records, so the tests show ProntoView holding none of them.
"""
from __future__ import annotations

import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import threading
from urllib.parse import parse_qs, urlsplit

BASE = 'https://example.org/riverside#'
SHELF = 'https://example.org/ns/shelf#'
ID = re.compile(r'^[a-z][a-z0-9-]*$')
LIBRARY = {
    'people': [{'id': 'person-ada-moor', 'label': 'Ada Moor'}, {'id': 'person-tom-hale', 'label': 'Tom Hale'},
               {'id': 'person-ines-vale', 'label': 'Ines Vale'}, {'id': 'person-rui-costa', 'label': 'Rui Costa'}],
    'sections': [{'id': 'fiction', 'label': 'Fiction'}, {'id': 'history', 'label': 'History'}, {'id': 'science', 'label': 'Science'}],
    'books': [
        {'id': 'fiction-01', 'section': 'fiction', 'label': "The Lighthouse Keeper's Year", 'summary': 'A keeper records a year of storms.', 'author': ['person-ada-moor']},
        {'id': 'fiction-02', 'section': 'fiction', 'label': 'Salt and Signal', 'summary': 'Two radio operators keep a station running.', 'author': ['person-tom-hale']},
        {'id': 'history-01', 'section': 'history', 'label': 'Bridges of the Northern Canal', 'summary': 'How a canal and its bridges were built.', 'author': ['person-ines-vale']},
        {'id': 'history-02', 'section': 'history', 'label': 'A Ledger of the Corn Exchange', 'summary': 'A market town told through its accounts.', 'author': ['person-ines-vale']},
        {'id': 'science-01', 'section': 'science', 'label': 'Rivers Under the City', 'summary': 'Buried rivers and the retention of flood water.', 'author': ['person-rui-costa']},
        {'id': 'science-02', 'section': 'science', 'label': 'The Patient Orchard', 'summary': 'What an old orchard shows about time.', 'author': ['person-ada-moor', 'person-rui-costa']},
    ]}


class Refused(ValueError):
    pass


def _literal(text: str) -> str:
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def render(library: dict) -> str:
    lines = [f'<{BASE}> a <http://www.w3.org/2002/07/owl#Ontology> ; <http://www.w3.org/2002/07/owl#imports> <https://example.org/ns/shelf/1.0.0> .']
    label = '<http://www.w3.org/2000/01/rdf-schema#label>'
    for person in library['people']:
        lines.append(f'<{BASE}{person["id"]}> a <{SHELF}Person> ; {label} {_literal(person["label"])} .')
    for section in library['sections']:
        lines.append(f'<{BASE}section-{section["id"]}> a <{SHELF}Section> ; {label} {_literal(section["label"])} .')
    for book in library['books']:
        lines.append(f'<{BASE}section-{book["section"]}> <{SHELF}holds> <{BASE}{book["id"]}> .')
        lines.append(f'<{BASE}{book["id"]}> a <{SHELF}Book> ; {label} {_literal(book["label"])} ; '
                     f'<{SHELF}catalogueNote> "Fictional: written by the reference service." .')
        if book.get('summary'):
            lines.append(f'<{BASE}{book["id"]}> <{SHELF}summary> {_literal(book["summary"])} .')
        for author in book['author']:
            lines.append(f'<{BASE}{book["id"]}> <{SHELF}writtenBy> <{BASE}{author}> .')
    return '\n'.join(lines) + '\n'


def apply(library: dict, operation: str, values: dict, repeated: dict, new: bool) -> dict:
    library = copy.deepcopy(library)
    ident = values.get('id', '')
    if operation == 'save-section':
        if not ID.match(ident):
            raise Refused('An identifier uses lowercase letters, digits and hyphens, starting with a letter')
        found = next((s for s in library['sections'] if s['id'] == ident), None)
        if new and found:
            raise Refused(f'The identifier {ident} is already in use')
        entry = {'id': ident, 'label': values.get('label', ident)}
        library['sections'] = [s for s in library['sections'] if s['id'] != ident] + [entry]
    elif operation == 'save-book':
        if not ID.match(ident):
            raise Refused('An identifier uses lowercase letters, digits and hyphens, starting with a letter')
        if new and any(b['id'] == ident for b in library['books']):
            raise Refused(f'The identifier {ident} is already in use')
        if values.get('section') not in {s['id'] for s in library['sections']}:
            raise Refused(f'Unknown section: {values.get("section", "")}')
        authors = repeated.get('author', [])
        if not authors:
            raise Refused('A book needs at least one author')
        for author in authors:
            if author not in {p['id'] for p in library['people']}:
                raise Refused(f'Unknown person: {author}')
        entry = {'id': ident, 'section': values['section'], 'label': values.get('label', ident), 'summary': values.get('summary', ''),
                 'author': list(authors)}
        at = next((i for i, b in enumerate(library['books']) if b['id'] == ident), None)
        if at is None:
            library['books'].append(entry)
        else:
            library['books'][at] = entry
    elif operation == 'remove-book':
        if not any(b['id'] == ident for b in library['books']):
            raise Refused(f'Unknown book: {ident}')
        library['books'] = [b for b in library['books'] if b['id'] != ident]
    else:
        raise KeyError(operation)
    return library


class ReferenceService:
    """The service on the loopback address, holding its records under `root`."""

    def __init__(self, root: Path, declaration: dict):
        self.root, self.declaration = Path(root), declaration
        self.token = secrets.token_urlsafe(24)
        self.library = copy.deepcopy(LIBRARY)
        self.revision = self._publish()
        service = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, status, body):
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                url = urlsplit(self.path)
                if url.path == '/health':
                    return self.answer(200, {})
                if url.path == '/v1/vocabulary':
                    return self.answer(200, service.declaration)
                if url.path == '/v1/resources/library':
                    return self.answer(200, {'resource': 'library', 'revision': service.revision, 'document': service.library})
                if url.path == '/v1/records':
                    found = service.record(parse_qs(url.query).get('iri', [''])[0])
                    return self.answer(200, found) if found else self.answer(404, {'error': 'No record an operation edits has this IRI'})
                return self.answer(404, {'error': 'Not found'})

            def do_POST(self):
                if self.headers.get('Authorization') != 'Bearer ' + service.token:
                    return self.answer(403, {'error': 'The write permission is refused'})
                name = urlsplit(self.path).path.removeprefix('/v1/operations/')
                body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
                if body.get('base_revision') != service.revision:
                    return self.answer(409, {'error': 'A newer revision was published'})
                try:
                    library = apply(service.library, name, body.get('values', {}), body.get('repeated', {}), bool(body.get('new')))
                except KeyError:
                    return self.answer(404, {'error': 'Unknown operation'})
                except Refused as exc:
                    return self.answer(400, {'error': str(exc), 'refusal': str(exc)})
                service.library = library
                service.revision = service._publish()
                return self.answer(200, {'operation': name, 'revision': service.revision,
                                         'directory': str(service.root / 'revisions' / service.revision)})

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def _publish(self) -> str:
        text = render(self.library)
        revision = hashlib.sha256(text.encode()).hexdigest()
        folder = self.root / 'revisions' / revision
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'records.ttl').write_text(text)
        (self.root / 'current.json').write_text(json.dumps({'revision': revision}))
        return revision

    def record(self, iri: str) -> dict | None:
        ident = iri.removeprefix(BASE) if iri.startswith(BASE) else None
        book = next((b for b in self.library['books'] if b['id'] == ident), None)
        if book:
            return {'kind': 'book', 'id': book['id'], 'classes': [SHELF + 'Book'], 'revision': self.revision, 'operations': {
                'save-book': {'values': {k: book[k] for k in ('id', 'section', 'label', 'summary') if book.get(k)},
                              'repeated': {'author': list(book['author'])}, 'new': False},
                'remove-book': {'values': {'id': book['id']}, 'repeated': {}, 'new': False}}}
        section = next((s for s in self.library['sections'] if ident == 'section-' + s['id']), None)
        if section:
            return {'kind': 'section', 'id': section['id'], 'classes': [SHELF + 'Section'], 'revision': self.revision, 'operations': {
                'save-section': {'values': dict(section), 'repeated': {}, 'new': False}}}
        return None

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
