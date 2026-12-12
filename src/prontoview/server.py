"""The ProntoView server: a small HTTP service on the loopback address that answers the client a window at a time.

It listens on 127.0.0.1 only and needs the session's token on every API request, given once in the address the
command prints and then held in a same-site cookie. State-changing requests must also come from the server's own
origin and carry the token in a header. Edits to Pronto records are passed to Pronto's authoring interface as
operations from the contract's operation table; ProntoView writes no Pronto file itself.
"""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import secrets
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler

import pyoxigraph as ox

from . import builder, conform, contract as contract_module, editing, index as index_module, rules, views

STATIC = Path(__file__).resolve().parent / 'static'
MAX_BODY = 256 * 1024
SECURITY_HEADERS = {
    'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
                               "font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store',
    'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Resource-Policy': 'same-origin',
}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise URLError('Authoring redirects are refused')


def pronto_source(folder: Path) -> list[Path]:
    """The generated ontology of a Pronto framework folder, from its active authoring revision when there is one:
    the catalogue and the vocabulary it is written in. Pronto generates both; ProntoView only reads them."""
    folder = Path(folder)
    ontology = folder / 'framework/ontology'
    pointer = folder / 'runtime/authoring/current.json'
    if pointer.exists():
        revision = json.loads(pointer.read_text()).get('revision', '')
        active = folder / 'runtime/authoring/revisions' / revision / 'framework/ontology'
        if len(revision) == 64 and active.is_dir():
            ontology = active
    files = [ontology / name for name in ('catalogue.ttl', 'pronto.ttl') if (ontology / name).is_file()]
    if not files:
        raise ValueError(f'{folder} holds no generated Pronto ontology (framework/ontology/catalogue.ttl)')
    return files


class Authoring:
    """Pronto's authoring interface, reached over HTTP with the person's own token from the environment."""

    def __init__(self, endpoint: str, token_env: str = 'PRONTO_AUTHOR_TOKEN'):
        url = urlsplit(endpoint)
        if url.scheme not in ('http', 'https') or url.username or url.password or url.query or url.fragment:
            raise ValueError('Give the authoring service as an http or https address without credentials')
        if url.scheme == 'http' and url.hostname not in ('127.0.0.1', 'localhost', '::1'):
            raise ValueError('Use https for an authoring service that is not on this machine')
        self.endpoint, self.token_env = endpoint.rstrip('/'), token_env

    def call(self, path: str, body=None, method='GET'):
        token = os.environ.get(self.token_env, '')
        headers = {'Content-Type': 'application/json', 'X-Pronto-Agent': 'prontoview'}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        request = Request(self.endpoint + path, method=method, headers=headers,
                          data=None if body is None else json.dumps(body).encode())
        try:
            with build_opener(_NoRedirect).open(request, timeout=60) as response:
                return response.status, json.load(response)
        except HTTPError as exc:
            try:
                return exc.code, json.loads(exc.read(65536) or b'{}')
            except ValueError:
                return exc.code, {'error': 'The authoring service gave an unreadable answer'}
        except (URLError, OSError) as exc:
            return 503, {'error': f'The authoring service cannot be reached: {exc}'}


    def record(self, iri: str):
        """The record an IRI names, with the inputs that keep it as it is (Pronto contract 1.2.0, V2-10)."""
        return self.call('/v1/records?iri=' + quote(iri, safe=''))

    def check_pack(self, manifest: str, content: str | None):
        """Whether a pack loads, and if not why, in Pronto's words (Pronto contract 1.2.0, V2-11)."""
        return self.call('/v1/packs/check', {'manifest': manifest, 'content': content}, 'POST')


