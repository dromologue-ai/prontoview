"""Graph files opened, shown, edited and saved in open formats (spec 017): in each format the edit is there when the
file is opened again, and every byte the edit does not concern is the byte that was there."""
import difflib
import json
from pathlib import Path
import random
import threading

import pyoxigraph as ox
import pytest

from prontoview import editing, jsonld, patch
from prontoview.mcp_server import Tools
from prontoview.server import Session, make_server

from graph_files import ADA, BOB, EX, FILES, FOAF_NAME, ONTOLOGY, SHIP, T, random_jsonld, random_turtle
from test_server import call

NAMED = {'harbour.trig', 'harbour.nq', 'harbour.jsonld'}
PEOPLE, SHIPS = EX + 'people', EX + 'ships'


def said(s, p, o, graph=...):
    out = {'subject': {'iri': s}, 'predicate': {'iri': p}, 'object': o if isinstance(o, dict) else {'value': o}}
    return out if graph is ... else dict(out, graph=graph and {'iri': graph})


@pytest.fixture(params=sorted(FILES))
def opened(request, pinned, tmp_path):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    path = tmp_path / request.param
    path.write_bytes(FILES[request.param].encode())
    return Session({'harbour': path, 'terms': tmp_path / 'terms.ttl'}, tmp_path / 'cache', contract=pinned, edit=True), path


def quads(path):
    return editing.read_bytes(path.read_bytes(), path)[0]


def moved(before: str, after: str) -> list[str]:
    """The pieces of the old text that are gone from the new, and those that came."""
    match = difflib.SequenceMatcher(None, before, after, autojunk=False)
    return [(before[a:b], after[c:d]) for how, a, b, c, d in match.get_opcodes() if how != 'equal']


# GF-01, GF-03: opening

def test_every_format_opens_as_the_same_graph(opened):
    session, path = opened
    about = next(s for s in session.describe()['sources'] if s['name'] == 'harbour')
    assert about['kind'] == 'data' and about['file_editable'] and about['format'] == path.suffix[1:]
    assert about['graphed'] == (path.name in NAMED)
    assert about.get('graphs', []) == ([PEOPLE, SHIPS] if path.name in NAMED else [])
    rows = session.answer('search', {'source': 'harbour', 'columns': '1', 'class': T + 'Person'})['rows']
    assert [(r['iri'], r['label']) for r in rows] == [(ADA, 'Ada'), (BOB, 'Bob')]
    assert [r['iri'] for r in session.answer('search', {'source': 'harbour', 'q': 'swan'})['results']] == [SHIP]


def test_a_thing_with_no_name_is_a_node_that_can_be_opened_and_followed(opened):
    session, path = opened
    ada = session.answer('term', {'source': 'harbour', 'iri': ADA})
    home = next(s for s in ada['statements'] if s['predicate'] == T + 'address')
    assert home['iri'].startswith('_:') and 'no name' in home['label']
    there = session.answer('term', {'source': 'harbour', 'iri': home['iri'], 'page': '1'})
    assert [s['value'] for s in there['statements']] == ['Leith'] and there['page']['linked'][0]['gatherings'][0]['items'][0]['iri'] == ADA
    for view in ('focus', 'children', 'map'):
        session.answer(view, {'source': 'harbour', 'iri': home['iri']})
    if path.name in NAMED:
        assert home['graph'] == PEOPLE
    # Its owner sees the blank nodes of an ontology only as the rules they make up, never as items.
    assert session.answer('overview', {'source': 'terms'})['layers']['data'] == 0


# GF-05: the graph drawn

def test_the_graph_has_each_item_its_classes_and_each_relationship_once(opened):
    session, _ = opened
    drawn = session.answer('diagram', {'source': 'harbour', 'perspective': 'data', 'iri': ADA})
    nodes = {n['iri']: n for n in drawn['nodes']}
    assert drawn['complete'] and nodes[ADA]['focus'] and nodes[ADA]['element'] == 'item'
    assert [c['label'] for c in nodes[ADA]['classes']] == ['Person'] and [c['label'] for c in nodes[SHIP]['classes']] == ['Ship']
    home = next(i for i in nodes if i.startswith('_:'))
    lines = {(e['from'], e['label'], e['to']) for e in drawn['edges']}
    assert {(ADA, 'sails', SHIP), (BOB, 'knows', ADA), (ADA, 'address', home)} <= lines and len(lines) == len(drawn['edges']) == 4
    few = session.answer('diagram', {'source': 'harbour', 'perspective': 'data', 'iri': ADA, 'limit': '1'})
    assert len(few['nodes']) == 5 or not few['complete']


