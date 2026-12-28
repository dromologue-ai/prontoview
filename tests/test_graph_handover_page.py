"""New graphs, marks, changes handed over and databases, worked on the page (spec 017 GF-13 to GF-19), and the browser's own
list of changes held to the server's."""
import json
import os
import subprocess

import pyoxigraph as ox
import pytest

from prontoview import editing, handover
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session

from database_stand_in import StandIn
from graph_files import BOB, EX, FILES, FOAF_NAME, ONTOLOGY, T
from test_graph_handover import WHOLE, base, kept, revise, said, source  # noqa: F401  (base is a fixture)
from test_graph_page import ENDING, HERE, WRITTEN, drive, needs_browser, serve
from test_rules import ESBUILD
from test_site import host

SHOT = os.environ.get('PRONTOVIEW_SHOT', '')
CREW = 'https://example.org/the-crew'


def was_made(seen: dict):
    assert seen['hidden'] and seen['view'] == 'Data · Graph' and not seen['unsent'] and seen['errors'] == []
    assert 'does not comply with the ontology' in seen['added']      # a person needs a name, by the property the ontology says
    assert seen['refused'].startswith('Give the whole graph a full address')
    assert seen['about'] == 'Part of a graph' and 'Bea, harbour pilot' in seen['part'] and WHOLE in seen['part'] and seen['again'] is None
    assert seen['title'] == 'Your changes' and 'cy · label · “Cy”' in seen['listed'] and 'part of a larger' in seen['kept']
    assert seen['changes']['name'].endswith('-changes.ru') and 'never put the part in its place' in seen['changes']['text']


def holds(quads, subject, predicate, value):
    return any((q.subject.value, q.predicate.value, q.object.value) == (subject, predicate, value) for q in quads if isinstance(q.subject, ox.NamedNode))


@needs_browser
@pytest.mark.parametrize('form', ['Turtle', 'JSON-LD'])
def test_a_graph_is_made_marked_and_handed_over_in_the_browser_alone(tmp_path, form):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    server = host(ReadOnlyViewer({'terms': tmp_path / 'terms.ttl'}, tmp_path / 'cache'), None)
    url = f'http://127.0.0.1:{server.server_port}/pronto/viewer/'
    try:
        seen = drive('handover.cjs', url, 'make', form, '', SHOT)
    finally:
        server.shutdown(); server.server_close()
    was_made(seen)
    assert seen['asked'] == []
    name, text = seen['file']['name'], seen['file']['text']
    assert ENDING[name.rsplit('.', 1)[1]] == form and name.startswith('The-crew-part.'.lower())
    after = list(ox.parse(text.encode(), format=WRITTEN[form]))
    assert handover.marks(after) and holds(after, CREW + '#cy', editing.RDF_TYPE, T + 'Person') and holds(after, CREW + '#cy', T + 'sails', CREW + '#swan') and holds(after, CREW, handover.CONFORMS, 'https://example.org/terms')
    # What was handed over is what was done since the graph was made.
    store = ox.Store()
    store.update(seen['changes']['text'])
    assert set(store) < set(after) and {q.predicate.value for q in set(after) - set(store)} == {editing.RDF_TYPE, handover.TITLE, handover.CONFORMS}


@needs_browser
def test_a_graph_is_made_as_a_file_and_stays_marked(pinned, tmp_path):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    session = Session({'terms': tmp_path / 'terms.ttl'}, tmp_path / 'cache', contract=pinned, edit=True, workspace=tmp_path / 'made')
    server, url = serve(session)
    try:
        seen = drive('handover.cjs', url, 'make', 'TriG', 'file')
    finally:
        server.shutdown(); server.server_close()
    was_made(seen)
    path = tmp_path / 'made' / 'the-crew.trig'
    assert handover.marks(editing.read_bytes(path.read_bytes(), path)[0])
    assert seen['changes']['text'] == session.handover('the-crew')['update']