def clean_frame(frame: dict | None) -> dict | None:
    """The host's description of its own site, kept to plain text: a brand, a product, the brand's link, the site's
    sections and the pages of the section the viewer sits in. Each link is a label, an address and whether it is the
    current one. From change 025 the host may also give its menu as labelled groups of links, one of them marked as the
    paid route, the section's name, and a logo: an image path on its own site, which the page shows only when it starts
    with a single "/". Anything else is dropped, and the page makes links only of relative or http(s) addresses."""
    if not frame or not frame.get('brand'):
        return None

    def links(items) -> list[dict]:
        kept = []
        for item in list(items or [])[:12]:
            if isinstance(item, dict) and item.get('href') and item.get('label'):
                kept.append({'href': str(item['href'])[:500], 'label': str(item['label'])[:80], 'current': bool(item.get('current')),
                             **({'paid': True} if item.get('paid') else {})})
        return kept

    def groups(items) -> list[dict]:
        return [{'label': str(g.get('label') or '')[:80], 'links': links(g.get('links'))}
                for g in list(items or [])[:6] if isinstance(g, dict) and links(g.get('links'))]

    made = {'brand': str(frame['brand'])[:80], 'nav': links(frame.get('nav')), 'section': links(frame.get('section'))}
    if groups(frame.get('groups')):
        made['groups'] = groups(frame.get('groups'))
    logo = str(frame.get('logo') or '')
    if logo.startswith('/') and not logo.startswith('//'):
        made['logo'] = logo[:300]
    for key in ('product', 'href', 'section_label'):
        if frame.get(key):
            made[key] = str(frame[key])[:500]
    return made


