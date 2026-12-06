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

from . import contract as contract_module, index as index_module, views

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


class Session:
    """What one running server holds: the contract, the open sources and the authoring link."""

    def __init__(self, sources: dict[str, Path], cache: Path | None = None, authoring: Authoring | None = None,
                 pronto: dict[str, Path] | None = None, read_only: bool = False, contract=None):
        self.contract = contract or contract_module.load()
        self.cache, self.authoring, self.read_only = cache, authoring, read_only
        self.pronto = dict(pronto or {})
        self.paths = dict(sources)
        self.indexes: dict[str, index_module.Index] = {}
        self.lock = threading.Lock()
        self.token = secrets.token_urlsafe(32)
        for name in list(self.paths) + list(self.pronto):
            self.reload(name)

    def reload(self, name: str):
        path = pronto_source(self.pronto[name]) if name in self.pronto else self.paths[name]
        opened = index_module.open_source(path, self.cache, self.contract.shapes_turtle())
        # Requests still reading the old index finish against it; it is released when the last one lets go.
        with self.lock:
            self.indexes[name] = opened

    def index(self, name: str | None) -> index_module.Index:
        if not name:
            name = next(iter(self.indexes))
        if name not in self.indexes:
            raise KeyError(name)
        return self.indexes[name]

    def describe(self) -> dict:
        return {'contract': {'version': self.contract.version, 'vocabulary': self.contract.manifest['vocabulary']},
                'sources': [{'name': name, 'pronto': name in self.pronto, 'editable': self.editable(name),
                             'triples': ix.info['triples'], 'terms': ix.info['terms']} for name, ix in self.indexes.items()],
                'read_only': self.read_only}

    def answer(self, name: str, q: dict):
        """One read-only API answer, as plain data. The local server and any host of the web build call this alike.
        Raises KeyError for an unknown path, term or source and ValueError for a malformed request."""
        if name == 'session':
            return self.describe()
        ix = self.index(q.get('source'))
        number = lambda key, default: int(q.get(key, default))
        if name == 'overview':
            return views.overview(ix)
        if name == 'search':
            return views.search(ix, q.get('q', ''), number('limit', 20), q.get('kind') or None, q.get('namespace') or None)
        if name == 'roots':
            return views.roots(ix, number('offset', 0))
        if name == 'children':
            return views.children(ix, q['iri'], number('offset', 0))
        if name == 'focus':
            return views.focus(ix, q['iri'])
        if name == 'groups':
            return views.groups(ix, q['iri'], q['predicate'], q['direction'], number('start', 0),
                                int(q['end']) if 'end' in q else None, number('depth', 1))
        if name == 'term':
            return views.detail(ix, q['iri'], self.contract)
        if name == 'map':
            return views.map_view(ix, q.get('iri') or None, number('limit', 2000))
        if name == 'operations':
            return {'operations': self.contract.operations, 'editable': self.editable(q.get('source') or next(iter(self.indexes)))}
        raise KeyError(name)

    def editable(self, name: str) -> bool:
        return not self.read_only and self.authoring is not None and name in self.pronto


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
            return session.answer(name, q)

        def record(self, q: dict):
            """The record behind an IRI and the inputs Pronto says keep it as it is, for the edit forms. ProntoView
            holds no copy of Pronto's field rules: a form shows what Pronto gives and sends back what the person leaves."""
            source = q.get('source') or next(iter(session.indexes))
            if not session.editable(source):
                raise ValueError('This source is read-only here')
            iri = q.get('iri', '')
            if not iri:
                raise ValueError('Name the record by its IRI')
            status, body = session.authoring.record(iri)
            if status == 404:
                return {'found': False}
            if status != 200:
                raise ValueError(body.get('error', 'The authoring service refused the read'))
            return dict(body, found=True)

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
            if url.path != '/api/edit':
                return self.json(404, {'error': 'Not found'})
            length = int(self.headers.get('Content-Length', '0') or 0)
            if length <= 0 or length > MAX_BODY or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.json(400, {'error': 'Send one JSON edit of at most 256 KiB'})
            try:
                edit = json.loads(self.rfile.read(length))
                source = edit.get('source') or next(iter(session.indexes))
                operations = {op['name']: op for op in session.contract.operations}
                if not isinstance(edit, dict) or edit.get('operation') not in operations:
                    raise ValueError('Choose an operation from the contract\'s operation table')
                if not session.editable(source):
                    raise PermissionError('This source is read-only here')
                allowed = set(operations[edit['operation']]['input']['properties'])
                values, repeated = edit.get('values', {}), edit.get('repeated', {})
                if set(values) - allowed or set(repeated) - allowed:
                    raise ValueError('The edit names a field the operation does not take: ' + ', '.join(sorted((set(values) | set(repeated)) - allowed)))
                body = {'base_revision': str(edit.get('base_revision', '')), 'values': values, 'repeated': repeated, 'new': bool(edit.get('new'))}
            except PermissionError as exc:
                return self.json(403, {'error': str(exc)})
            except (ValueError, AttributeError, TypeError) as exc:
                return self.json(400, {'error': str(exc)})
            status, answer = session.authoring.call('/v1/operations/' + edit['operation'], body, 'POST')
            if status == 200:
                session.reload(source)
                return self.json(200, {'accepted': True, 'revision': answer.get('revision'), 'operation': answer.get('operation')})
            refusal = answer.get('refusal') or answer.get('error') or 'The authoring service refused the edit'
            return self.json(status if status in (400, 403, 404, 409) else 502, {'accepted': False, 'refusal': refusal, 'status': status})

    return ThreadingHTTPServer((host, port), Handler)
