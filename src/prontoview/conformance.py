"""Run the pinned contract's conformance kit against ProntoView (Pronto spec 023 V2-03).

The kit says what a conforming viewer must show for each fixture (counts, the hierarchy, one record's relations, the
shapes that apply to it and its provenance) and which edits the authoring interface must accept or refuse. This module
opens each fixture with ProntoView's own index and views and reads the facts back from what the views answer, then
sends each edit through ProntoView's own server to an implementer's authoring service and compares the outcome.
ProntoView owns the contract (change 034): the expectations come from its archive, and the edits are judged by the
service of whoever implements it, which Pronto does by running this with --pronto against its own checkout.
"""
from __future__ import annotations

from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from . import contract as contract_module, index as index_module, views
from .index import OWL, PRONTO, TYPE

# The prefixes the kit writes names with; the ontology's own base is written cat:.
PREFIXES = {'pronto': PRONTO, 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', 'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
            'owl': OWL, 'skos': 'http://www.w3.org/2004/02/skos/core#', 'dcterms': 'http://purl.org/dc/terms/',
            'prov': 'http://www.w3.org/ns/prov#', 'sh': 'http://www.w3.org/ns/shacl#'}
RECORD_PROVENANCE = ('sourceJson', 'sourceKind', 'source')


def _namer(base: str):
    def name(iri: str) -> str:
        if base and iri.startswith(base):
            return 'cat:' + iri[len(base):]
        for prefix, namespace in PREFIXES.items():
            if iri.startswith(namespace):
                return prefix + ':' + iri[len(namespace):]
        return '<' + iri + '>'
    return name


def _ontology(ix) -> tuple[str, dict]:
    row = ix.db.execute('SELECT t.iri FROM edges e JOIN terms t ON t.id = e.s JOIN terms k ON k.id = e.o JOIN terms p ON p.id = e.p '
                        'WHERE p.iri = ? AND k.iri = ? LIMIT 1', (TYPE, OWL + 'Ontology')).fetchone()
    if row is None:
        return '', {}
    shown = views.detail(ix, row[0])
    return row[0], {'version': sorted(s['value'] for s in shown['statements'] if s['predicate'] == OWL + 'versionInfo' and 'value' in s),
                    'imports': sorted(s['iri'] for s in shown['statements'] if s['predicate'] == OWL + 'imports' and 'iri' in s)}


def _class_counts(ix, name, pronto_only=True) -> dict:
    """How many terms the overview shows for each class: the Pronto classes for a fixture, every class for the large one."""
    counts = {}
    for kind in views.type_counts(ix):
        if kind['iri'].startswith(PRONTO) or not pronto_only:
            counts[name(kind['iri'])] = kind['count']
    return dict(sorted(counts.items()))


def _relations(ix, iri, name) -> dict:
    shown = views.detail(ix, iri)
    relations = {}
    for statement in shown['statements']:
        value = statement.get('value') if 'value' in statement else name(statement['iri']) if 'iri' in statement else statement.get('blank')
        relations.setdefault(name(statement['predicate']), []).append(value)
    return {key: sorted(value) for key, value in sorted(relations.items())}, shown


def facts(ix) -> dict:
    """The facts the kit asks for, read from what ProntoView's views show."""
    base, ontology = _ontology(ix)
    name = _namer(base)
    result = {'triples': ix.info['triples'], 'classes': _class_counts(ix, name)}
    hierarchy = {}
    contains = ix.term_id(PRONTO + 'containsPractice')
    if contains is not None:
        holders = [r[0] for r in ix.db.execute('SELECT DISTINCT t.iri FROM edges e JOIN terms t ON t.id = e.s WHERE e.p = ?', (contains,))]
        for holder in holders:
            shown = views.groups(ix, holder, PRONTO + 'containsPractice', 'out', 0, None, views.DEPTH_LIMIT)
            hierarchy[name(holder)] = sorted(name(m['iri']) for m in shown['members'])
    result['hierarchy'] = dict(sorted(hierarchy.items()))
    practice_class = ix.term_id(PRONTO + 'Practice')
    type_id = ix.term_id(TYPE)
    if practice_class is not None and type_id is not None:
        first = ix.db.execute('SELECT min(t.iri) FROM edges e JOIN terms t ON t.id = e.s WHERE e.p = ? AND e.o = ?',
                              (type_id, practice_class)).fetchone()[0]
        if first:
            relations, shown = _relations(ix, first, name)
            provenance = {}
            for statement in shown['provenance']:
                local = statement['predicate'][len(PRONTO):] if statement['predicate'].startswith(PRONTO) else None
                if local in RECORD_PROVENANCE:
                    provenance.setdefault(local, []).append(statement.get('value') or statement.get('iri'))
            result['node'] = {'id': name(first), 'relations': relations, 'shapes': sorted(name(s) for s in shown['shapes']),
                              'provenance': {k: sorted(v) for k, v in sorted(provenance.items())}}
    if ontology:
        result['ontology'] = ontology
    return result


