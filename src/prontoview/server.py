"""The ProntoView server: a small HTTP service on the loopback address that answers the client a window at a time.

It listens on 127.0.0.1 only and needs the session's token on every API request, given once in the address the
command prints and then held in a same-site cookie. State-changing requests must also come from the server's own
origin and carry the token in a header. Edits to an implementer's records are passed to its authoring interface as
operations from the operation table its vocabulary declaration lists; ProntoView writes none of its files itself.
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

from . import (builder, concepts, conform, contract as contract_module, data, database as database_module, diagram, editing, github as github_module,
               handover as handover_module, index as index_module, items, personal, readings, rules, views)

STATIC = Path(__file__).resolve().parent / 'static'
MAX_BODY = 256 * 1024
REFRESH_SECONDS = 1.0   # how often a source's files are looked at for a change made outside ProntoView
SECURITY_HEADERS = {
    'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
                               "font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store',
    'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Resource-Policy': 'same-origin',
}
FRAMING = 'same-origin'   # the one other choice of who may show the page inside a page of theirs (spec 011 V-67)


def security_headers(framing: str | None = None) -> dict[str, str]:
    """The headers the page is sent with. No page may show it in a frame, unless whoever serves it allows pages of its own
    origin; there is no way to allow another site's, which could lay a page over it and steal a person's clicks."""
    if framing is None:
        return dict(SECURITY_HEADERS)
    if framing != FRAMING:
        raise ValueError(f'framing can only be {FRAMING!r}: pages of any other site are always refused')
    policy = SECURITY_HEADERS['Content-Security-Policy']
    return {**SECURITY_HEADERS, 'Content-Security-Policy': policy.replace("frame-ancestors 'none'", "frame-ancestors 'self'")}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise URLError('Authoring redirects are refused')


TOKEN_ENV = 'PRONTOVIEW_AUTHORING_TOKEN'
DATABASE_ACTIONS = ('save', 'read')
GITHUB_ACTIONS = ('sign-in', 'check', 'sign-out', 'open', 'discard', 'submit')


class Authoring:
    """An implementer's authoring interface, reached over HTTP with the person's own token from the environment."""

    def __init__(self, endpoint: str, token_env: str = TOKEN_ENV):
        url = urlsplit(endpoint)
        if url.scheme not in ('http', 'https') or url.username or url.password or url.query or url.fragment:
            raise ValueError('Give the authoring service as an http or https address without credentials')
        if url.scheme == 'http' and url.hostname not in ('127.0.0.1', 'localhost', '::1'):
            raise ValueError('Use https for an authoring service that is not on this machine')
        self.endpoint, self.token_env = endpoint.rstrip('/'), token_env

    def call(self, path: str, body=None, method='GET'):
        token = os.environ.get(self.token_env, '')
        headers = {'Content-Type': 'application/json', 'X-Authoring-Agent': 'prontoview'}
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
        """The record an IRI names, with the inputs that keep it as it is (`GET /v1/records`)."""
        return self.call('/v1/records?iri=' + quote(iri, safe=''))

    def start(self, operation: str):
        """What an operation starts from when no record is chosen (`GET /v1/operations/{operation}`)."""
        return self.call('/v1/operations/' + quote(operation, safe=''))

    def vocabulary(self):
        """The implementer's vocabulary declaration (`GET /v1/vocabulary`), checked against the contract's format."""
        status, body = self.call('/v1/vocabulary')
        if status != 200:
            raise ValueError(f'The authoring service gave no vocabulary declaration: {body.get("error", status)}')
        return contract_module.declaration(body)


class Session:
    """What one running server holds: the contract, the open sources and the authoring link."""

    def __init__(self, sources: dict[str, Path], cache: Path | None = None, authoring: Authoring | None = None,
                 records: dict[str, Path] | None = None, read_only: bool = False, contract=None, edit: bool = False,
                 about: dict[str, dict] | None = None, workspace: Path | None = None, home: dict | None = None,
                 frame: dict | None = None, vocabulary: contract_module.Vocabulary | None = None,
                 github: 'github_module.GitHub | None' = None, databases: dict[str, database_module.Database] | None = None,
                 look: dict | None = None):
        self.contract = contract or contract_module.load()
        self.cache, self.authoring, self.read_only = cache, authoring, read_only
        # An implementer's records folders, read as its vocabulary declaration names them (change 036). The declaration
        # is the one given, or else the one the authoring service serves; with neither, no folder can be read.
        self.records = dict(records or {})
        if vocabulary is None and authoring is not None:
            vocabulary = authoring.vocabulary()
        if self.records and vocabulary is None:
            raise ValueError('A records folder is read as its vocabulary declaration says: give an authoring service or a declaration')
        self.vocabulary = vocabulary
        self.paths = dict(sources)
        # Graphs kept in databases that whoever starts ProntoView names (spec 017 GF-17): each is read into a copy in the cache,
        # which is a source as any file is. Nothing a source says can name a database.
        self.history = Path(cache or index_module.default_cache()) / 'edits'
        self.databases = database_module.Copies(databases or {}, Path(cache or index_module.default_cache()) / 'databases', self.history)
        for name in self.databases.databases:
            if name in self.paths:
                raise ValueError(f'{name} is the name of a file and of a database graph; give one another name')
            self.paths[name] = self.databases.open(name)
        # What the host or the command line says about a source: title, description and kind (ontology, taxonomy,
        # vocabulary or data), and for data, the source that is its ontology: the data is mapped onto that ontology.
        self.about = {name: {k: v for k, v in dict(given).items() if k in ('title', 'description', 'kind', 'ontology', 'note', 'open') and v}
                      for name, given in (about or {}).items()}
        # The data authoring service a host or the person names for a data source (spec 002 I-04). Never read from a
        # source, and ignored when read-only: a hosted or published view offers no edit and calls no service (I-08).
        self.services = {} if read_only else {name: items.DataService(given['authoring'])
                                              for name, given in (about or {}).items() if dict(given).get('authoring')}
        for name in self.services:
            if name not in self.paths:
                raise ValueError(f'A data authoring service is named for {name}, which is not one of the sources')
        self.edit_allowed = bool(edit) and not read_only
        for name, given in self.about.items():
            if 'ontology' in given and given['ontology'] not in self.paths and given['ontology'] not in self.records:
                raise ValueError(f'{name} is mapped onto {given["ontology"]}, which is not one of the sources')
            if 'ontology' in given:
                given['kind'] = 'data'
            # A source opened as data leads with its items rather than its ontology (spec 015 D-01).
            if 'open' in given and (given['open'] != 'data' or (name not in self.paths and name not in self.records)):
                raise ValueError(f'{name} can only be opened as data, and must be one of the sources')
        # A link back to the site that hosts the page, such as {'href': '../', 'label': 'Back to the library'}.
        self.home = {'href': str(home['href']), 'label': str(home.get('label') or 'Back to the site')} if home and home.get('href') else None
        # How the host draws its own site round the page: its brand, product, sections and the section's pages.
        self.frame = None  # change 028: a host's frame is accepted and not drawn; the page shows ProntoView's own menu
        self.look = look    # the colours a host gives the page, as look.dress works them out (spec 011 V-69)
        # A folder where the page and the MCP server may make new ontology and vocabulary files: only when editing.
        self.workspace = Path(workspace).resolve() if workspace and edit and not read_only else None
        if self.workspace:
            self.workspace.mkdir(parents=True, exist_ok=True)
            for path in sorted(p for ending in editing.MAKES.values() for p in self.workspace.glob('*' + ending)):
                self.paths.setdefault(path.stem, path)
        # Files of the person's own opened for editing: only with --edit, only in the formats of editing.EDITABLE, never read-only.
        self.files = {name: editing.EditableFile(path, self.history) for name, path in self.paths.items()
                      if edit and not read_only and editing.editable_file(path)}
        self.indexes: dict[str, index_module.Index] = {}
        self.pending_folder = Path(cache or index_module.default_cache()) / 'pending'
        # Files opened from a GitHub repository (change 083): copies of ProntoView's own, never the person's files, so they
        # are edited without --edit. A read-only session has none, and nothing here calls GitHub until the person asks.
        self.github = None if read_only else github or github_module.GitHub()
        self.copies = github_module.WorkingCopies(self.github, Path(cache or index_module.default_cache()) / 'github', self.history) if self.github else None
        self.lock = threading.Lock()
        self.refreshing = threading.Lock()
        self.seen: dict[str, tuple] = {}
        self.checked: dict[str, float] = {}
        self.token = secrets.token_urlsafe(32)
        for name in list(self.paths) + list(self.records):
            self.reload(name)
        self._map_named()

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
            given['apart'] = True       # the person took the mapping away, so the file's own words do not put it back
        self.reload(name)
        return next(s for s in self.describe()['sources'] if s['name'] == name)

    def _map_named(self):
        """Map each source of data onto the open source its file names as its ontology (spec 017 GF-09), unless the person or
        the host has said what it is mapped onto. Nothing is fetched: an ontology that is not open is only named."""
        for name in list(self.indexes):
            given = self.about.get(name, {})
            if 'ontology' in given or given.get('apart') or views.about(self.indexes[name])['kind'] != 'data':
                continue
            found = next((n['source'] for n in self.names(name) if n['source']), None)
            if found and not self.about.get(found, {}).get('ontology') and views.about(self.indexes[found])['kind'] != 'data':
                self.map(name, found)

    def names(self, name: str) -> list[dict]:
        """The ontologies and rules a source's own file names, each with the open source that is it, when one is."""
        def is_it(iri: str, other: str) -> bool:
            path = self.paths.get(other)
            if path is not None and Path(path).is_file() and Path(path).resolve().as_uri() == iri:
                return True
            store = self.indexes[other].store
            here = {iri, iri.rstrip('#/'), iri.rstrip('#/') + '#', iri.rstrip('#/') + '/'}
            return any(next(iter(store.quads_for_pattern(ox.NamedNode(i), ox.NamedNode(index_module.TYPE), ox.NamedNode(index_module.OWL + 'Ontology'), None)), None)
                       or next(iter(store.quads_for_pattern(None, ox.NamedNode(index_module.OWL + 'versionIRI'), ox.NamedNode(i), None)), None) for i in here)
        said = self.indexes[name].info.get('names', [])
        others = [n for n in self.indexes if n != name]
        return [{'iri': iri, 'source': next((o for o in others if is_it(iri, o)), None)} for iri in said]

    def location(self, name: str):
        return contract_module.record_files(self.records[name], self.vocabulary) if name in self.records else self.paths[name]

    def _signature(self, name: str) -> tuple:
        """The size and modification time of every file a source is read from, and of its ontology's when it is mapped:
        a cheap sign that the files changed since the index was opened (a rebuilt export, an edit by another program)."""
        names = [name] + ([self.about[name]['ontology']] if self.about.get(name, {}).get('ontology') else [])
        out = []
        for each in names:
            try:
                for path in index_module.source_files(self.location(each)):
                    st = path.stat()
                    out.append((str(path), st.st_size, st.st_mtime_ns))
            except OSError:
                out.append((each, None, None))
        return tuple(out)

    def fresh(self, name: str):
        """Read a source again when its files no longer match what was opened (spec 008 I-10): at the next request that
        reads it, at most once a second. A source that cannot be read as it now stands keeps its last good index."""
        now = time.monotonic()
        if now - self.checked.get(name, 0) < REFRESH_SECONDS:
            return
        with self.refreshing:
            if now - self.checked.get(name, 0) < REFRESH_SECONDS:
                return
            self.checked[name] = now
            if self._signature(name) == self.seen.get(name):
                return
            try:
                self.reload(name)
            except Exception:   # a file half written, or one that no longer parses: keep showing the last good index
                self.seen[name] = self._signature(name)

    def reload(self, name: str, dependents: bool = True):
        self.seen[name] = self._signature(name)
        ontology = self.about.get(name, {}).get('ontology')
        vocabulary = self.vocabulary
        opened = index_module.open_source(self.location(name), self.cache, vocabulary.shapes_turtle() if vocabulary else (),
                                          ontology=self.location(ontology) if ontology else None,
                                          roles=vocabulary.roles if vocabulary else None)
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
        self.fresh(name)
        return self.indexes[name]

    def describe(self) -> dict:
        for name in list(self.indexes):
            self.fresh(name)
        sources = []
        for name, ix in list(self.indexes.items()):
            read = views.about(ix)
            given = self.about.get(name, {})
            onto = self.indexes.get(given.get('ontology'))
            if onto is not None and views.about(onto)['header'] == read['header']:
                read = dict(read, title=None, description=None)     # the ontology's own title is not the data's
            sources.append({'name': name, 'authored': name in self.records, 'editable': self.editable(name),
                            'file_editable': name in self.files, 'triples': ix.info['triples'], 'terms': ix.info['terms'],
                            'title': given.get('title') or read['title'] or name,
                            'description': given.get('description') or read['description'], 'header': read['header'],
                            'kind': given.get('kind') if given.get('kind') in ('ontology', 'vocabulary', 'taxonomy', 'data') else read['kind'],
                            'ontology': given.get('ontology'), 'layers': ix.info.get('layers'),
                            'items_editable': self.item_owner(name)[0] is not None, 'owner': self.item_owner(name)[0],
                            'note': given.get('note'), 'comparable': self.comparable(name), 'github': self.copy_of(name),
                            **({'names': self.names(name)} if ix.info.get('names') else {}),
                            **({'graphs': ix.info['graphs']} if ix.info.get('graphs') else {}),
                            **({'format': Path(self.paths[name]).suffix.lower().lstrip('.'), 'graphed': items.graphed(self.paths[name])}
                               if name in self.files else {}),
                            **self.told_of_changes(name),
                            **({'open': given['open']} if given.get('open') else {})})
        return {'contract': {'version': self.contract.version},
                'vocabulary': self.vocabulary.describe() if self.vocabulary else None,
                'sources': sources, 'read_only': self.read_only, 'home': self.home, 'workspace': self.workspace is not None,
                'frame': self.frame, 'github': self.github is not None, **({'look': self.look} if self.look else {})}

    def told_of_changes(self, name: str) -> dict:
        """What a source's description says of handing it over (spec 017 GF-14 to GF-18): whether it is a part of a larger
        graph, how many statements were added and removed here, and the database it is kept in."""
        out = {}
        own = views.dataset(self.indexes[name]) if views.about(self.indexes[name])['kind'] == 'data' else None
        if own:
            out['dataset'] = own[3]
        marked = handover_module.marks_of(self.indexes[name].store)
        if marked:
            label = lambda t: next((q.object.value for q in self.indexes[name].store.quads_for_pattern(  # noqa: E731
                t, ox.NamedNode(editing.RDFS_LABEL), None, None)), getattr(t, 'value', str(t)))
            out['part'] = {'whole': getattr(marked[0]['whole'], 'value', str(marked[0]['whole'])), 'readers': [label(r) for m in marked for r in m['readers']]}
        if name in self.files:
            add, remove = handover_module.net(self.files[name].changes())
            if add or remove:
                out['unsent'] = {'added': len(add), 'removed': len(remove)}
        if name in self.databases.databases:
            out['database'] = self.databases.describe(name)
        return out

    def handover(self, name: str | None) -> dict:
        """What was changed in a file here, as a list of statements added and removed, for whoever holds the graph (spec 017 GF-16)."""
        source = self.file(name)
        name = self.source_name(name)
        add, remove = handover_module.net(source.changes())
        part = self.told_of_changes(name).get('part')
        notes = [f'Changes made to {name} in ProntoView: {len(add)} added, {len(remove)} removed.',
                 *([f'{name} is a part of {part["whole"]}. Apply these changes to the whole; never put the part in its place.'] if part else [])]
        touched = [p.get('iri', '') for s in add + remove for p in (s['subject'], s['object'])]
        return {'source': name, 'revision': source.revision(), 'add': add, 'remove': remove, 'part': part,
                'update': handover_module.update(add, remove, notes) if add or remove else '', 'checks': self.checks(name, [t for t in touched if t])}

    def mark(self, name: str | None, base_revision: str, whole: str, reader: str, part: str = '') -> dict:
        """Mark a graph as a part of a larger one, cut down to what one reader may see (spec 017 GF-14). The part is the dataset
        the graph says it is, where it says one."""
        ix = self.index(name)
        own, store = views.dataset(ix), ix.store
        made = handover_module.mark_statements(whole, reader, part or (own[3] if own else ''))
        there = lambda s: next(iter(store.quads_for_pattern(*editing.statement(s), None)), None) is not None  # noqa: E731
        return self.change(name, base_revision, [s for s in made if not there(s)], [], 'Mark it as a part of a larger graph')

    def _database(self, name: str | None) -> str:
        name = self.source_name(name)
        if name not in self.databases.databases:
            raise editing.EditError('This source is not kept in a database')
        return name

    def database_save(self, name: str | None, base_revision: str) -> dict:
        """Save what was changed here to the graph's database (spec 017 GF-18), only where files may be changed."""
        name = self._database(name)
        self.file(name)         # refused unless ProntoView was started with --edit
        done = self.databases.save(name, base_revision)
        self.reload(name)
        return dict(done, source=name, revision=editing.revision(self.paths[name]))

    def database_read(self, name: str | None, discard: bool = False) -> dict:
        """Read the graph again as its database has it now; changes not yet saved are dropped only when that is asked for."""
        name = self._database(name)
        if any(self.databases.unsaved(name)) and not discard:
            raise editing.EditError('There are changes here that are not saved. Save them, or say that they can be dropped')
        self.databases.read(name)
        self.reload(name)
        return {'source': name, 'revision': editing.revision(self.paths[name])}

    def create(self, name: str, kind: str, title: str, namespace: str, description: str = '', form: str = 'Turtle', ontology: str = '') -> dict:
        """A new, empty ontology, vocabulary or graph file in the workspace, opened for editing at once. A graph may be mapped onto
        an open ontology, which its file then names."""
        if self.workspace is None:
            raise editing.EditError('New files can be made only when ProntoView is started with --workspace')
        if ontology and (kind != 'graph' or ontology not in self.indexes):
            raise editing.EditError('Name an open ontology for a graph to be written to')
        if name in self.paths:
            raise editing.EditError(f'A source called {name} already exists; choose another name')
        conforms = (views.about(self.indexes[ontology])['header'] or '') if ontology else ''
        path = editing.new_file(self.workspace, name, kind, title, namespace, description, form, conforms)
        self.paths[path.stem] = path
        self.files[path.stem] = editing.EditableFile(path, self.history)
        self.reload(path.stem)
        if ontology:
            self.map(path.stem, ontology)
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
        if name == 'search' and q.get('offered'):
            return items.offered(ix)
        if name == 'search' and q.get('columns'):
            return data.table(ix, self.shape_store(), q.get('class', ''), q.get('q', ''), number('offset', 0), number('limit', 100),
                              q.get('sort', ''), q.get('where', ''))
        if name == 'search' and q.get('table'):
            return views.table(ix, q.get('q', ''), number('offset', 0), number('limit', 50), layer, q.get('class') or None)
        if name == 'search':
            return views.search(ix, q.get('q', ''), number('limit', 20), q.get('kind') or None, q.get('namespace') or None, layer)
        if name == 'roots':
            return views.roots(ix, number('offset', 0), layer=layer, section=q.get('section') or None)
        if name == 'diagram':
            return diagram.diagram(ix, q.get('perspective') or None, q.get('iri') or None, number('limit', diagram.LIMIT),
                                   (q.get('with') or '').split())
        if name == 'children':
            return views.children(ix, q['iri'], number('offset', 0), section=q.get('section') or None)
        if name == 'focus':
            return views.focus(ix, q['iri'])
        if name == 'groups':
            return views.groups(ix, q['iri'], q['predicate'], q['direction'], number('start', 0),
                                int(q['end']) if 'end' in q else None, number('depth', 1), q.get('class') or None)
        if name == 'term' and q.get('key'):
            return data.page(ix, self.shape_store(), q['iri'], q['key'], number('offset', 0))
        if name == 'term' and q.get('removal'):
            source = self.source_name(q.get('source'))
            return items.removal(ix, q['iri'], items.graphed(self.paths.get(source)), q.get('predicate', ''), q.get('object', ''))
        if name == 'term':
            told = views.detail(ix, q['iri'], self.vocabulary, self.shape_store())
            source = self.source_name(q.get('source'))
            told['linked'] = readings.linked(ix, q['iri'], self.files_of(source))
            told['questions'] = readings.questions_about(ix, q['iri'])
            if q.get('page'):
                told['page'] = data.page(ix, self.shape_store(), q['iri'])
            if told.get('layer') == 'data' and self.about.get(source, {}).get('note'):
                told['note'] = self.about[source]['note']
            return told
        if name == 'taxonomy':
            if q.get('by') == 'scheme':   # the concepts on their own, gathered by scheme (change 094)
                return concepts.listing(ix, number('offset', 0), q=q.get('q', ''))
            return views.taxonomy(ix, number('offset', 0), letter=q.get('letter') or None, q=q.get('q', ''))
        if name == 'map':
            return views.map_view(ix, q.get('iri') or None, number('limit', 2000), layer, q.get('perspective') or None)
        if name == 'review':
            return {'proposals': builder.proposals(ix.store)}
        if name == 'questions':
            return readings.question_list(ix)
        if name == 'question':
            return readings.answer(ix, q['iri'])
        if name == 'facets':
            return readings.facets(ix)
        if name == 'file':
            return readings.read_file(ix, q['iri'], q['address'], self.files_of(self.source_name(q.get('source'))))
        if name == 'compare':
            return self.compare(self.source_name(q.get('source')), q.get('other', ''), number('offset', 0))
        if name == 'operations':
            return {'operations': list(self.vocabulary.operations) if self.vocabulary else [], 'editable': self.editable(q.get('source') or next(iter(self.indexes), ''))}
        raise KeyError(name)

    def files_of(self, name: str) -> list[Path]:
        """The files a source is read from, with its ontology's when it is mapped: where its pictures and documents lie."""
        names = [name] + ([self.about[name]['ontology']] if self.about.get(name, {}).get('ontology') else [])
        return [f for each in names for f in index_module.source_files(self.location(each))]

    def comparable(self, name: str) -> list[str]:
        """The other data sources mapped onto the same ontology as `name`, which it can be compared with."""
        ontology = self.about.get(name, {}).get('ontology')
        return [other for other, given in self.about.items()
                if ontology and other != name and given.get('ontology') == ontology and other in self.indexes]

    def compare(self, name: str, other: str, offset: int = 0) -> dict:
        if name not in self.indexes or other not in self.indexes:
            raise KeyError(other)
        if other not in self.comparable(name):
            raise ValueError('Compare two data sources mapped onto the same ontology')
        told = readings.compare(self.index(name), self.index(other), offset)
        title = lambda n: self.about.get(n, {}).get('title') or n  # noqa: E731
        return dict(told, first={'name': name, 'title': title(name), 'note': self.about.get(name, {}).get('note')},
                    second={'name': other, 'title': title(other), 'note': self.about.get(other, {}).get('note')})

    def shape_store(self):
        """The declared vocabulary's shapes, read once, so a record's rules can be shown beside its source's own."""
        if getattr(self, '_shapes', None) is None:
            store = ox.Store()
            for _, data in (self.vocabulary.shapes_turtle() if self.vocabulary else ()):
                store.load(data, ox.RdfFormat.TURTLE)
            # The archetypes' usual rules, so a shape that names one with sh:node is checked here as the skill checks it.
            store.load((builder.home() / 'kit' / 'archetype-shapes.ttl').read_bytes(), ox.RdfFormat.TURTLE)
            self._shapes = store
        return self._shapes

    def editable(self, name: str) -> bool:
        return not self.read_only and self.authoring is not None and name in self.records

    def source_name(self, name: str | None) -> str:
        name = name or next(iter(self.indexes), None)
        if name not in self.indexes:
            raise KeyError(name)
        return name

    # Edits to a file of the person's own. The page and the MCP server both call these, so neither is the only way.
    def file(self, name: str | None) -> 'editing.EditableFile':
        name = self.source_name(name)
        if name not in self.files:
            raise editing.EditError('This source is not open for editing; start ProntoView with --edit and a Turtle, TriG, N-Triples, N-Quads or JSON-LD file')
        return self.files[name]

    def changes(self, name: str | None) -> dict:
        source = self.file(name)
        return {'source': self.source_name(name), 'revision': source.revision(), 'changes': source.changes()}

    def change(self, name: str | None, base_revision: str, add: list, remove: list, note: str = '') -> dict:
        source, name = self.file(name), self.source_name(name)
        if name in self.databases.databases and any(handover_module.unnamed(s) for s in [*add, *remove] if isinstance(s, dict)):
            raise editing.EditError('A thing with no name cannot be changed in a graph from a database: the database could not tell which one is meant')
        result = source.apply(base_revision, add, remove, note)
        self.reload(name)
        touched = [part for s in [*add, *remove] for part in (s['subject'], s['object']) if 'iri' in part or 'blank' in part]
        return dict(result, checks=self.checks(name, [result['renamed'].get(a, a) for a in (p.get('iri') or f"_:{p['blank']}" for p in touched)]))

    def checks(self, name: str, touched: list[str], most: int = 50) -> list[dict]:
        """The items a change touched that do not comply with the ontology as it now stands (spec 017 GF-10): each rule one
        does not meet, and each class or property it uses that the ontology its file is mapped onto does not define."""
        ix = self.index(name)
        undefined = {t['iri']: t['label'] for kind in ('undefined_classes', 'undefined_properties')
                     for t in views.mapping(ix)[kind]} if self.about.get(name, {}).get('ontology') else {}
        out = []
        for iri in list(dict.fromkeys(touched))[:most]:
            row = ix.db.execute("SELECT label FROM terms WHERE iri = ? AND layer = 'data' AND out_degree > 0", (iri,)).fetchone()
            if row is None:
                continue
            problems = [{'severity': p['severity'], 'message': p['message']} for p in conform.check(ix, iri, self.shape_store())['problems']]
            used = {t for q in ix.store.quads_for_pattern(index_module.node_of(iri), None, None, None)
                    for t in (q.predicate.value, getattr(q.object, 'value', '') if q.predicate.value == index_module.TYPE else '')}
            problems += [{'severity': 'Warning', 'message': f'{undefined[t]} is not defined in the ontology'} for t in sorted(used & set(undefined))]
            if problems:
                out.append({'iri': iri, 'label': row[0], 'problems': problems})
        return out

    def undo(self, name: str | None, base_revision: str) -> dict:
        result = self.file(name).undo(base_revision)
        self.reload(self.source_name(name))
        return result

    # A file in a GitHub repository, edited as a copy and proposed to its owner (spec 014, change 083).
    def _copies(self) -> 'github_module.WorkingCopies':
        if self.copies is None:
            raise PermissionError('This view is read-only, so nothing is opened from GitHub to edit')
        return self.copies

    def copy_of(self, name: str) -> dict | None:
        path = self.paths.get(name)
        return self.copies.describe(path) if self.copies and path is not None and self.copies.folder in Path(path).parents else None

    def _copy(self, name: str | None) -> Path:
        name = self.source_name(name)
        if self.copy_of(name) is None:
            raise editing.EditError('This source was not opened from GitHub')
        return Path(self.paths[name])

    def github_read(self, what: str, q: dict) -> dict:
        copies = self._copies()
        if what == 'status':
            return dict(copies.github.status(), copies=copies.list())
        if what == 'repositories':
            return {'repositories': copies.github.repositories()}
        if what == 'files':
            return copies.github.files(q.get('repository', ''), q.get('branch', ''))
        if what == 'preview':
            return copies.preview(self._copy(q.get('source')), q.get('apart') == 'yes')
        raise KeyError(what)

    def github_do(self, what: str, told: dict) -> dict:
        copies = self._copies()
        if what == 'sign-in':
            return copies.github.start(told.get('private') is True)
        if what == 'check':
            return copies.github.check()
        if what == 'sign-out':
            return copies.github.sign_out()
        if what == 'open':
            name, path, how = copies.open(str(told.get('repository', '')), str(told.get('path', '')), str(told.get('branch', '')))
            self.paths[name] = path
            self.files[name] = editing.EditableFile(path, self.history)
            self.reload(name)
            return dict(how, source=name)
        if what == 'discard':
            copies.discard(self._copy(told.get('source')))
            self.reload(self.source_name(told.get('source')))
            return {'source': self.source_name(told.get('source'))}
        if what == 'submit':
            chosen = told.get('files')
            if chosen is not None and not isinstance(chosen, dict):
                raise editing.EditError('Name the files to submit, each with the version that was shown')
            return copies.submit(self._copy(told.get('source')), str(told.get('title', '')), str(told.get('words', '')), chosen, told.get('apart') is True)
        raise KeyError(what)

    # Items of data edited as items, through their owner (spec 002 I-01 to I-09). The page and MCP both call these.
    def item_owner(self, name: str) -> tuple[str | None, str | None]:
        """Who decides a change to the source's items: ('service' | 'file', None), or (None, None) when its items cannot be
        edited here."""
        if self.read_only:
            return None, None
        if name in self.services:
            return 'service', None
        if name in self.files:
            return 'file', None
        return None, None

    def revision_of(self, name: str) -> str:
        path = self.paths.get(name)
        if path is not None and Path(path).is_file():
            return editing.revision(path)
        return self.index(name).info['digest']

    def _pending_file(self, name: str) -> Path:
        import hashlib
        return self.pending_folder / (hashlib.sha256(str(Path(self.paths[name]).resolve()).encode()).hexdigest()[:24] + '.json')

    def pending(self, name: str, iri: str | None = None) -> list[dict]:
        name = self.source_name(name)
        if name not in self.paths:
            return []
        path = self._pending_file(name)
        kept = json.loads(path.read_text()) if path.exists() else []
        return [p for p in kept if iri is None or p['item'] == iri]

    def _keep_pending(self, name: str, entries: list[dict]):
        path = self._pending_file(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=1))

    def forget_pending(self, name: str | None, reference: str) -> dict:
        """Settle a pending change: the person says it was decided, so it is no longer listed."""
        name = self.source_name(name)
        kept = self.pending(name)
        left = [p for p in kept if p['reference'] != reference]
        if len(left) == len(kept):
            raise editing.EditError('No pending change has that reference')
        self._keep_pending(name, left)
        return {'forgotten': reference, 'pending': len(left)}

    # A person's own marks on a source: colours, tags and notes on its terms and how they like it laid out, kept in a
    # JSON file beside the source and never in it (change 053). Only the local server reads and writes them; a host's
    # read-only build has no such path, and the page then keeps them in the visitor's browser.
    def personal_file(self, name: str | None) -> Path:
        name = self.source_name(name)
        if name not in self.paths:
            raise PermissionError('Annotations are kept beside a source file; this source is read through its authoring service')
        return personal.path_for(Path(self.paths[name]))

    def personal_reason(self, name: str | None) -> str:
        if self.read_only:
            return 'This view is read-only, so annotations are kept in this browser.'
        folder = self.personal_file(name).parent
        if not os.access(folder, os.W_OK):
            return f'The folder of {self.personal_file(name).name} cannot be written, so annotations are kept in this browser.'
        return ''

    def personal(self, name: str | None) -> dict:
        name = self.source_name(name)
        if name not in self.paths:
            return {'file': None, 'writable': False, 'reason': 'This source is read through its authoring service, so annotations are kept in this browser.',
                    'elements': {}, 'layout': {}, 'absent': [], 'tags': []}
        ix = self.index(name)
        reason = self.personal_reason(name)
        return personal.describe(self.personal_file(name), lambda iri: ix.term_id(iri) is not None, not reason, reason)

    def personalise(self, name: str | None, told: dict) -> dict:
        name = self.source_name(name)
        reason = self.personal_reason(name)
        if reason:
            raise PermissionError(reason)
        path = self.personal_file(name)
        label = Path(self.paths[name]).name
        with self.lock:
            if 'layout' in told:
                kept = personal.lay_out(path, label, told['layout'])
                return {'layout': kept, 'file': path.name}
            if told.get('forget'):
                personal.forget(path, str(told['forget']))
                return {'forgotten': told['forget'], 'file': path.name}
            if 'iri' in told:
                kept = personal.mark(path, label, told['iri'], told.get('marks') or {})
                return {'iri': told['iri'], 'marks': kept, 'file': path.name}
        raise personal.PersonalError('Send the annotations of one term, a term to forget, or a layout')

    def item_form(self, name: str | None, iri: str = '', of_class: str = '') -> dict:
        name = self.source_name(name)
        owner, why = self.item_owner(name)
        if owner is None:
            raise PermissionError('The items of this source cannot be edited here')
        found = items.form(self.index(name), self.shape_store(), iri or None, of_class or None)
        return dict(found, source=name, revision=self.revision_of(name), owner=owner, refusal=why,
                    pending=self.pending(name, iri) if iri else [])

    def item_change(self, name: str | None, iri: str, base_revision: str, values: dict, add: list | None = None,
                    remove: list | None = None, note: str = '', of_class: str = '', check_only: bool = False) -> dict:
        """Build one change set for an item, check the item as it would be after it, and send it to the item's owner.
        Returns the owner's answer; raises items.Blocked when a violation-level rule is broken, so nothing is sent."""
        name = self.source_name(name)
        owner, why = self.item_owner(name)
        if owner is None:
            raise PermissionError('The items of this source cannot be edited here')
        current = self.revision_of(name)
        if str(base_revision) != current:
            raise editing.StaleError('The source changed since you read it; read it again and repeat the change')
        ix = self.index(name)
        adding, removing, _ = items.change_set(ix, self.shape_store(), iri, values or {}, add or [], remove or [], of_class or None,
                                               graphs=items.graphed(self.paths.get(name)))
        result = items.check(ix, self.shape_store(), iri, adding, removing)
        body = items.request(name, current, iri, bool(of_class), note, adding, removing)
        problems = result['problems']
        if not result['conforms']:
            raise items.Blocked(problems)
        warnings = [p for p in problems if p['severity'] != 'Violation']
        if check_only:
            return {'outcome': 'checked', 'conforms': True, 'warnings': warnings, 'change': body}
        if owner == 'file':
            plain = lambda q: editing.as_json(q, items.graphed(self.paths[name]))  # noqa: E731
            done = self.change(name, current, [plain(q) for q in adding], [plain(q) for q in removing], note or f'Change {iri}')
            return {'outcome': 'applied', 'from': 'prontoview', 'revision': done['revision'], 'warnings': warnings, 'change': body,
                    'answer': {'outcome': 'applied', 'revision': done['revision']}}
        if any(isinstance(t, ox.BlankNode) for q in adding + removing for t in (q.subject, q.object)):
            raise editing.EditError('The change concerns a thing with no name, which a data authoring service has no way to find')
        answer, failure = self.services[name].send(items.encode(body))
        if answer is None:
            return {'outcome': 'refused', 'from': 'prontoview', 'reason': failure, 'warnings': warnings, 'change': body, 'answer': None}
        out = dict(answer, **{'from': 'service', 'warnings': warnings, 'change': body, 'answer': answer})
        if answer['outcome'] == 'applied':
            self.reload(name)
        elif answer['outcome'] == 'proposed':
            entry = {'item': iri, 'reference': answer['reference'], 'approver': answer['approver'], 'note': body['note'],
                     'message': answer.get('message'), 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                     'add': body['add'], 'remove': body['remove']}
            self._keep_pending(name, self.pending(name) + [entry])
        return out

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
        """One operation of the declared operation table on a records source, through the implementer's authoring
        interface. Returns (status, answer): accepted with the new revision, or refused in the implementer's words."""
        source = self.source_name(name)
        operations = {op['name']: op for op in (self.vocabulary.operations if self.vocabulary else ())}
        if operation not in operations:
            raise ValueError('Choose an operation from the declared operation table')
        if not self.editable(source):
            raise PermissionError('This source is read-only here')
        if not isinstance(values, dict) or not isinstance(repeated, dict):
            raise ValueError('values is an object of text and repeated an object of lists of text')
        allowed = set(operations[operation]['input']['properties'])
        if set(values) - allowed or set(repeated) - allowed:
            raise ValueError('The edit names a field the operation does not take: ' + ', '.join(sorted((set(values) | set(repeated)) - allowed)))
        body = {'base_revision': str(base_revision or ''), 'values': values, 'repeated': repeated, 'new': bool(new)}
        classes = operations[operation].get('classes') or []
        before = self.instances(source, classes) if new else set()
        status, answer = self.authoring.call('/v1/operations/' + operation, body, 'POST')
        if status == 200:
            self.reload(source)
            told = {'accepted': True, 'revision': answer.get('revision'), 'operation': answer.get('operation')}
            made = self.instances(source, classes) - before if new else set()
            return 200, dict(told, made=made.pop()) if len(made) == 1 else told
        refusal = answer.get('refusal') or answer.get('error') or 'The authoring service refused the edit'
        return (status if status in (400, 403, 404, 409) else 502), {'accepted': False, 'refusal': refusal, 'status': status}

    def instances(self, source: str, classes, limit: int = -1) -> set[str]:
        """The things of a source typed with one of these classes."""
        ix = self.index(source)
        kind, ids = ix.term_id(index_module.TYPE), [i for i in map(ix.term_id, classes) if i is not None]
        if kind is None or not ids:
            return set()
        return {row[0] for row in ix.db.execute(f'SELECT DISTINCT t.iri FROM edges e JOIN terms t ON t.id = e.s WHERE e.p = ? '
                                                f'AND e.o IN ({",".join("?" * len(ids))}) LIMIT ?', (kind, *ids, limit))}

    def begin(self, name: str | None, operation: str) -> dict:
        """What an operation starts from when no record is chosen: a new record, or the source as a whole. An implementer
        that gives no starting inputs leaves the form empty (`given` is false), at the revision its records are read at."""
        source = self.source_name(name)
        operations = {op['name']: op for op in (self.vocabulary.operations if self.vocabulary else ())}
        if operation not in operations:
            raise ValueError('Choose an operation from the declared operation table')
        if not self.editable(source):
            raise ValueError('This source is read-only here')
        op = operations[operation]
        if op.get('classes') and not op['adds']:
            raise ValueError('This operation changes a record that is there: choose the record')
        status, body = self.authoring.start(operation)
        if status == 200:
            return dict(started(body, op), given=True)
        if status not in (404, 405):
            raise ValueError(body.get('error', 'The authoring service refused the read'))
        for each in operations.values():
            for classes in each.get('classes') or []:
                for iri in self.instances(source, [classes], 1):
                    status, body = self.authoring.record(iri)
                    if status == 200 and isinstance(body.get('revision'), str):
                        return {'revision': body['revision'], 'values': {}, 'repeated': {}, 'new': op['adds'], 'given': False}
        raise ValueError('The authoring service does not say which revision a change starts from, so nothing can be added here')

    def record(self, name: str | None, iri: str) -> dict:
        """The record behind an IRI in a records source, with the inputs the implementer says keep it as it is."""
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


