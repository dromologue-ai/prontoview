"""A graph kept in a database, read and saved over the W3C's SPARQL 1.1 (spec 017 GF-17 to GF-19).

Whoever runs ProntoView names the database when starting it; nothing a source says can. Any database that answers the
SPARQL 1.1 Protocol will do, and nothing here names a product. The graph is read into a copy in ProntoView's cache, which
is edited as any file is, with its history and undo. The database is told of a change only when the person saves, and
then of the statements added and removed and never of the graph as a whole, so whatever the copy did not hold stays."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import pyoxigraph as ox

from . import editing, handover

TOKEN_ENV, USER_ENV, PASSWORD_ENV = 'PRONTOVIEW_DATABASE_TOKEN', 'PRONTOVIEW_DATABASE_USER', 'PRONTOVIEW_DATABASE_PASSWORD'
MAX_GRAPH = 512 * 1024 * 1024
MAX_WORDS = 300             # how much of what a database says about a failure is shown
READS = {'application/n-triples': ox.RdfFormat.N_TRIPLES, 'text/plain': ox.RdfFormat.N_TRIPLES, 'text/turtle': ox.RdfFormat.TURTLE,
         'application/x-turtle': ox.RdfFormat.TURTLE, 'application/rdf+xml': ox.RdfFormat.RDF_XML}


class DatabaseError(editing.EditError):
    """What a database refused or could not do, in words for the person."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise URLError('it sent ProntoView to another address, which is not followed')


def _address(given: str, what: str) -> str:
    url = urlsplit(str(given or ''))
    if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError(f'Give {what} as an http or https address with no user name, password or question mark in it')
    if url.scheme == 'http' and url.hostname not in ('127.0.0.1', 'localhost', '::1'):
        raise ValueError('Use https for a database that is not on this machine')
    return str(given)


class Database:
    """One graph of one database: where it is asked, where it is changed, and the graph's address (none for the graph the
    database gives no name). The sign-in is read from the environment at each call and is never kept or shown."""

    def __init__(self, query: str, update: str = '', graph: str = ''):
        self.query = _address(query, 'the database')
        self.update = _address(update, 'the address for changes') if update else self.query
        try:
            self.graph = ox.NamedNode(graph).value if graph else ''
        except ValueError:
            raise ValueError('Give the graph by its full address, such as https://example.org/graphs/fleet') from None

    @property
    def origins(self) -> set[tuple]:
        return {(u.scheme, u.hostname, u.port) for u in (urlsplit(self.query), urlsplit(self.update))}

    @staticmethod
    def signed_in() -> bool:
        return bool(os.environ.get(TOKEN_ENV) or os.environ.get(USER_ENV))

    def _call(self, address: str, field: str, text: str, accept: str) -> tuple[bytes, str]:
        headers = {'Content-Type': 'application/x-www-form-urlencoded; charset=utf-8', 'Accept': accept}
        token, user = os.environ.get(TOKEN_ENV), os.environ.get(USER_ENV)
        if token:
            headers['Authorization'] = 'Bearer ' + token
        elif user:
            headers['Authorization'] = 'Basic ' + base64.b64encode(f'{user}:{os.environ.get(PASSWORD_ENV, "")}'.encode()).decode()
        request = Request(address, data=urlencode({field: text}).encode(), method='POST', headers=headers)
        try:
            with build_opener(_NoRedirect).open(request, timeout=120) as response:
                body = response.read(MAX_GRAPH + 1)
                kind = response.headers.get('Content-Type', '').split(';')[0].strip().lower()
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise DatabaseError(f'The database refused: sign in with {TOKEN_ENV}, or {USER_ENV} and {PASSWORD_ENV}, as someone who may do this') from None
            said = ' '.join(exc.read(4096).decode('utf-8', 'replace').split())[:MAX_WORDS]
            raise DatabaseError(f'The database answered {exc.code}' + (f': {said}' if said else ' and said nothing')) from None
        except (URLError, OSError) as exc:
            raise DatabaseError(f'The database cannot be reached: {getattr(exc, "reason", exc)}') from None
        if len(body) > MAX_GRAPH:
            raise DatabaseError(f'The graph is larger than the {MAX_GRAPH // 1024 // 1024} MB ProntoView reads from a database')
        return body, kind

    def read(self) -> bytes:
        """The graph as N-Triples, one statement to a line in order. One that comes back short is refused, since some
        databases stop at a limit without saying so."""
        where = f'GRAPH <{self.graph}> {{ ?s ?p ?o }}' if self.graph else '?s ?p ?o'
        body, kind = self._call(self.query, 'query', f'CONSTRUCT {{ ?s ?p ?o }} WHERE {{ {where} }}',
                                'application/n-triples, text/turtle;q=0.9, application/rdf+xml;q=0.5')
        if kind not in READS:
            raise DatabaseError(f'The database gave the graph as {kind or "something with no name"}, which is not RDF ProntoView reads')
        try:
            triples = {q.triple for q in ox.parse(body, format=READS[kind], base_iri=self.query)}
        except (SyntaxError, ValueError) as exc:
            raise DatabaseError(f'What the database gave cannot be read: {str(exc)[:MAX_WORDS]}') from None
        told, _ = self._call(self.query, 'query', f'SELECT (COUNT(*) AS ?n) WHERE {{ {where} }}', 'application/sparql-results+json')
        try:
            count = int(json.loads(told)['results']['bindings'][0]['n']['value'])
        except (ValueError, KeyError, IndexError, TypeError):
            raise DatabaseError('The database did not say how many statements the graph holds') from None
        if count != len(triples):
            raise DatabaseError(f'The database gave {len(triples):,} of the {count:,} statements it holds. It may limit how much it gives, '
                                'or the graph may have changed meanwhile')
        lines = sorted(ox.serialize([t], format=ox.RdfFormat.N_TRIPLES) for t in triples)
        return b''.join(lines)

    def change(self, add: list[ox.Quad], remove: list[ox.Quad]) -> None:
        self._call(self.update, 'update', handover.guarded(add, remove, self.graph), '*/*')

    def describe(self) -> dict:
        return {'address': self.query, 'graph': self.graph or None}