# GF-06, GF-08: editing

def test_an_edit_is_there_when_the_file_is_opened_again_and_every_other_byte_is_as_it_was(opened, pinned, tmp_path):
    session, path = opened
    before, was = path.read_text(), quads(path)
    done = session.change('harbour', session.revision_of('harbour'), [
        said(ADA, FOAF_NAME, 'Ada L.'), said(ADA, T + 'knows', {'iri': BOB}),
        said(SHIP, T + 'built', {'value': '1901', 'datatype': 'http://www.w3.org/2001/XMLSchema#gYear'}),
    ], [said(BOB, T + 'knows', {'iri': ADA})])
    assert not done['whole'] and (done['added'], done['removed']) == (3, 1)
    after = path.read_text()
    graph = lambda g: ox.NamedNode(g) if path.name in NAMED else ox.DefaultGraph()  # noqa: E731
    gone = ox.Quad(ox.NamedNode(BOB), ox.NamedNode(T + 'knows'), ox.NamedNode(ADA), graph(PEOPLE))
    come = [ox.Quad(ox.NamedNode(ADA), ox.NamedNode(FOAF_NAME), ox.Literal('Ada L.'), graph(PEOPLE)),
            ox.Quad(ox.NamedNode(ADA), ox.NamedNode(T + 'knows'), ox.NamedNode(BOB), graph(PEOPLE)),
            ox.Quad(ox.NamedNode(SHIP), ox.NamedNode(T + 'built'), ox.Literal('1901', datatype=ox.NamedNode('http://www.w3.org/2001/XMLSchema#gYear')), graph(SHIPS))]
    assert gone in was and editing.same(quads(path), [q for q in was if q != gone] + come)
    # What went is only the statement taken out, and nothing of the writer's own layout, remarks or ways of writing moved.
    out = ''.join(a for a, _ in moved(before, after))
    assert 'knows' in out and len(out) < 220, out
    for kept in ('This remark must stay', 'spaced as its writer likes it', "'Ada'@en-GB", '# sails, too', '1.50', '0012', '# one statement to a line',
                 '{"@value": "Ada", "@language": "en-GB"}', '[ 1.50, 12'):
        assert (kept in before) == (kept in after), kept
    fresh = Session({'harbour': path}, tmp_path / 'other', contract=pinned)
    names = {s.get('value') for s in fresh.answer('term', {'source': 'harbour', 'iri': ADA})['statements'] if s['predicate'] == FOAF_NAME}
    assert names == {'Ada', 'Ada L.'}
    back = session.undo('harbour', done['revision'])
    assert path.read_text() == before and back['undid'] == 1


def test_a_node_is_added_and_removed_with_what_leads_to_it(opened):
    session, path = opened
    before, was = path.read_text(), quads(path)
    eve = EX + 'eve'
    where = {'graph': {'iri': PEOPLE}} if path.name in NAMED else {}
    done = session.change('harbour', session.revision_of('harbour'), [
        dict(said(eve, editing.RDF_TYPE, {'iri': T + 'Person'}), **where), dict(said(eve, FOAF_NAME, 'Eve'), **where),
        said(BOB, T + 'knows', {'iri': eve})], [])
    assert done['checks'] == [] and session.answer('term', {'source': 'harbour', 'iri': eve})['label'] == 'Eve'
    if path.name in NAMED:
        assert {q.graph_name.value for q in quads(path) if q.subject.value == eve} == {PEOPLE}
    told = session.answer('term', {'source': 'harbour', 'iri': eve, 'removal': '1'})
    assert (told['about'], told['leading'], told['within']) == (2, 1, 0)
    session.change('harbour', done['revision'], [], told['remove'])
    assert editing.same(quads(path), was)
    # A thing with no name goes with the only node that leads to it; the ship, which has a name, stays.
    told = session.answer('term', {'source': 'harbour', 'iri': ADA, 'removal': '1'})
    assert (told['about'], told['leading'], told['within']) == (4, 1, 1)
    done = session.change('harbour', session.revision_of('harbour'), [], told['remove'])
    assert not done['whole'] and 'Leith' not in path.read_text() and 'Swan' in path.read_text() and 'Ada' not in path.read_text()
    session.undo('harbour', done['revision'])
    assert editing.same(quads(path), was) and 'Leith' in path.read_text()
    assert before.count('\n') - path.read_text().count('\n') in range(-3, 3)


