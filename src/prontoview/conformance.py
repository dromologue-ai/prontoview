"""Run the pinned contract's conformance kit against ProntoView, and an implementer's edit cases through it (change 036).

The kit says what a conforming viewer must show for each fixture (counts, the hierarchy, one record's relations, the
shapes that apply to it and its provenance), read with the kit's example vocabulary, Shelf, and which declarations a
viewer must accept or refuse. This module opens each fixture with ProntoView's own index and views and reads the facts
back from what the views answer.

An implementer's own vocabulary and edits are its own, so the kit holds none of them. Given a running authoring
service, this module checks the declaration the service serves, and given the implementer's edit cases
(`edits.schema.json`) and the records folder the service writes, it sends each edit through ProntoView's own server
and compares the outcome, refusals word for word.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from . import contract as contract_module, index as index_module, views
from .index import OWL, TYPE

STANDARD = {'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', 'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
            'owl': OWL, 'skos': 'http://www.w3.org/2004/02/skos/core#', 'dcterms': 'http://purl.org/dc/terms/',
            'prov': 'http://www.w3.org/ns/prov#', 'sh': 'http://www.w3.org/ns/shacl#', 'xsd': 'http://www.w3.org/2001/XMLSchema#'}


def _namer(base: str, vocabulary):
    prefixes = dict(STANDARD, **{vocabulary.prefix: vocabulary.namespace})

    def name(iri: str) -> str:
        if base and iri.startswith(base):
            return 'cat:' + iri[len(base):]
        for prefix, namespace in prefixes.items():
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


def _class_counts(ix, name, namespace: str | None) -> dict:
    """How many terms the overview shows for each class: the vocabulary's classes for a fixture, every class for the large one."""
    return dict(sorted((name(kind['iri']), kind['count']) for kind in views.type_counts(ix)
                       if namespace is None or kind['iri'].startswith(namespace)))


def _relations(ix, iri, name) -> tuple[dict, dict]:
    shown = views.detail(ix, iri)
    relations = {}
    for statement in shown['statements']:
        value = statement.get('value') if 'value' in statement else name(statement['iri']) if 'iri' in statement else statement.get('blank')
        relations.setdefault(name(statement['predicate']), []).append(value)
    return {key: sorted(value) for key, value in sorted(relations.items())}, shown


def facts(ix, vocabulary) -> dict:
    """The facts the kit asks for, read from what ProntoView's views show, with the vocabulary's declared roles."""
    base, ontology = _ontology(ix)
    name = _namer(base, vocabulary)
    result = {'triples': ix.info['triples'], 'classes': _class_counts(ix, name, vocabulary.namespace)}
    hierarchy = {}
    for prop, child_is_subject in vocabulary.hierarchy:
        pid = ix.term_id(prop)
        if pid is None:
            continue
        holder_end = 'o' if child_is_subject else 's'
        holders = [r[0] for r in ix.db.execute(f'SELECT DISTINCT t.iri FROM edges e JOIN terms t ON t.id = e.{holder_end} WHERE e.p = ?', (pid,))]
        within = {}
        for holder in holders:
            shown = views.groups(ix, holder, prop, 'in' if child_is_subject else 'out', 0, None, views.DEPTH_LIMIT)
            within[name(holder)] = sorted(name(m['iri']) for m in shown['members'])
        hierarchy[name(prop)] = dict(sorted(within.items()))
    result['hierarchy'] = hierarchy
    type_id = ix.term_id(TYPE)
    record_ids = [i for i in (ix.term_id(c) for c in vocabulary.record) if i is not None]
    if record_ids and type_id is not None:
        marks = ','.join('?' * len(record_ids))
        first = ix.db.execute(f'SELECT min(t.iri) FROM edges e JOIN terms t ON t.id = e.s WHERE e.p = ? AND e.o IN ({marks})',
                              (type_id, *record_ids)).fetchone()[0]
        if first:
            relations, shown = _relations(ix, first, name)
            declared = set(vocabulary.provenance)
            provenance = {}
            for statement in shown['provenance']:
                if statement['predicate'] in declared:
                    provenance.setdefault(name(statement['predicate']), []).append(statement.get('value') or statement.get('iri'))
            result['node'] = {'id': name(first), 'relations': relations, 'shapes': sorted(name(s) for s in shown['shapes']),
                              'provenance': {k: sorted(v) for k, v in sorted(provenance.items())}}
    if ontology:
        result['ontology'] = ontology
    return result