class Session:
    """What one running server holds: the contract, the open sources and the authoring link."""

    def __init__(self, sources: dict[str, Path], cache: Path | None = None, authoring: Authoring | None = None,
                 pronto: dict[str, Path] | None = None, read_only: bool = False, contract=None, edit: bool = False,
                 about: dict[str, dict] | None = None, workspace: Path | None = None, home: dict | None = None,
                 frame: dict | None = None):
        self.contract = contract or contract_module.load()
        self.cache, self.authoring, self.read_only = cache, authoring, read_only
        self.pronto = dict(pronto or {})
        self.paths = dict(sources)
        # What the host or the command line says about a source: title, description and kind (ontology, taxonomy,
        # vocabulary or data), and for data, the source that is its ontology: the data is mapped onto that ontology.
        self.about = {name: {k: v for k, v in dict(given).items() if k in ('title', 'description', 'kind', 'ontology') and v}
                      for name, given in (about or {}).items()}
        for name, given in self.about.items():
            if 'ontology' in given and given['ontology'] not in self.paths and given['ontology'] not in (pronto or {}):
                raise ValueError(f'{name} is mapped onto {given["ontology"]}, which is not one of the sources')
            if 'ontology' in given:
                given['kind'] = 'data'
        # A link back to the site that hosts the page, such as {'href': '../', 'label': 'Back to Pronto'}.
        self.home = {'href': str(home['href']), 'label': str(home.get('label') or 'Back to the site')} if home and home.get('href') else None
        # How the host draws its own site round the page: its brand, product, sections and the section's pages.
        self.frame = clean_frame(frame)
        # A folder where the page and the MCP server may make new ontology and vocabulary files: only when editing.
        self.workspace = Path(workspace).resolve() if workspace and edit and not read_only else None
        if self.workspace:
            self.workspace.mkdir(parents=True, exist_ok=True)
            for path in sorted(self.workspace.glob('*.ttl')):
                self.paths.setdefault(path.stem, path)
        # Files of the person's own opened for editing: only with --edit, only Turtle or N-Triples files, never read-only.
        self.history = Path(cache or index_module.default_cache()) / 'edits'
        self.files = {name: editing.EditableFile(path, self.history) for name, path in self.paths.items()
                      if edit and not read_only and editing.editable_file(path)}
        self.indexes: dict[str, index_module.Index] = {}
        self.lock = threading.Lock()
        self.token = secrets.token_urlsafe(32)
        for name in list(self.paths) + list(self.pronto):
            self.reload(name)

    def map(self, name: str, ontology: str) -> dict:
        """Map the data source `name` onto the ontology source `ontology`, or take a mapping away when it is empty."""
        if name not in self.indexes:
            raise KeyError(name)
        if ontology and (ontology not in self.indexes or ontology == name):
            raise ValueError('Map the data onto another open source')
        if ontology and self.about.get(ontology, {}).get('ontology'):
            raise ValueError(f'{ontology} is itself data mapped onto an ontology')
        given = self.about.setdefault(name, {})
        if ontology:
            given.update(ontology=ontology, kind='data')
        else:
            given.pop('ontology', None); given.pop('kind', None)
        self.reload(name)
        return next(s for s in self.describe()['sources'] if s['name'] == name)

    def location(self, name: str):
        return pronto_source(self.pronto[name]) if name in self.pronto else self.paths[name]

    def reload(self, name: str, dependents: bool = True):
        ontology = self.about.get(name, {}).get('ontology')
        opened = index_module.open_source(self.location(name), self.cache, self.contract.shapes_turtle(),
                                          ontology=self.location(ontology) if ontology else None)
        # Requests still reading the old index finish against it; it is released when the last one lets go.
        with self.lock:
            self.indexes[name] = opened
        if dependents:      # data mapped onto this source is opened again with it
            for other, given in list(self.about.items()):
                if given.get('ontology') == name and other in self.indexes:
                    self.reload(other, dependents=False)

    def index(self, name: str | None) -> index_module.Index:
        if not name:
            name = next(iter(self.indexes), None)
        if name not in self.indexes:
            raise KeyError(name)
        return self.indexes[name]

    def describe(self) -> dict:
        sources = []
        for name, ix in list(self.indexes.items()):
            read = views.about(ix)
            given = self.about.get(name, {})
            sources.append({'name': name, 'pronto': name in self.pronto, 'editable': self.editable(name),
                            'file_editable': name in self.files, 'triples': ix.info['triples'], 'terms': ix.info['terms'],
                            'title': given.get('title') or read['title'] or name,
                            'description': given.get('description') or read['description'], 'header': read['header'],
                            'kind': given.get('kind') if given.get('kind') in ('ontology', 'vocabulary', 'taxonomy', 'data') else read['kind'],
                            'ontology': given.get('ontology'), 'layers': ix.info.get('layers')})
        return {'contract': {'version': self.contract.version, 'vocabulary': self.contract.manifest['vocabulary']},
                'sources': sources, 'read_only': self.read_only, 'home': self.home, 'workspace': self.workspace is not None,
                'frame': self.frame}

    def create(self, name: str, kind: str, title: str, namespace: str, description: str = '') -> dict:
        """A new, empty ontology or vocabulary file in the workspace, opened for editing at once."""
        if self.workspace is None:
            raise editing.EditError('New files can be made only when ProntoView is started with --workspace')
        path = editing.new_file(self.workspace, name, kind, title, namespace, description)
        self.paths[path.stem] = path
        self.files[path.stem] = editing.EditableFile(path, self.history)
        self.reload(path.stem)
        return {'source': path.stem, 'path': str(path), 'revision': editing.revision(path)}

    def answer(self, name: str, q: dict):
        """One read-only API answer, as plain data. The local server and any host of the web build call this alike.
        Raises KeyError for an unknown path, term or source and ValueError for a malformed request."""
        if name == 'session':
            return self.describe()
        if name == 'kit':
            return builder.kit()
        ix = self.index(q.get('source'))
        number = lambda key, default: int(q.get(key, default))
        if name == 'overview':
            return views.overview(ix)
        layer = q.get('layer') or None
        if name == 'search' and q.get('check'):
            return conform.summary(ix, self.shape_store())
        if name == 'search' and q.get('table'):
            return views.table(ix, q.get('q', ''), number('offset', 0), number('limit', 50), layer, q.get('class') or None)
        if name == 'search':
            return views.search(ix, q.get('q', ''), number('limit', 20), q.get('kind') or None, q.get('namespace') or None, layer)
        if name == 'roots':
            return views.roots(ix, number('offset', 0), layer=layer)
        if name == 'children':
            return views.children(ix, q['iri'], number('offset', 0))
        if name == 'focus':
            return views.focus(ix, q['iri'])
        if name == 'groups':
            return views.groups(ix, q['iri'], q['predicate'], q['direction'], number('start', 0),
                                int(q['end']) if 'end' in q else None, number('depth', 1))
        if name == 'term':
            return views.detail(ix, q['iri'], self.contract, self.shape_store())
        if name == 'map':
            return views.map_view(ix, q.get('iri') or None, number('limit', 2000), layer)
        if name == 'review':
            return {'proposals': builder.proposals(ix.store)}
        if name == 'operations':
            return {'operations': self.contract.operations, 'editable': self.editable(q.get('source') or next(iter(self.indexes), ''))}
        raise KeyError(name)

    def shape_store(self):
        """The contract's own shapes, read once, so a Pronto record's rules can be shown beside its source's own."""
        if getattr(self, '_shapes', None) is None:
            store = ox.Store()
            for _, data in self.contract.shapes_turtle():
                store.load(data, ox.RdfFormat.TURTLE)
            # The archetypes' usual rules, so a shape that names one with sh:node is checked here as the skill checks it.
            store.load((builder.home() / 'kit' / 'archetype-shapes.ttl').read_bytes(), ox.RdfFormat.TURTLE)
            self._shapes = store
        return self._shapes

    def editable(self, name: str) -> bool:
        return not self.read_only and self.authoring is not None and name in self.pronto

    def source_name(self, name: str | None) -> str:
        name = name or next(iter(self.indexes), None)
        if name not in self.indexes:
            raise KeyError(name)
        return name

    # Edits to a file of the person's own. The page and the MCP server both call these, so neither is the only way.
    def file(self, name: str | None) -> 'editing.EditableFile':
        name = self.source_name(name)
        if name not in self.files:
            raise editing.EditError('This source is not open for editing; start ProntoView with --edit and a .ttl or .nt file')
        return self.files[name]

    def changes(self, name: str | None) -> dict:
        source = self.file(name)
        return {'source': self.source_name(name), 'revision': source.revision(), 'changes': source.changes()}

    def change(self, name: str | None, base_revision: str, add: list, remove: list, note: str = '') -> dict:
        result = self.file(name).apply(base_revision, add, remove, note)
        self.reload(self.source_name(name))
        return result

    def undo(self, name: str | None, base_revision: str) -> dict:
        result = self.file(name).undo(base_revision)
        self.reload(self.source_name(name))
        return result

    def rule(self, name: str | None, base_revision: str, iri: str, path: str, label: str = '', required: bool = False,
             single: bool = False, kind: str = 'any', of_class: str = '', values: list[str] = (), pattern: str = '',
             message: str = '') -> dict:
        """Define one rule on a class (or on a shape) of a file of the person's own, as the page's Add a rule form does:
        a named property shape on the class's shape, made with the same names the page makes, so nothing is a blank node."""
        ix = self.index(name)
        term = views.detail(ix, iri)
        made = rules.rule_statements(term, self.namespace(name), path, label, required, single, kind, of_class, list(values), pattern, message)
        return self.change(name, base_revision, made, [], f'Add a rule to {term["label"]}')

    def thing(self, name: str | None, base_revision: str, local: str, label: str, definition: str, archetype: str) -> dict:
        """Add a class that follows an archetype, with its usual rules attached as warnings, as the page's builder does."""
        made = builder.thing_statements(self.namespace(name), local, label, definition, archetype)
        return self.change(name, base_revision, made, [], f'Add {label or local}, a {archetype.rsplit("#", 1)[-1]}')

    def open_wizard(self, files: dict) -> list[str]:
        """Open (or read again) the files a wizard has written, and map its records onto its ontology."""
        names = []
        for kind in ('ontology', 'records'):
            path = files.get(kind)
            if path is None:
                continue
            name = Path(path).stem
            self.paths[name] = Path(path)
            if self.workspace is not None and editing.editable_file(Path(path)):
                self.files[name] = editing.EditableFile(Path(path), self.history)
            self.reload(name)
            names.append(name)
        if len(names) == 2:
            self.map(names[1], names[0])
        return names

    def validate(self, names: list[str]) -> dict:
        """Every check of the stored standards on the files of the named sources, checked together."""
        chosen = [self.source_name(n) for n in names] if names else [n for n in self.indexes if n in self.paths]
        files = [self.paths[n] for n in chosen if n in self.paths]
        return builder.validate([f for f in files if Path(f).suffix in ('.ttl', '.nt', '.rdf', '.owl', '.jsonld')],
                                os.environ.get('ONTOLOGY_CHECK_ROBOT'))

    def decide(self, name: str | None, base_revision: str, iri: str, decision: str) -> dict:
        """Accept a proposal (its review marks go, the term stays) or reject it (the term goes)."""
        add, remove = builder.decision_statements(self.index(name).store, iri, decision)
        return self.change(name, base_revision, add, remove, f'{decision.capitalize()} {iri}')

    def namespace(self, name: str | None) -> str:
        """The namespace new terms take: the source header's, or the one most of its terms share, as the page chooses it."""
        overview = views.overview(self.index(name))
        header = overview.get('header') or ''
        if header:
            return header if header[-1] in '#/' else header + '#'
        return overview['namespaces'][0][0] if overview['namespaces'] else 'https://example.org/terms#'

    def operate(self, name: str | None, operation: str, values: dict, repeated: dict, new: bool, base_revision: str) -> tuple[int, dict]:
        """One operation of Pronto's operation table on a Pronto source, through Pronto's authoring interface.
        Returns (status, answer): accepted with the new revision, or refused in Pronto's words."""
        source = self.source_name(name)
        operations = {op['name']: op for op in self.contract.operations}
        if operation not in operations:
            raise ValueError('Choose an operation from the contract\'s operation table')
        if not self.editable(source):
            raise PermissionError('This source is read-only here')
        if not isinstance(values, dict) or not isinstance(repeated, dict):
            raise ValueError('values is an object of text and repeated an object of lists of text')
        allowed = set(operations[operation]['input']['properties'])
        if set(values) - allowed or set(repeated) - allowed:
            raise ValueError('The edit names a field the operation does not take: ' + ', '.join(sorted((set(values) | set(repeated)) - allowed)))
        body = {'base_revision': str(base_revision or ''), 'values': values, 'repeated': repeated, 'new': bool(new)}
        status, answer = self.authoring.call('/v1/operations/' + operation, body, 'POST')
        if status == 200:
            self.reload(source)
            return 200, {'accepted': True, 'revision': answer.get('revision'), 'operation': answer.get('operation')}
        refusal = answer.get('refusal') or answer.get('error') or 'The authoring service refused the edit'
        return (status if status in (400, 403, 404, 409) else 502), {'accepted': False, 'refusal': refusal, 'status': status}

    def record(self, name: str | None, iri: str) -> dict:
        """The record behind an IRI in a Pronto source, with the inputs Pronto says keep it as it is."""
        source = self.source_name(name)
        if not self.editable(source):
            raise ValueError('This source is read-only here')
        if not iri:
            raise ValueError('Name the record by its IRI')
        status, body = self.authoring.record(iri)
        if status == 404:
            return {'found': False}
        if status != 200:
            raise ValueError(body.get('error', 'The authoring service refused the read'))
        return dict(body, found=True)