def started(body, op: dict) -> dict:
    """The starting inputs an authoring service gives, checked against the operation's inputs before a form shows them."""
    inputs = op['input']['properties']
    single, many = ({k for k, v in inputs.items() if v['type'] == kind} for kind in ('string', 'array'))
    texts = lambda items: isinstance(items, list) and all(isinstance(i, str) for i in items)  # noqa: E731
    try:
        values, repeated, choices = body['values'], body['repeated'], body.get('choices', {})
        sound = (isinstance(body['revision'], str) and isinstance(body['new'], bool) and isinstance(body.get('refusal', ''), str)
                 and set(values) <= single and texts(list(values.values())) and set(repeated) <= many and all(map(texts, repeated.values()))
                 and set(choices) <= single | many
                 and all(texts([c['value'], c.get('label', '')]) for offered in choices.values() for c in offered))
    except (KeyError, TypeError, AttributeError):
        sound = False
    if not sound:
        raise ValueError(f'The authoring service gave starting inputs for {op["name"]} that cannot be read')
    return {'revision': body['revision'], 'values': values, 'repeated': repeated, 'new': body['new'], 'choices': choices,
            **({'refusal': body['refusal']} if body.get('refusal') else {})}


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
            except PermissionError as exc:
                return self.json(403, {'error': str(exc)})
            except ValueError as exc:
                return self.json(400, {'error': str(exc)})
            self.json(200, result, {'Server-Timing': f'app;dur={(time.perf_counter() - started) * 1000:.1f}'})

        def api(self, name: str, q: dict):
            if name == 'record':
                return self.record(q)
            if name == 'operation':
                return session.begin(q.get('source'), q.get('operation') or '')
            if name == 'changes':
                return session.changes(q.get('source'))
            if name == 'handover':
                return session.handover(q.get('source'))
            if name == 'personal':
                return session.personal(q.get('source'))
            if name == 'item':
                return session.item_form(q.get('source'), q.get('iri', ''), q.get('class', ''))
            if name.startswith('github/'):
                return session.github_read(name.removeprefix('github/'), q)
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
            if url.path not in ('/api/edit', '/api/change', '/api/undo', '/api/new', '/api/item', '/api/forget', '/api/personal',
                                *(f'/api/database/{what}' for what in DATABASE_ACTIONS),
                                *(f'/api/github/{what}' for what in GITHUB_ACTIONS)):
                return self.json(404, {'error': 'Not found'})
            length = int(self.headers.get('Content-Length', '0') or 0)
            if length <= 0 or length > MAX_BODY or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.json(400, {'error': 'Send one JSON edit of at most 256 KiB'})
            try:
                edit = json.loads(self.rfile.read(length))
                if not isinstance(edit, dict):
                    raise ValueError('Send one JSON object')
                if url.path.startswith('/api/github/'):
                    return self.json(200, dict(session.github_do(url.path.removeprefix('/api/github/'), edit), accepted=True))
                if url.path == '/api/database/save':
                    return self.json(200, dict(session.database_save(edit.get('source'), str(edit.get('base_revision', ''))), accepted=True))
                if url.path == '/api/database/read':
                    return self.json(200, dict(session.database_read(edit.get('source'), edit.get('discard') is True), accepted=True))
                if url.path == '/api/change':
                    return self.json(200, dict(session.change(edit.get('source'), str(edit.get('base_revision', '')),
                                                              edit.get('add', []), edit.get('remove', []), str(edit.get('note', ''))), accepted=True))
                if url.path == '/api/new':
                    return self.json(200, dict(session.create(str(edit.get('name', '')), str(edit.get('kind', '')), str(edit.get('title', '')),
                                                              str(edit.get('namespace', '')), str(edit.get('description', '')),
                                                              str(edit.get('format') or 'Turtle'), str(edit.get('ontology') or '')), accepted=True))
                if url.path == '/api/item':
                    answer = session.item_change(edit.get('source'), str(edit.get('iri', '')), str(edit.get('base_revision', '')),
                                                 edit.get('values', {}), edit.get('add', []), edit.get('remove', []),
                                                 str(edit.get('note', '')), str(edit.get('class', '') or ''), bool(edit.get('check_only')))
                    return self.json(200, dict(answer, accepted=answer['outcome'] in ('applied', 'checked')))
                if url.path == '/api/personal':
                    return self.json(200, dict(session.personalise(edit.get('source'), edit), accepted=True))
                if url.path == '/api/forget':
                    return self.json(200, dict(session.forget_pending(edit.get('source'), str(edit.get('reference', ''))), accepted=True))
                if url.path == '/api/undo':
                    return self.json(200, dict(session.undo(edit.get('source'), str(edit.get('base_revision', ''))), accepted=True))
                status, answer = session.operate(edit.get('source'), edit.get('operation'), edit.get('values', {}),
                                                 edit.get('repeated', {}), edit.get('new'), edit.get('base_revision', ''))
                return self.json(status, answer)
            except items.Blocked as exc:
                return self.json(422, {'accepted': False, 'outcome': 'blocked', 'refusal': str(exc), 'problems': exc.problems})
            except editing.StaleError as exc:
                return self.json(409, {'accepted': False, 'refusal': str(exc)})
            except github_module.GitHubError as exc:
                return self.json(400, {'accepted': False, 'refusal': str(exc), 'link': exc.link})
            except editing.EditError as exc:
                return self.json(400, {'accepted': False, 'refusal': str(exc)})
            except PermissionError as exc:
                return self.json(403, {'error': str(exc)})
            except KeyError:
                return self.json(404, {'error': 'There is no such source'})
            except (ValueError, AttributeError, TypeError) as exc:
                return self.json(400, {'error': str(exc)})

    return ThreadingHTTPServer((host, port), Handler)