def large_facts(ix, recipe: dict) -> dict:
    name = _namer(recipe['base'])
    node_iri = recipe['base'] + 'd017-p042'
    relations, _ = _relations(ix, node_iri, name)
    practices = views.groups(ix, recipe['base'] + 'd017', PRONTO + 'containsPractice', 'out')
    return {'triples': ix.info['triples'], 'classes': _class_counts(ix, name, False),
            'practices_in': {'cat:d017': practices['count']}, 'node': {'id': 'cat:d017-p042', 'relations': relations}}


def _compare(label: str, expected, shown, failures: list):
    if expected != shown:
        failures.append({'check': label, 'kit': expected, 'shown': shown})


def _large_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with gzip.open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def _pack_files(pinned, name: str) -> tuple[str, str | None]:
    """The text of one kit pack's manifest and content file, as a viewer would read them from a folder."""
    prefix = f'kit/fixtures/library/{name}/'
    manifest = pinned.files[prefix + 'manifest.json'].decode('utf-8')
    try:
        content_name = json.loads(manifest).get('content')
    except (ValueError, AttributeError):
        content_name = None
    content = pinned.files.get(prefix + content_name) if isinstance(content_name, str) and content_name else None
    return manifest, None if content is None else content.decode('utf-8')


def _packs(pinned, checkout: Path | None = None) -> dict:
    """Every kit pack, as ProntoView shows it. Whether a pack loads, and why not, is Pronto's decision, so with a
    Pronto checkout each pack is checked through Pronto's authoring interface (contract 1.2.0, V2-11). Without one,
    green packs are shown from their manifests and red ones are reported as pending, not judged."""
    expected = pinned.expectations.get('packs', {})
    if checkout is not None:
        from .server import Authoring
        work = Path(tempfile.mkdtemp(prefix='prontoview-kit-'))
        service = _ProntoService(checkout, pinned.files['kit/fixtures/example.json'], work)
        try:
            os.environ['PRONTOVIEW_KIT_TOKEN'] = service.token
            authoring = Authoring(service.url, 'PRONTOVIEW_KIT_TOKEN')
            shown = {}
            for name in expected:
                status, answer = authoring.check_pack(*_pack_files(pinned, name))
                shown[name] = answer if status == 200 else {'error': answer.get('error'), 'status': status}
            return {'shown': shown, 'pending': []}
        finally:
            service.stop()
            shutil.rmtree(work, ignore_errors=True)
    shown, pending = {}, []
    for name, wanted in expected.items():
        if not wanted.get('loads'):
            pending.append(name)
            continue
        manifest = json.loads(_pack_files(pinned, name)[0])
        kind = manifest.get('kind', 'practices')
        items = json.loads(pinned.files[f'kit/fixtures/library/{name}/' + manifest['content']])
        key = 'measures' if kind == 'measures' else 'practices'
        count = len(items.get(key, items) if isinstance(items, dict) else items)
        shown[name] = {'loads': True, 'kind': kind, 'id': manifest['id'], 'version': manifest['version'], 'items': count}
    return {'shown': shown, 'pending': sorted(pending)}


class _ProntoService:
    """Pronto's local authoring service holding one kit fixture, started from a Pronto checkout for the kit's edits."""

    def __init__(self, checkout: Path, catalogue: bytes, work: Path):
        self.root = work / 'model'
        shutil.copytree(Path(checkout) / 'framework', self.root / 'framework', ignore=shutil.ignore_patterns('__pycache__', 'runtime'))
        (self.root / 'framework/ontology/catalogue.json').write_bytes(catalogue)
        self.token = secrets.token_urlsafe(24)
        env = dict(os.environ, PRONTO_AUTHOR_TOKEN=self.token)
        self.process = subprocess.Popen(['uv', 'run', '--frozen', '--project', str(checkout), 'pronto', '--root', str(self.root),
                                         'authoring', 'serve', '--mode', 'local', '--port', '0'],
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, text=True)
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('Pronto\'s authoring service did not start')
        self.url = json.loads(line)['authoring']

    def catalogue(self) -> dict:
        with urlopen(self.url + '/v1/resources/catalogue', timeout=30) as response:
            return json.load(response)

    def stop(self):
        self.process.terminate()
        self.process.wait(timeout=10)