class Copies:
    """The graphs opened from databases, each a copy in the cache that only this person can read."""

    def __init__(self, databases: dict[str, Database], folder: Path, history: Path):
        self.databases, self.folder, self.history = dict(databases), Path(folder), Path(history)
        self.lock = threading.Lock()
        if Database.signed_in() and len(set().union(*(d.origins for d in databases.values()))) > 1:
            raise ValueError('One sign-in would go to more than one database: open graphs from one address at a time')

    def path(self, name: str) -> Path:
        d = self.databases[name]
        return self.folder / hashlib.sha256('\n'.join((d.query, d.update, d.graph)).encode()).hexdigest()[:24] / 'graph.nt'

    def _file(self, name: str) -> editing.EditableFile:
        return editing.EditableFile(self.path(name), self.history)

    def unsaved(self, name: str) -> tuple[list[dict], list[dict]]:
        return handover.net(self._file(name).changes())

    def open(self, name: str) -> Path:
        """Read the graph, or carry on with the copy where it holds changes that were not saved."""
        path = self.path(name)
        if not (path.is_file() and any(self.unsaved(name))):
            self.read(name)
        return path

    def read(self, name: str) -> None:
        """Take the graph as the database has it now, in place of the copy and any change in it."""
        with self.lock:
            self._put(name, self.databases[name].read())

    def _put(self, name: str, data: bytes) -> None:
        path = self.path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.parent.chmod(0o700)
        editing._put(path, data)
        shutil.rmtree(self._file(name).history, ignore_errors=True)
        (path.parent / 'read-at').write_text(time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))

    def describe(self, name: str) -> dict:
        at = self.path(name).parent / 'read-at'
        return dict(self.databases[name].describe(), read_at=at.read_text() if at.exists() else None)

    def save(self, name: str, base_revision: str) -> dict:
        """Tell the database what was added and removed, see that it holds it, and take the graph as it now is."""
        with self.lock:
            if self._file(name).revision() != base_revision:
                raise editing.StaleError('The graph changed since you looked at it; look at the changes again')
            add, remove = self.unsaved(name)
            if not add and not remove:
                raise editing.EditError('There is no change to save')
            adding, removing = handover.quads_of(add, remove)
            self.databases[name].change(adding, removing)
            try:
                data = self.databases[name].read()
            except DatabaseError as exc:
                raise DatabaseError(f'The change was sent, but the graph could not be read again to see that it is there. {exc}') from None
            now, holds = handover.as_kept(ox.parse(data, format=ox.RdfFormat.N_TRIPLES)), lambda q: handover.as_kept([ox.Quad(*q.triple)]) <= now  # noqa: E731
            again = handover.as_kept(ox.Quad(*q.triple) for q in adding)       # one number written another way is there still
            missing = [q.triple for q in adding if not holds(q)]
            left = [q.triple for q in removing if holds(q) and not handover.as_kept([ox.Quad(*q.triple)]) <= again]
            if not missing and not left:
                self._put(name, data)
                return {'added': len(add), 'removed': len(remove)}
            gone = next((q.triple for q in removing if not holds(q)), None)
            if gone and len(missing) == len(adding):
                raise editing.StaleError('Nothing was saved: somebody has changed the graph in the database, which no longer holds '
                                         f'{editing._show(gone)}. Your change is still here. Read the graph again to go on from how it is now')
            raise DatabaseError('The database took the change but does not show all of it back, so it is still listed here: '
                                + editing._show((missing or left)[0]))