def test_a_thing_with_no_name_is_edited_where_it_stands_and_followed_when_its_place_changes(opened):
    session, path = opened
    home = next(s['iri'] for s in session.answer('term', {'source': 'harbour', 'iri': ADA})['statements'] if s['predicate'] == T + 'address')
    done = session.change('harbour', session.revision_of('harbour'), [said(home, T + 'town', 'Hull')], [said(home, T + 'town', 'Leith')])
    assert not done['whole'] and 'Hull' in path.read_text() and 'Leith' not in path.read_text()
    with pytest.raises(editing.EditError, match='Nothing without a name'):
        session.change('harbour', done['revision'], [said('_:b99', T + 'town', 'Hull')], [])


def test_a_things_new_place_is_told_when_an_edit_renames_it():
    a, b, p = ox.BlankNode('b1'), ox.BlankNode('b2'), ox.NamedNode('x:p')
    old = [ox.Quad(a, p, ox.Literal('one')), ox.Quad(b, p, ox.Literal('two'))]
    new = [ox.Quad(a, p, ox.Literal('two')), ox.Quad(b, p, ox.Literal('one'))]
    assert editing.followed(old, new) == {'_:b1': '_:b2', '_:b2': '_:b1'}
    twins = [ox.Quad(a, p, ox.Literal('one')), ox.Quad(b, p, ox.Literal('one'))]
    assert editing.followed(twins, twins) == {}


def test_a_file_that_cannot_hold_graphs_refuses_one_and_a_wrong_graph_removes_nothing(opened):
    session, path = opened
    before = path.read_bytes()
    if path.name in NAMED:
        with pytest.raises(editing.EditError, match='Not in the file'):
            session.change('harbour', session.revision_of('harbour'), [], [said(BOB, FOAF_NAME, 'Bob', SHIPS)])
    else:
        with pytest.raises(editing.EditError, match='cannot hold named graphs'):
            session.change('harbour', session.revision_of('harbour'), [said(BOB, FOAF_NAME, 'Rob', SHIPS)], [])
    assert path.read_bytes() == before


def test_an_item_form_changes_a_graph_file_in_the_items_own_graph(opened):
    session, path = opened
    session.item_change('harbour', BOB, session.revision_of('harbour'), {FOAF_NAME: ['Robert']})
    now = [q for q in quads(path) if q.subject.value == BOB and q.predicate.value == FOAF_NAME]
    assert [(q.object.value, isinstance(q.graph_name, ox.NamedNode)) for q in now] == [('Robert', path.name in NAMED)]
    with pytest.raises(editing.EditError, match='A person needs a name'):
        session.item_change('harbour', BOB, session.revision_of('harbour'), {FOAF_NAME: []})


# GF-09, GF-10: the ontology a graph names

def test_a_graph_is_mapped_onto_the_ontology_it_names_and_an_edit_that_breaks_it_is_told(opened, pinned, tmp_path):
    session, path = opened
    about = {s['name']: s for s in session.describe()['sources']}
    assert about['harbour']['ontology'] == 'terms' and about['harbour']['names'] == [{'iri': 'https://example.org/terms', 'source': 'terms'}]
    done = session.change('harbour', session.revision_of('harbour'), [said(ADA, T + 'shoe', '39')], [
        s for s in session.answer('term', {'source': 'harbour', 'iri': ADA, 'removal': '1'})['remove'] if s['predicate']['iri'] == FOAF_NAME])
    assert [(c['iri'], [p['message'] for p in c['problems']]) for c in done['checks']] == [
        (ADA, ['A person needs a name', 'shoe is not defined in the ontology'])]
    assert session.change('harbour', done['revision'], [said(ADA, FOAF_NAME, 'Ada')], [said(ADA, T + 'shoe', '39')])['checks'] == []
    # The person may take the mapping away, and it stays away; with the ontology not open, it is named and nothing is fetched.
    session.map('harbour', '')
    session._map_named()
    assert session.about['harbour'].get('ontology') is None
    alone = Session({'harbour': path}, tmp_path / 'alone', contract=pinned).describe()['sources'][0]
    assert alone['ontology'] is None and alone['names'] == [{'iri': 'https://example.org/terms', 'source': None}]


# GF-08: any file, any edit

def changed_at_random(seed: int, found: list) -> tuple[list, list]:
    """A few statements to take out, a list always with the statement that leads to it, and a few to put in."""
    r = random.Random(seed)
    cells = {q.subject for q in found if q.predicate.value == editing.RDF + 'rest'}
    pool = [q for q in dict.fromkeys(found) if q.subject not in cells and not isinstance(q.object, ox.BlankNode)]
    remove = r.sample(pool, min(len(pool), r.randint(0, 3)))
    add = [ox.Quad(q.subject, ox.NamedNode(r.choice(['http://ex/new', FOAF_NAME])), ox.Literal(f'new {n}; "quoted" # not a remark'), q.graph_name)
           for n, q in enumerate(r.sample(pool, min(len(pool), r.randint(1, 2))))]
    return add, [q for q in remove if q not in add]


