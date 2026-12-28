"""A graph file worked on the page as a person works it (spec 017): on a file through the local server, and on a draft in
the browser alone. What the file then says is judged statement by statement, with everything not changed still there."""
import json
import os
from pathlib import Path
import subprocess
import threading

import pyoxigraph as ox
import pytest

from prontoview import editing
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session, make_server

from graph_files import ADA, BOB, EX, FILES, FOAF_NAME, ONTOLOGY, SHIP, T
from test_page import node_playwright
from test_rules import ESBUILD
from test_site import host

HERE = Path(__file__).resolve().parent
TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
WRITTEN = {'Turtle': ox.RdfFormat.TURTLE, 'TriG': ox.RdfFormat.TRIG, 'N-Triples': ox.RdfFormat.N_TRIPLES,
           'N-Quads': ox.RdfFormat.N_QUADS, 'JSON-LD': ox.RdfFormat.JSON_LD}
ENDING = {'ttl': 'Turtle', 'trig': 'TriG', 'nt': 'N-Triples', 'nq': 'N-Quads', 'jsonld': 'JSON-LD'}
needs_browser = pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')


def meaning(quads) -> set:
    """The statements, with the things that have no name called the same whatever the file calls them, and each number by its value."""
    held = ox.Dataset(quads)
    held.canonicalize(ox.CanonicalizationAlgorithm.UNSTABLE)
    return {(str(q.subject), q.predicate.value, f'{float(q.object.value)}' if q.predicate.value == T + 'tonnes' else str(q.object).lower(), str(q.graph_name)) for q in held}


def worked(name: str, base: str) -> set:
    """What the file must say after everything tests/browser/graph.cjs does to it, made from what it said before."""
    n = ox.NamedNode
    before = list(ox.parse(FILES[name].encode(), format=WRITTEN[ENDING[Path(name).suffix[1:]]], base_iri=base))
    where = next(q.graph_name for q in before if q.subject == n(ADA))
    kept = [q for q in before if q.subject != n(BOB) and not isinstance(q.subject, ox.BlankNode) and not isinstance(q.object, ox.BlankNode)
            and not (q.subject == n(ADA) and q.predicate == n(FOAF_NAME))]
    grace = n(EX + 'grace')
    return meaning(kept + [
        ox.Quad(n(ADA), n(FOAF_NAME), ox.Literal('Ada Lovelace', language='en-gb'), where),
        ox.Quad(n(ADA), n(T + 'bornOn'), ox.Literal('1815-12-10', datatype=n('http://www.w3.org/2001/XMLSchema#date')), where),
        ox.Quad(n(ADA), n(T + 'knows'), grace, where), ox.Quad(grace, n(TYPE), n(T + 'Person'), where),
        ox.Quad(grace, n(FOAF_NAME), ox.Literal('Grace', language='en-gb'), where), ox.Quad(grace, n(T + 'sails'), n(SHIP), where)])


def drive(script: str, *args) -> dict:
    run = subprocess.run(['node', str(HERE / 'browser' / script), *map(str, args)], capture_output=True, text=True, timeout=180,
                         env=dict(os.environ, NODE_PATH=node_playwright()))
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout.strip().splitlines()[-1])


def serve(session):
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_port}/?token={session.token}'


def was_seen(seen: dict, graphed: bool, checked: bool):
    """What the page showed on the way, alike for a file and for a draft."""
    assert seen['view'] == 'Data · Graph'
    assert seen['held'] == [True, True], 'a drawing made again lost the place of the keyboard'
    assert [n for n in seen['nodes'] if n.startswith(('Ada', 'Bob', 'Swan', 'Thing'))] == [
        'Ada, Person, in focus', 'Bob, Person', 'Swan, Ship', 'Thing (no name, b1), of no class']
    assert {'Ada sails Swan', 'Ada address Thing (no name, b1)', 'Bob knows Ada'} < set(seen['lines'])
    # The words beside the drawing say everything in it.
    assert all(any(t.startswith(said) for t in seen['twin']) for said in seen['nodes'] + seen['lines'])
    tail = ' in the graph people' if graphed else ''
    assert seen['statements'] == [f'{s}{tail}' for s in ('type: Person', 'name: Ada', 'address: Thing (no name, b1)', 'sails: Swan')]
    # Planted: a day that is no date is refused in the form, and a property the ontology does not define is told.
    assert seen['refused'].startswith('This is not a date')
    assert ('1 thing does not comply with the ontology' in seen['added']) == checked
    assert seen['warning'] == 'This removes 3 statements about it.'


