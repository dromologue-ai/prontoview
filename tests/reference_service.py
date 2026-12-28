"""A small reference implementer of the authoring interface (contract 2), for the tests (change 036).

It serves the conformance kit's example vocabulary, Shelf, for a fictional library: its declaration at
`GET /v1/vocabulary`, the library as one resource, the inputs that keep each record as it is, the inputs each operation
starts from (change 097), and operations on its records, on the library as a whole, on its classes and on its subjects.
With `starts` false it answers as an implementer of contract 2.0 does, which gives no starting inputs.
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
CLASS = re.compile(r'^[A-Z][A-Za-z0-9]*$')
OWL, SKOS = 'http://www.w3.org/2002/07/owl#', 'http://www.w3.org/2004/02/skos/core#'
PACKS = {'seaside': [{'id': 'seaside-01', 'section': 'fiction', 'label': 'The Tide Table', 'summary': 'A summer told tide by tide.', 'author': ['person-tom-hale']},
                     {'id': 'seaside-02', 'section': 'science', 'label': 'Shingle and Sand', 'summary': 'How a beach is made.', 'author': ['person-rui-costa']}]}
LIBRARY = {
    'name': 'Riverside library', 'version': '1.0.0',
    'classes': [{'id': 'Book', 'label': 'Book', 'definition': 'A work the library keeps.', 'parent': '', 'synonym': []},
                {'id': 'Section', 'label': 'Section', 'definition': 'A part of the library.', 'parent': '', 'synonym': []}],
    'subjects': [{'id': 'nature', 'label': 'Nature', 'broader': '', 'synonym': []}],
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
    lines = [f'<{BASE}> a <http://www.w3.org/2002/07/owl#Ontology> ; <http://www.w3.org/2002/07/owl#imports> <https://example.org/ns/shelf/1.0.0> ; '
             f'<{OWL}versionInfo> {_literal(library["version"])} ; <http://purl.org/dc/terms/title> {_literal(library["name"])} .']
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


def render_vocabulary(library: dict) -> str:
    lines = []
    for kind, base, given, name, above in (('Class', SHELF, library['classes'], '<http://www.w3.org/2000/01/rdf-schema#label>', '<http://www.w3.org/2000/01/rdf-schema#subClassOf>'),
                                           ('Concept', BASE + 'subject-', library['subjects'], f'<{SKOS}prefLabel>', f'<{SKOS}broader>')):
        for term in given:
            parts = [f'a <{OWL if kind == "Class" else SKOS}{kind}>', f'{name} {_literal(term["label"])}']
            parts += [f'<{SKOS}definition> {_literal(term["definition"])}'] if term.get('definition') else []
            parts += [f'{above} <{base}{term[k]}>' for k in ('parent', 'broader') if term.get(k)]
            parts += [f'<{SKOS}altLabel> {_literal(s)}' for s in term['synonym']]
            lines.append(f'<{base}{term["id"]}> ' + ' ; '.join(parts) + ' .')
    return '\n'.join(lines) + '\n'


def save_term(terms: list, values: dict, repeated: dict, new: bool, pattern, refusal: str, taken: str, above: str, unknown: str) -> list:
    ident = values.get('id', '')
    if not pattern.match(ident):
        raise Refused(refusal)
    if new and any(t['id'] == ident for t in terms):
        raise Refused(taken.format(ident))
    if values.get(above) and values[above] not in {t['id'] for t in terms}:
        raise Refused(f'{unknown}: {values[above]}')
    entry = {'id': ident, 'label': values.get('label', ident), 'definition': values.get('definition', ''), above: values.get(above, ''),
             'synonym': list(repeated.get('synonym', []))}
    return [entry if t['id'] == ident else t for t in terms] + ([] if any(t['id'] == ident for t in terms) else [entry])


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
    elif operation == 'save-library':
        if not values.get('name'):
            raise Refused('A library needs a name')
        if not re.match(r'^\d+\.\d+\.\d+$', values.get('version', '')):
            raise Refused('A version is three numbers, such as 1.0.0')
        library.update(name=values['name'], version=values['version'])
    elif operation == 'add-pack':
        if values.get('pack') not in PACKS:
            raise Refused('Choose a pack')
        held = {b['id'] for b in library['books']}
        more = [b for b in PACKS[values['pack']] if b['id'] not in held]
        if not more:
            raise Refused(f'Every book of {values["pack"]} is already in the library')
        library['books'] += copy.deepcopy(more)
    elif operation == 'save-class':
        library['classes'] = save_term(library['classes'], values, repeated, new, CLASS, 'A class is named in letters and digits, starting with a capital',
                                       'The class {} already exists', 'parent', 'Unknown class')
    elif operation == 'save-subject':
        library['subjects'] = save_term(library['subjects'], values, repeated, new, ID, 'An identifier uses lowercase letters, digits and hyphens, starting with a letter',
                                        'The identifier {} is already in use', 'broader', 'Unknown subject')
    else:
        raise KeyError(operation)
    return library


class ReferenceService:
    """The service on the loopback address, holding its records under `root`."""

    def __init__(self, root: Path, declaration: dict):
        self.root, self.declaration = Path(root), declaration
        self.token = secrets.token_urlsafe(24)
        self.starts = True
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
                if url.path.startswith('/v1/operations/') and service.starts:
                    start = service.start(url.path.removeprefix('/v1/operations/'))
                    if start:
                        return self.answer(200, start)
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
        text, vocabulary = render(self.library), render_vocabulary(self.library)
        revision = hashlib.sha256((text + vocabulary).encode()).hexdigest()
        folder = self.root / 'revisions' / revision
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'records.ttl').write_text(text)
        (folder / 'vocabulary.ttl').write_text(vocabulary)
        (self.root / 'current.json').write_text(json.dumps({'revision': revision}))
        return revision

    def choices(self, operation: str) -> dict:
        named = lambda items: [{'value': i['id'], 'label': i['label']} for i in items]  # noqa: E731
        return {'save-book': {'section': named(self.library['sections']), 'author': named(self.library['people'])},
                'add-pack': {'pack': [{'value': p, 'label': p.title()} for p in PACKS]},
                'save-class': {'parent': named(self.library['classes'])},
                'save-subject': {'broader': named(self.library['subjects'])}}.get(operation, {})

    def start(self, operation: str) -> dict | None:
        if operation not in ('save-book', 'save-section', 'save-library', 'add-pack', 'save-class', 'save-subject'):
            return None
        whole = operation in ('save-library', 'add-pack')
        values = {k: self.library[k] for k in ('name', 'version')} if operation == 'save-library' else {}
        return {'revision': self.revision, 'values': values, 'repeated': {}, 'new': not whole, 'choices': self.choices(operation)}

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
        for kind, base, terms, above, cls in (('class', SHELF, self.library['classes'], 'parent', OWL + 'Class'),
                                              ('subject', BASE + 'subject-', self.library['subjects'], 'broader', SKOS + 'Concept')):
            term = next((t for t in terms if iri == base + t['id']), None)
            if term:
                return {'kind': kind, 'id': term['id'], 'classes': [cls], 'revision': self.revision, 'operations': {'save-' + kind: {
                    'values': {k: term[k] for k in ('id', 'label', 'definition', above) if term.get(k) and not (kind == 'subject' and k == 'definition')},
                    'repeated': {'synonym': list(term['synonym'])}, 'new': False, 'choices': self.choices('save-' + kind)}}}
        return None

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