@pytest.mark.parametrize('name', ['any.ttl', 'any.trig', 'any.jsonld'])
def test_random_changes_to_random_files_say_what_was_asked(tmp_path, name):
    path = tmp_path / name
    fmt, way = editing.format_of(path), jsonld if name.endswith('jsonld') else patch
    changed = 0
    for seed in range(250):
        text = random_jsonld(seed) if way is jsonld else random_turtle(seed, name.endswith('trig'))
        found = editing.read_bytes(text.encode(), path)[0]
        add, remove = changed_at_random(seed, found)
        if not add:
            continue
        made = way.patch(text, found, add, remove, path.as_uri(), fmt)
        assert editing.same(editing.read_bytes(made.encode(), path)[0], [q for q in found if q not in set(remove)] + add), text
        changed += 1
    assert changed > 200


def test_the_walk_of_the_text_gives_the_statements_in_the_parsers_own_order():
    """The patch is only as good as this order, which belongs to the parser: a new version that changes it is found here."""
    for seed in range(600):
        text, graphs = random_turtle(seed, seed % 2 == 1), seed % 2 == 1
        found = editing.named(ox.parse(text.encode(), format=ox.RdfFormat.TRIG if graphs else ox.RdfFormat.TURTLE))[0]
        patch._Reader(text).read(graphs).meet(found)
    with pytest.raises(patch.CannotPatch, match='disagree'):     # planted: two statements given the other way round
        text = '<x:a> <x:p> <x:b> , <x:c> . <x:b> <x:p> <x:a> .'
        found = list(ox.parse(text.encode(), format=ox.RdfFormat.TURTLE))
        patch._Reader(text).read(False).meet([found[0], found[2], found[1]])


def test_a_change_that_the_text_does_not_say_is_never_saved(tmp_path, monkeypatch):
    """Planted: a patch that loses a statement. Turtle falls back to its normal form and says so; JSON-LD is left alone."""
    for name in ('harbour.trig', 'harbour.jsonld'):
        path = tmp_path / name
        path.write_text(FILES[name])
        was, before = quads(path), path.read_bytes()
        monkeypatch.setattr(jsonld if name.endswith('jsonld') else patch, 'patch', lambda original, *_: original)
        file = editing.EditableFile(path, tmp_path / 'history')
        if name.endswith('jsonld'):
            with pytest.raises(editing.EditError, match='nothing was changed'):
                file.apply(file.revision(), [said(BOB, FOAF_NAME, 'Rob')], [])
            assert path.read_bytes() == before and file.changes() == []
        else:
            done = file.apply(file.revision(), [said(BOB, FOAF_NAME, 'Rob')], [])
            assert done['whole'] and len(quads(path)) == len(was) + 1 and b'# Two graphs' not in path.read_bytes()
            file.undo(done['revision'])
            assert path.read_bytes() == before


def test_a_remote_context_is_not_fetched(tmp_path):
    path = tmp_path / 'far.jsonld'
    path.write_text(json.dumps({'@context': 'https://example.org/context.jsonld', '@id': ADA, 'name': 'Ada'}))
    with pytest.raises(editing.EditError, match='cannot be read'):
        editing.read_bytes(path.read_bytes(), path)


def test_the_page_can_ask_and_change_over_http_and_a_hosted_view_cannot(pinned, tmp_path):
    path = tmp_path / 'harbour.trig'
    path.write_text(FILES['harbour.trig'])
    for writes in (True, False):
        session = Session({'harbour': path}, tmp_path / 'cache', contract=pinned, edit=writes, read_only=not writes)
        server = make_server(session)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}'
        headers = {'Cookie': 'prontoview=' + session.token, 'X-ProntoView-Token': session.token, 'Origin': base, 'Content-Type': 'application/json'}
        before = path.read_bytes()
        try:
            body = json.dumps({'source': 'harbour', 'base_revision': editing.revision(path), 'add': [said(BOB, FOAF_NAME, 'Rob')], 'remove': []}).encode()
            status, _, answer = call(base + '/api/change', headers, body, 'POST')
            assert (status == 200) == writes and (path.read_bytes() != before) == writes, answer
        finally:
            server.shutdown(); server.server_close()


def test_every_format_of_the_specification_is_covered():
    assert {Path(n).suffix for n in FILES} | {'.json'} == set(editing.EDITABLE)