def large_facts(ix, recipe: dict, vocabulary) -> dict:
    name = _namer(recipe['base'], vocabulary)
    relations, _ = _relations(ix, recipe['base'] + recipe['node'], name)
    holds = vocabulary.hierarchy[0][0]
    within = views.groups(ix, recipe['base'] + recipe['holder'], holds, 'out')
    return {'triples': ix.info['triples'], 'classes': _class_counts(ix, name, None),
            'members': {'cat:' + recipe['holder']: within['count']}, 'node': {'id': 'cat:' + recipe['node'], 'relations': relations}}


def declarations(pinned) -> dict:
    """Every declaration the kit holds, as ProntoView reads it: valid, or refused with the reason."""
    shown = {}
    for name in sorted(n for n in pinned.files if n == 'kit/declaration.json' or n.startswith('kit/declarations/')):
        key = name.removeprefix('kit/').removesuffix('.json')
        try:
            contract_module.declaration(json.loads(pinned.files[name]))
            shown[key] = {'valid': True}
        except contract_module.DeclarationError as exc:
            shown[key] = {'valid': False, 'reason': str(exc)}
    return shown


def _compare(label: str, expected, shown, failures: list):
    if expected != shown:
        failures.append({'check': label, 'kit': expected, 'shown': shown})


def _large_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with gzip.open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def read_edits(path: Path) -> dict:
    """An implementer's edit cases, checked against the contract's format (edits.schema.json) before any is sent."""
    cases = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(cases, dict) or not isinstance(cases.get('resource'), str) or not isinstance(cases.get('edits'), list) or not cases['edits']:
        raise ValueError('The edit cases name a resource and list at least one edit')
    for edit in cases['edits']:
        missing = {'name', 'operation', 'new', 'values', 'repeated', 'outcome'} - set(edit if isinstance(edit, dict) else {})
        if missing:
            raise ValueError(f'An edit case has no {", ".join(sorted(missing))}')
        outcome = edit['outcome']
        if not isinstance(outcome, dict) or not isinstance(outcome.get('accepted'), bool) or \
                (not outcome['accepted'] and not isinstance(outcome.get('refusal'), str)):
            raise ValueError(f'The outcome of {edit["name"]} says whether it is accepted, and if not, the refusal')
    return cases


def _edits(service: str, records: Path, cases: dict, cache: Path, failures: list) -> list[dict]:
    """Each edit case in order, sent through ProntoView's own server to the implementer's authoring service."""
    from .server import TOKEN_ENV, Authoring, Session, make_server
    authoring = Authoring(service, TOKEN_ENV)
    session = Session({}, cache, authoring, {'records:service': Path(records)})
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f'http://127.0.0.1:{server.server_port}'
    resource = '/v1/resources/' + cases['resource']
    results = []
    try:
        for edit in cases['edits']:
            _, before = authoring.call(resource)
            shown_before = session.indexes['records:service'].info['digest']
            body = json.dumps({'source': 'records:service', 'operation': edit['operation'], 'values': edit['values'],
                               'repeated': edit['repeated'], 'new': edit['new'], 'base_revision': before.get('revision', '')}).encode()
            request = Request(address + '/api/edit', data=body, method='POST', headers={
                'Content-Type': 'application/json', 'Origin': address, 'X-ProntoView-Token': session.token})
            try:
                with urlopen(request, timeout=120) as response:
                    answer = json.load(response)
            except HTTPError as exc:
                answer = json.load(exc)
            _, after = authoring.call(resource)
            if answer.get('accepted'):
                outcome = {'accepted': True}
                if 'counts' in edit['outcome']:
                    outcome['counts'] = {key: len(after.get('document', {}).get(key, [])) for key in edit['outcome']['counts']}
                if session.indexes['records:service'].info['digest'] == shown_before or after.get('revision') == before.get('revision'):
                    failures.append({'check': f'edit {edit["name"]}', 'kit': 'the new revision shown', 'shown': 'the old revision still shown'})
            else:
                outcome = {'accepted': False, 'refusal': answer.get('refusal') or answer.get('error')}
                if after.get('revision') != before.get('revision'):
                    failures.append({'check': f'edit {edit["name"]}', 'kit': 'refusal changes nothing', 'shown': 'the revision changed'})
            _compare(f'edit {edit["name"]}', edit['outcome'], outcome, failures)
            results.append({'name': edit['name'], 'outcome': outcome})
    finally:
        server.shutdown(); server.server_close()
    return results