@needs_browser
@pytest.mark.parametrize('name', sorted(FILES))
def test_a_graph_file_is_worked_on_the_page_and_saved_with_the_rest_as_it_was(pinned, tmp_path, name):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    path = tmp_path / name
    path.write_text(FILES[name])
    session = Session({'harbour': path, 'terms': tmp_path / 'terms.ttl'}, tmp_path / 'cache', contract=pinned, edit=True)
    server, url = serve(session)
    try:
        seen = drive('graph.cjs', url, os.environ.get('PRONTOVIEW_SHOT', ''))
    finally:
        server.shutdown(); server.server_close()
    was_seen(seen, name in ('harbour.trig', 'harbour.nq', 'harbour.jsonld'), True)
    assert seen['errors'] == []
    expected = worked(name, path.as_uri())
    after = editing.read_bytes(path.read_bytes(), path)[0]
    assert meaning(after) == expected
    # Planted: the same comparison sees one statement more, and one fewer.
    assert meaning(list(after)[1:]) != expected != meaning([*after, ox.Quad(ox.NamedNode(ADA), ox.NamedNode(FOAF_NAME), ox.Literal('A'))])
    # Every line that says nothing of what was changed is there as it was written, its remarks and spacing with it.
    text = path.read_text()
    for line in FILES[name].splitlines():
        if not any(word in line for word in ('ada', 'bob', 'Ada', 'Bob', 'Leith', '_:home')):
            assert line.rstrip(' ,}') in text, line
    # Opened again from nothing, the edit is there.
    again = Session({'harbour': path}, tmp_path / 'again', contract=pinned)
    assert again.answer('term', {'source': 'harbour', 'iri': ADA})['label'] == 'Ada Lovelace'
    with pytest.raises(KeyError):
        again.answer('term', {'source': 'harbour', 'iri': BOB})


@needs_browser
@pytest.mark.parametrize('name, ontology, formats', [
    ('harbour.ttl', True, ['Turtle', 'N-Triples', 'TriG', 'N-Quads', 'JSON-LD']),
    ('harbour.trig', False, ['TriG', 'N-Quads', 'JSON-LD']), ('harbour.jsonld', True, ['JSON-LD', 'TriG', 'N-Quads'])])
def test_a_draft_is_worked_in_the_browser_and_downloaded_in_each_format(tmp_path, name, ontology, formats):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    path = tmp_path / name
    path.write_text(FILES[name])
    server, url = serve(Session({'terms': tmp_path / 'terms.ttl'} if ontology else {}, tmp_path / 'cache'))
    try:
        seen = drive('graph.cjs', url, '', path, *formats)
    finally:
        server.shutdown(); server.server_close()
    was_seen(seen, name != 'harbour.ttl', ontology)
    # A property the ontology does not define is asked for once, and the answer kept.
    assert len(seen['errors']) <= ontology and all('bornOn' in e for e in seen['errors']), seen['errors']
    assert path.read_text() == FILES[name], 'a draft never touches the file it came from'
    assert [ENDING[n.split('.')[-1]] for n in seen['downloads']] == formats
    for file, text in seen['downloads'].items():
        how = ENDING[file.split('.')[-1]]
        # A format that can say it keeps the file's own address as the file wrote it, so it reads alike from anywhere.
        base = 'https://elsewhere.example/copy.ttl' if how in ('Turtle', 'TriG', 'JSON-LD') else 'file:///' + name
        assert meaning(ox.parse(text.encode(), format=WRITTEN[how], base_iri=base)) == worked(name, base), how


@needs_browser
def test_a_hosted_graph_is_only_read_and_a_draft_is_checked_against_the_ontology_it_names(tmp_path):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    path = tmp_path / 'harbour.ttl'
    path.write_text(FILES['harbour.ttl'].replace('foaf:name "Bob" ; ', 't:rank 3 ; '))
    server = host(ReadOnlyViewer({'harbour-hosted': path}, tmp_path / 'cache'), 'secret')
    try:
        seen = drive('graph-named.cjs', f'http://127.0.0.1:{server.server_port}/pronto/viewer/', path, tmp_path / 'terms.ttl', 'secret')
    finally:
        server.shutdown(); server.server_close()
    assert seen['hosted']['view'] == 'Data · Graph' and seen['hosted']['nodes'] and seen['hosted']['forms'] == 0
    assert seen['alone']['forms'] > 0 and seen['alone']['offered'] == 0 and 'https://example.org/terms' in seen['alone']['said']
    assert 'rank' not in seen['alone']['said']
    assert seen['button'] == 'Check it against Harbour terms'
    assert 'Properties the ontology does not define: rank' in seen['after']
    assert seen['methods'] == [] and seen['errors'] == []