def test_a_form_that_is_only_read_is_never_written(pinned, tmp_path):
    """RDF/XML and N3 open and are shown; the file is not among those that can be changed."""
    good = {'harbour.rdf': '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:f="http://xmlns.com/foaf/0.1/">'
                           f'<rdf:Description rdf:about="{ADA}"><f:name>Ada</f:name></rdf:Description></rdf:RDF>',
            'harbour.n3': f'<{ADA}> <{FOAF_NAME}> "Ada" .'}
    for name, text in good.items():
        path = tmp_path / name
        path.write_text(text)
        session = Session({'harbour': path}, tmp_path / 'cache', contract=pinned, edit=True)
        assert session.answer('term', {'source': 'harbour', 'iri': ADA})['label'] == 'Ada'
        assert not session.describe()['sources'][0]['file_editable']
        with pytest.raises(editing.EditError, match='not open for editing'):
            session.change('harbour', '', [said(BOB, FOAF_NAME, 'Bob')], [])
        assert path.read_text() == text


def test_the_forms_offer_what_the_data_uses_and_the_ontology_defines(opened):
    session, _ = opened
    told = session.answer('search', {'source': 'harbour', 'offered': '1'})
    offered = {p['iri']: (p['label'], p['leads_to']) for p in told['properties']}
    assert offered[T + 'sails'] == ('sails', 'thing') and offered[FOAF_NAME] == ('name', 'value') and offered[T + 'town'] == ('town', 'value')
    # Nothing of how an ontology or a rule is written is offered for a thing of the data.
    assert not [i for i in offered if i.startswith(('http://www.w3.org/ns/shacl#', 'http://www.w3.org/2002/07/owl#', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'))]
    assert [c['label'] for c in told['classes']] == ['Person', 'Ship']


def test_a_remark_before_what_is_removed_stays(tmp_path):
    """A remark stays wherever it stands, but for one that ends the line of what goes."""
    text = f"""<{ADA}> <{FOAF_NAME}> "Ada" ; # as she signs; mostly
   # her ship
   <{T}sails> <{SHIP}> ; # since May
   # her towns
   <{T}town> "Leith" , # north, by the sea
     "Hull" .
"""
    going = {'name': said(ADA, FOAF_NAME, 'Ada'), 'sails': said(ADA, T + 'sails', {'iri': SHIP}), 'Leith': said(ADA, T + 'town', 'Leith'), 'Hull': said(ADA, T + 'town', 'Hull')}
    lost = {'name': ['# as she signs; mostly'], 'sails': ['# since May'], 'Leith': ['# north, by the sea'], 'Hull': []}
    remarks = ['# as she signs; mostly', '# her ship', '# since May', '# her towns', '# north, by the sea']
    for n, (what, one) in enumerate(going.items()):
        path = tmp_path / f'{n}.ttl'
        path.write_text(text)
        file = editing.EditableFile(path, tmp_path / 'history')
        done = file.apply(file.revision(), [], [one])
        assert not done['whole'] and len(quads(path)) == 3, what
        assert [r for r in remarks if r not in path.read_text()] == lost[what], path.read_text()
    path.write_text(text)
    file.apply(file.revision(), [], [going['Hull'], going['Leith']])
    assert '# her ship' in path.read_text() and '# her towns' in path.read_text() and len(quads(path)) == 2


# GF-12: a model harness

def test_a_harness_changes_a_graph_as_the_page_does(opened):
    session, path = opened
    tools = Tools(session)
    told = tools.call('describe_term', {'source': 'harbour', 'iri': '_:b1'})['structuredContent']
    assert told['statements'][0]['value'] == 'Leith'
    where = {'graph': {'iri': PEOPLE}} if path.name in NAMED else {}
    town = {'subject': {'blank': 'b1'}, 'predicate': {'iri': T + 'town'}}
    done = tools.call('change_file', {'source': 'harbour', 'base_revision': editing.revision(path),
                                      'add': [dict(town, object={'value': 'Hull'}, **where)], 'remove': [dict(town, object={'value': 'Leith'}, **where)]})['structuredContent']
    assert not done['whole'] and 'Hull' in path.read_text() and 'Leith' not in path.read_text()
    before = path.read_bytes()
    schema = tools.table['change_file'][1]['properties']['add']['items']
    assert set(schema['properties']) == {'subject', 'predicate', 'object', 'graph'} and 'graph' not in schema['required']
    # Planted: a part no statement has.
    refused = tools.call('change_file', {'source': 'harbour', 'base_revision': done['revision'], 'add': [dict(town, object={'value': 'York'}, context='x')]})
    assert refused['isError'] and 'exactly a subject' in refused['content'][0]['text']
    assert path.read_bytes() == before