def _edits(pinned, checkout: Path, cache: Path, failures: list) -> list[dict]:
    from .server import Authoring, Session, make_server
    results = []
    for edit in pinned.expectations['edits']:
        work = Path(tempfile.mkdtemp(prefix='prontoview-kit-'))
        service = _ProntoService(checkout, pinned.files[f'kit/fixtures/{edit["fixture"]}.json'], work)
        server = None
        try:
            os.environ['PRONTOVIEW_KIT_TOKEN'] = service.token
            session = Session({}, cache, Authoring(service.url, 'PRONTOVIEW_KIT_TOKEN'), {'pronto:fixture': service.root}, contract=pinned)
            server = make_server(session)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            address = f'http://127.0.0.1:{server.server_port}'
            before = service.catalogue()
            shown_before = session.indexes['pronto:fixture'].info['digest']
            body = json.dumps({'source': 'pronto:fixture', 'operation': edit['operation'], 'values': edit['values'],
                               'repeated': edit['repeated'], 'new': edit['new'], 'base_revision': before['revision']}).encode()
            request = Request(address + '/api/edit', data=body, method='POST', headers={
                'Content-Type': 'application/json', 'Origin': address, 'X-ProntoView-Token': session.token})
            try:
                with urlopen(request, timeout=120) as response:
                    answer = json.load(response)
            except HTTPError as exc:
                answer = json.load(exc)
            after = service.catalogue()
            if answer.get('accepted'):
                outcome = {'accepted': True, 'counts': {key: len(after['document'].get(key, [])) for key in ('disciplines', 'practices', 'tests', 'proof')}}
                if session.indexes['pronto:fixture'].info['digest'] == shown_before or after['revision'] == before['revision']:
                    failures.append({'check': f'edit {edit["name"]}', 'kit': 'the new revision shown', 'shown': 'the old revision still shown'})
            else:
                outcome = {'accepted': False, 'refusal': answer.get('refusal')}
                if after['revision'] != before['revision']:
                    failures.append({'check': f'edit {edit["name"]}', 'kit': 'refusal changes nothing', 'shown': 'the revision changed'})
            _compare(f'edit {edit["name"]}', edit['outcome'], outcome, failures)
            results.append({'name': edit['name'], 'outcome': outcome})
        finally:
            if server is not None:
                server.shutdown(); server.server_close()
            service.stop()
            shutil.rmtree(work, ignore_errors=True)
    return results


def run(large: Path | None = None, pronto: Path | None = None, cache: Path | None = None, pinned=None) -> dict:
    pinned = pinned or contract_module.load()
    expected = pinned.expectations
    cache = Path(cache) if cache else Path(tempfile.mkdtemp(prefix='prontoview-kit-index-'))
    failures, timings, skipped = [], {}, []
    for fixture in sorted(expected['fixtures']):
        folder = cache / 'fixtures'
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f'{fixture}.ttl'
        path.write_bytes(pinned.files[f'kit/fixtures/{fixture}.ttl'])
        started = time.perf_counter()
        ix = index_module.open_source(path, cache, pinned.shapes_turtle())
        timings[f'index {fixture}'] = round(time.perf_counter() - started, 3)
        shown = facts(ix)
        for key in sorted(set(expected['fixtures'][fixture]) | set(shown)):
            _compare(f'fixture {fixture} {key}', expected['fixtures'][fixture].get(key), shown.get(key), failures)
        ix.close()
    packs = _packs(pinned, Path(pronto) if pronto is not None else None)
    for name, shown in packs['shown'].items():
        _compare(f'pack {name}', expected['packs'][name], shown, failures)
    if large is not None:
        recipe = expected['large']
        digest = _large_digest(Path(large))
        _compare('large fixture digest', recipe['sha256'], digest, failures)
        started = time.perf_counter()
        ix = index_module.open_source(Path(large), cache, pinned.shapes_turtle())
        timings['index large'] = round(time.perf_counter() - started, 3)
        shown = large_facts(ix, recipe['recipe'])
        for key in ('triples', 'classes', 'practices_in', 'node'):
            _compare(f'large {key}', recipe[key], shown[key], failures)
        ix.close()
    else:
        skipped.append('large fixture: give --large with the large.nt.gz published beside the contract')
    edits, implementer = [], []
    if pronto is not None:
        edits = _edits(pinned, Path(pronto), cache, failures)
    else:
        # Change 034: ProntoView owns the contract, so the kit's edits are judged where they are implemented. Pronto
        # runs this command with --pronto against its own checkout; ProntoView's own run leaves them to it.
        implementer.append('edits: judged by an implementer\'s authoring service; run with --pronto from that checkout')
    return {'contract': pinned.version, 'passed': not failures and not skipped, 'failures': failures, 'skipped': skipped,
            'implementer': implementer, 'packs_pending': packs['pending'], 'edits': edits, 'timings_seconds': timings}