def make_server(session: Session, host: str = '127.0.0.1', port: int = 0) -> ThreadingHTTPServer:
    if host not in ('127.0.0.1', 'localhost', '::1'):
        raise ValueError('ProntoView listens on the loopback address only')

    class Handler(BaseHTTPRequestHandler):
        server_version = 'ProntoView'
        sys_version = ''

        def log_message(self, *args):
            pass

        def send(self, status: int, body: bytes, kind: str, extra: dict | None = None):
            self.send_response(status)
            for key, value in {**SECURITY_HEADERS, 'Content-Type': kind, 'Content-Length': str(len(body)), **(extra or {})}.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)

        def json(self, status: int, value, extra=None):
            self.send(status, json.dumps(value, ensure_ascii=False, allow_nan=False).encode(), 'application/json; charset=utf-8', extra)

        def origin_ok(self) -> bool:
            host_header = self.headers.get('Host', '')
            allowed = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}', f'[::1]:{self.server.server_port}'}
            if host_header not in allowed:
                return False
            origin = self.headers.get('Origin')
            return origin is None or origin == 'http://' + host_header

        def authorised(self) -> bool:
            cookies = {}
            for part in self.headers.get('Cookie', '').split(';'):
                if '=' in part:
                    key, value = part.strip().split('=', 1)
                    cookies[key] = value
            given = self.headers.get('X-ProntoView-Token') or cookies.get('prontoview', '')
            return secrets.compare_digest(given.encode(), session.token.encode())

        def do_HEAD(self):
            self.do_GET()

        def do_GET(self):
            url = urlsplit(self.path)
            query = {k: v[-1] for k, v in parse_qs(url.query).items()}
            if not self.origin_ok():
                return self.json(403, {'error': 'ProntoView answers only its own address'})
            if url.path == '/health':
                return self.json(200, {'ready': True})
            if url.path in ('/', '/index.html'):
                if 'token' in query:
                    if not secrets.compare_digest(query['token'].encode(), session.token.encode()):
                        return self.json(403, {'error': 'This address carries the wrong session token'})
                    return self.send(303, b'', 'text/plain', {'Location': '/', 'Set-Cookie':
                                     f'prontoview={session.token}; HttpOnly; SameSite=Strict; Path=/'})
                if not self.authorised():
                    return self.send(403, b'Open ProntoView with the address it printed when it started.', 'text/plain; charset=utf-8')
                page = (STATIC / 'index.html').read_text().replace('{{token}}', session.token)
                return self.send(200, page.encode(), 'text/html; charset=utf-8')
            if url.path.startswith('/static/'):
                return self.static(url.path.removeprefix('/static/'))
            if not url.path.startswith('/api/'):
                return self.json(404, {'error': 'Not found'})
            if not self.authorised():
                return self.json(403, {'error': 'The session token is missing or wrong'})
            started = time.perf_counter()
            try:
                result = self.api(url.path.removeprefix('/api/'), query)
            except KeyError:
                return self.json(404, {'error': 'There is no such term or source'})
            except ValueError as exc:
                return self.json(400, {'error': str(exc)})
            self.json(200, result, {'Server-Timing': f'app;dur={(time.perf_counter() - started) * 1000:.1f}'})

        def api(self, name: str, q: dict):
            if name == 'record':
                return self.record(q)
            if name == 'changes':
                return session.changes(q.get('source'))
            return session.answer(name, q)

        def record(self, q: dict):
            return session.record(q.get('source'), q.get('iri', ''))

        def static(self, name: str):
            path = (STATIC / name).resolve()
            if STATIC.resolve() not in path.parents or not path.is_file():
                return self.json(404, {'error': 'Not found'})
            kind = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
            if kind.startswith('text/') or kind in ('application/javascript',):
                kind += '; charset=utf-8'
            self.send(200, path.read_bytes(), kind)

        def do_POST(self):
            url = urlsplit(self.path)
            if not self.origin_ok() or self.headers.get('Origin') is None:
                return self.json(403, {'error': 'Changes must come from ProntoView\'s own page'})
            if not secrets.compare_digest(self.headers.get('X-ProntoView-Token', '').encode(), session.token.encode()):
                return self.json(403, {'error': 'The session token is missing or wrong'})
            if url.path not in ('/api/edit', '/api/change', '/api/undo', '/api/new'):
                return self.json(404, {'error': 'Not found'})
            length = int(self.headers.get('Content-Length', '0') or 0)
            if length <= 0 or length > MAX_BODY or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.json(400, {'error': 'Send one JSON edit of at most 256 KiB'})
            try:
                edit = json.loads(self.rfile.read(length))
                if not isinstance(edit, dict):
                    raise ValueError('Send one JSON object')
                if url.path == '/api/change':
                    return self.json(200, dict(session.change(edit.get('source'), str(edit.get('base_revision', '')),
                                                              edit.get('add', []), edit.get('remove', []), str(edit.get('note', ''))), accepted=True))
                if url.path == '/api/new':
                    return self.json(200, dict(session.create(str(edit.get('name', '')), str(edit.get('kind', '')), str(edit.get('title', '')),
                                                              str(edit.get('namespace', '')), str(edit.get('description', ''))), accepted=True))
                if url.path == '/api/undo':
                    return self.json(200, dict(session.undo(edit.get('source'), str(edit.get('base_revision', ''))), accepted=True))
                status, answer = session.operate(edit.get('source'), edit.get('operation'), edit.get('values', {}),
                                                 edit.get('repeated', {}), edit.get('new'), edit.get('base_revision', ''))
                return self.json(status, answer)
            except editing.StaleError as exc:
                return self.json(409, {'accepted': False, 'refusal': str(exc)})
            except editing.EditError as exc:
                return self.json(400, {'accepted': False, 'refusal': str(exc)})
            except PermissionError as exc:
                return self.json(403, {'error': str(exc)})
            except KeyError:
                return self.json(404, {'error': 'There is no such source'})
            except (ValueError, AttributeError, TypeError) as exc:
                return self.json(400, {'error': str(exc)})

    return ThreadingHTTPServer((host, port), Handler)