DRIVER = """
import * as local from %s;
import { readFileSync } from 'fs';
const { files, asks } = JSON.parse(readFileSync(process.argv[2], 'utf8')), out = {};
for (const [name, text] of files) {
  const made = await local.open(name, text, '', null, local.sources());
  if (!made.accepted) throw new Error(made.refusal);
  if (name === 'terms.ttl') continue;
  const source = local.sources().find(s => s.name === made.source);
  out[name] = { source, answers: asks.map(([path, q]) => local.answer(made.source, path, q)) };
}
console.log(JSON.stringify(out));
"""


def said(quads: list) -> list:
    """What a removal takes, in one form: the server names a thing with no name by its label, the page by its address."""
    def part(p):
        return '_:' + p['blank'] if 'blank' in p else p.get('iri') or (float(p['value']) if p['value'][:1].isdigit() else p['value'], p.get('language'))
    return sorted(str([part(q[k]) for k in ('subject', 'predicate', 'object')]) + str(q.get('graph')) for q in quads)


@pytest.mark.skipif(not ESBUILD.exists(), reason='needs the client build tools')
def test_the_page_answers_for_a_draft_as_the_server_answers_for_the_file(tmp_path):
    """The browser has its own reader of a graph; for the same file, it must draw, offer, remove and tabulate alike."""
    (tmp_path / 'driver.mjs').write_text(DRIVER % json.dumps(str(HERE.parent / 'client/src/local.ts')))
    shim = 'globalThis.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };'
    subprocess.run([str(ESBUILD), str(tmp_path / 'driver.mjs'), '--bundle', '--format=esm', '--platform=node', '--log-level=error',
                    f'--banner:js={shim}', f'--outfile={tmp_path / "out.mjs"}'], check=True, timeout=60)
    things = [ADA, BOB, SHIP, '_:b1']
    asks = [('diagram', {'perspective': 'data', 'limit': 80}), ('diagram', {'perspective': 'data', 'iri': '_:b1', 'limit': 80}), ('search', {'offered': 1}),
            ('search', {'q': '', 'columns': 1, 'class': T + 'Person', 'offset': 0, 'limit': 100}), ('term', {'iri': 'x:none', 'removal': 1}),
            *(('term', {'iri': i}) for i in things), *(('term', {'iri': i, 'removal': 1}) for i in things)]
    names = [n for n in FILES if n != 'harbour.jsonld']     # the page reads JSON-LD with a part it loads, tried in the browser above
    (tmp_path / 'in.json').write_text(json.dumps({'files': [['terms.ttl', ONTOLOGY], *([n, FILES[n]] for n in names)], 'asks': asks}))
    run = subprocess.run(['node', str(tmp_path / 'out.mjs'), str(tmp_path / 'in.json')], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    told = json.loads(run.stdout)
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    for name in names:
        path = tmp_path / name
        path.write_text(FILES[name])
        session = Session({'harbour': path, 'terms': tmp_path / 'terms.ttl'}, tmp_path / name.replace('.', '-'), edit=True)
        about, there = next(s for s in session.describe()['sources'] if s['name'] == 'harbour'), told[name]['source']
        assert (about['kind'], about['graphed'], about.get('graphs')) == (there['kind'], there['graphed'], there.get('graphs'))
        assert there['ontology'] == 'draft:harbour-terms' and about['ontology'] == 'terms'
        for (path_, q), browser in zip(asks, told[name]['answers']):
            server = session.answer(path_, {'source': 'harbour', **{k: str(v) for k, v in q.items()}})
            if path_ == 'diagram':
                here = lambda d: json.loads(json.dumps(d).replace(path.as_uri(), f'file:///{name}'))  # noqa: E731
                assert here(server)['nodes'] == browser['nodes'] and here(server)['edges'] == browser['edges'], (name, q)
            elif 'offered' in q:
                pick = lambda o: ([(p['iri'], p['label'], p['leads_to']) for p in o['properties']], o['classes'])  # noqa: E731
                assert pick(server) == pick(browser), name
            elif 'columns' in q:
                assert (server['columns'], server['rows']) == (browser['columns'], browser['rows']), name
            elif 'removal' in q:
                assert said(server['remove']) == said(browser['remove']), (name, q)
                assert all(server[k] == browser[k] for k in ('about', 'leading', 'within', 'listed')), (name, q)
            else:
                same = lambda t: sorted(str((s['predicate'], s.get('iri'), s.get('label'), s.get('graph'))) for s in t['statements'])  # noqa: E731
                assert same(server) == same(browser) and server['label'] == browser['label'], (name, q)
                assert [p['message'] for p in server['conformance']['problems']] == [p['message'] for p in browser['conformance']['problems']], (name, q)