@needs_browser
@pytest.mark.parametrize('what', ['save', 'stale', 'empty'])
def test_a_graph_in_a_database_is_changed_on_the_page_and_saved_when_asked(base, pinned, tmp_path, what):  # noqa: F811
    if what == 'stale':     # somebody else, just before the change arrives
        base.before_change = lambda store: store.update(f'DELETE DATA {{ GRAPH <{WHOLE}> {{ <{BOB}> <{FOAF_NAME}> "Bob" }} }}')
    server, url = serve(kept(base, tmp_path, pinned, graph=EX + 'nothing' if what == 'empty' else WHOLE,
                             about={'harbour': {'kind': 'data'}} if what == 'empty' else None))
    before = base.holds()
    try:
        seen = drive('handover.cjs', url, what, '', '', SHOT if what == 'save' else '')
    finally:
        server.shutdown(); server.server_close()
    assert seen['before'] == [] and seen['about'] == 'Change to save' and seen['after'] != 'Change to save' and not seen['left'] and seen['errors'] == []
    assert base.address in seen['strip'] and 'Not saved to the database yet' in seen['strip']
    names = [q.object.value for q in base.holds() - before]
    if what == 'save':
        assert names == ['Robert'] and seen['listed'] == ['bob · name · “Robert”', 'bob · name · “Bob”']
    elif what == 'empty':
        assert names == ['Cy'] and {str(q.graph_name) for q in base.holds() - before} == {f'<{EX}nothing>'}
    else:
        assert names == [] and 'somebody has changed' in seen['stale'] and seen['armed'] == 'Drop them: press again'


DRIVER = """
import * as local from %s;
import { readFileSync } from 'node:fs';
const { name, text, changes } = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const { source } = await local.open(name, text), out = [];
for (const c of changes) {
  const { revision } = local.sources().find(s => s.name === source) && await local.answer(source, 'changes', {});
  const made = await local.change(source, c === 'undo' ? 'undo' : 'change', { base_revision: revision, ...c });
  const told = local.sources().find(s => s.name === source);
  out.push([made.accepted, made.refusal || '', told.part || null, told.unsent || null]);
}
const list = await local.handover(source).catch(e => ({ refusal: e.message }));
console.log(JSON.stringify({ out, list }));
"""


@pytest.mark.skipif(not ESBUILD.exists(), reason='needs the client build tools')
@pytest.mark.parametrize('name', ['harbour.ttl', 'harbour.trig'])
def test_the_browser_hands_over_what_the_server_does(pinned, tmp_path, name):
    (tmp_path / 'driver.mjs').write_text(DRIVER % json.dumps(str(HERE.parent / 'client/src/local.ts')))
    subprocess.run([str(ESBUILD), str(tmp_path / 'driver.mjs'), '--bundle', '--format=esm', '--platform=node', '--log-level=error',
                    '--banner:js=globalThis.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };', f'--outfile={tmp_path / "out.mjs"}'], check=True, timeout=60)
    where = {'graph': {'iri': EX + 'people'}} if name.endswith('trig') else {}
    in_ = lambda *a: {**said(*a), **where}  # noqa: E731
    odd = 'A "quoted"\nname\\ } ; DROP ALL\u2028\t'
    mark = [{**s, **where} if where else {k: v for k, v in s.items() if k != 'graph'} for s in handover.mark_statements(WHOLE, 'Bea', WHOLE + '-bea')]
    changes = [{'add': [in_(BOB, FOAF_NAME, odd)], 'remove': [in_(BOB, FOAF_NAME, 'Bob')]}, {'add': [in_(BOB, T + 'town', 'X')], 'remove': []}, 'undo',
               {'add': mark, 'remove': []}, {'add': [], 'remove': [mark[0]]}, {'add': [], 'remove': [mark[2]]},
               {'add': [in_(BOB, T + 'town', 'Y')], 'remove': []}, {'add': [], 'remove': [in_(BOB, T + 'town', 'Y')]}]
    (tmp_path / 'in.json').write_text(json.dumps({'name': name, 'text': FILES[name], 'changes': changes}))
    run = subprocess.run(['node', str(tmp_path / 'out.mjs'), str(tmp_path / 'in.json')], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    told = json.loads(run.stdout)
    (tmp_path / name).write_text(FILES[name])
    session = Session({'harbour': tmp_path / name}, tmp_path / 'cache', contract=pinned, edit=True)
    for change, (accepted, refusal, part, unsent) in zip(changes, told['out']):
        try:
            if change == 'undo':
                session.undo('harbour', session.changes('harbour')['revision'])
            else:
                revise(session, change['add'], change['remove'])
            assert accepted, refusal
        except editing.EditError as exc:
            assert not accepted and str(exc) == refusal
        about = source(session)
        assert (about.get('part'), about.get('unsent')) == (part, unsent)
    mine, key = session.handover('harbour'), lambda s: json.dumps(s, sort_keys=True)
    assert [sorted(map(key, told['list'][k])) for k in ('add', 'remove')] == [sorted(map(key, mine[k])) for k in ('add', 'remove')]
    before = ox.Store()
    before.load(FILES[name].encode(), WRITTEN[ENDING[name.rsplit('.', 1)[1]]], base_iri=(tmp_path / name).as_uri())
    after = []
    for text in (mine['update'], told['list']['update']):
        store = ox.Store()
        store.extend(before)
        store.update(text)
        after.append(set(store))
    assert after[0] == after[1] != set(before)