def run(large: Path | None = None, service: str | None = None, records: Path | None = None, edits: Path | None = None,
        cache: Path | None = None, pinned=None) -> dict:
    pinned = pinned or contract_module.load()
    expected = pinned.expectations
    example = pinned.example
    cache = Path(cache) if cache else Path(tempfile.mkdtemp(prefix='prontoview-kit-index-'))
    failures, timings, skipped = [], {}, []
    for fixture in sorted(expected['fixtures']):
        folder = cache / 'fixtures'
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f'{fixture}.ttl'
        path.write_bytes(pinned.files[f'kit/fixtures/{fixture}.ttl'])
        started = time.perf_counter()
        ix = index_module.open_source(path, cache, example.shapes_turtle(), roles=example.roles)
        timings[f'index {fixture}'] = round(time.perf_counter() - started, 3)
        shown = facts(ix, example)
        for key in sorted(set(expected['fixtures'][fixture]) | set(shown)):
            _compare(f'fixture {fixture} {key}', expected['fixtures'][fixture].get(key), shown.get(key), failures)
        ix.close()
    read = declarations(pinned)
    for key in sorted(set(expected['declarations']) | set(read)):
        _compare(f'declaration {key}', expected['declarations'].get(key), read.get(key), failures)
    if large is not None:
        recipe = expected['large']
        _compare('large fixture digest', recipe['sha256'], _large_digest(Path(large)), failures)
        started = time.perf_counter()
        ix = index_module.open_source(Path(large), cache, example.shapes_turtle(), roles=example.roles)
        timings['index large'] = round(time.perf_counter() - started, 3)
        shown = large_facts(ix, recipe['recipe'], example)
        for key in ('triples', 'classes', 'members', 'node'):
            _compare(f'large {key}', recipe[key], shown[key], failures)
        ix.close()
    else:
        skipped.append('large fixture: give --large with the large.nt.gz published beside the contract')
    report = {'contract': pinned.version}
    implementer, results = [], []
    if service:
        from .server import TOKEN_ENV, Authoring
        status, body = Authoring(service, TOKEN_ENV).call('/v1/vocabulary')
        try:
            if status != 200:
                raise contract_module.DeclarationError(f'GET /v1/vocabulary answered {status}')
            report['vocabulary'] = contract_module.declaration(body).describe()
        except contract_module.DeclarationError as exc:
            failures.append({'check': 'service declaration', 'kit': f'a declaration in format {contract_module.FORMAT}', 'shown': str(exc)})
        if edits is not None and 'vocabulary' in report:
            results = _edits(service, Path(records), read_edits(edits), cache, failures)
    if not results:
        implementer.append('edits: an implementer runs its own edit cases with --service, --records and --edits')
    return dict(report, passed=not failures and not skipped, failures=failures, skipped=skipped, implementer=implementer,
                edits=results, timings_seconds=timings)
