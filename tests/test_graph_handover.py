"""New graphs, graphs cut down for one reader, changes handed over as a list, and graphs kept in a database (spec 017 GF-13
to GF-19)."""
import json
from pathlib import Path
import random

import pyoxigraph as ox
import pytest

from prontoview import database, editing, handover
from prontoview.cli import main
from prontoview.database import Database
from prontoview.hosted import ReadOnlyViewer
from prontoview.mcp_server import Tools
from prontoview.server import Session

from database_stand_in import StandIn
from graph_files import ADA, BOB, EX, FILES, FOAF_NAME, ONTOLOGY, SHIP, T
from test_graph_files import opened, quads, said  # noqa: F401  (opened is a fixture)

WHOLE, FLEET = 'https://example.org/graphs/fleet', 'https://example.org/graphs/fleet-for-bea'
VOID, DCT = 'http://rdfs.org/ns/void#', 'http://purl.org/dc/terms/'
MARK = f'<{WHOLE}> <{VOID}subset> <{FLEET}> . <{FLEET}> a <{VOID}Dataset> ; <{DCT}audience> <mailto:bea@example.org> .'
NAME = {'iri': FOAF_NAME}


def source(session, name='harbour'):
    return next(s for s in session.describe()['sources'] if s['name'] == name)


def revise(session, add=(), remove=(), name='harbour', note=''):
    return session.change(name, session.changes(name)['revision'], list(add), list(remove), note)


# GF-13: a new graph

@pytest.mark.parametrize('form', editing.MAKES)
def test_a_new_graph_is_made_in_each_format_named_and_ready_to_fill(form, pinned, tmp_path):
    (tmp_path / 'terms.ttl').write_text(ONTOLOGY)
    session = Session({'terms': tmp_path / 'terms.ttl'}, tmp_path / 'cache', contract=pinned, edit=True, workspace=tmp_path / 'made')
    made = session.create('crew', 'graph', 'The "crew"', 'https://example.org/crew#', 'Who sails', form, 'terms')
    assert made['path'].endswith(editing.MAKES[form])
    about = source(session, 'crew')
    assert (about['kind'], about['title'], about['description'], about['ontology']) == ('data', 'The "crew"', 'Who sails', 'terms')
    assert about['header'] == about['dataset'] == 'https://example.org/crew' and about['names'] == [{'iri': 'https://example.org/terms', 'source': 'terms'}]
    assert session.namespace('crew') == 'https://example.org/crew#' and 'part' not in about
    done = revise(session, [said('https://example.org/crew#cy', editing.RDF_TYPE, {'iri': T + 'Person'})], name='crew')
    assert [c['iri'] for c in done['checks']] == ['https://example.org/crew#cy']        # it needs a name: the ontology is asked at once
    # Opened again from the workspace, it is the same graph.
    again = Session({}, tmp_path / 'cache2', contract=pinned, workspace=tmp_path / 'made', edit=True)
    assert source(again, 'crew')['title'] == 'The "crew"' and source(again, 'crew')['triples'] == 5
    with pytest.raises(editing.EditError, match='already'):
        session.create('crew', 'graph', 'Another', 'https://example.org/crew#')


def test_a_new_graph_is_refused_where_it_would_overwrite_or_name_nothing(pinned, tmp_path, capsys):
    make = lambda *a, **k: editing.new_file(tmp_path, *a, **k)  # noqa: E731
    make('one', 'graph', 'One', 'https://example.org/one#', form='TriG')
    before = (tmp_path / 'one.trig').read_bytes()
    for args, why in ((('one', 'graph', 'One', 'https://example.org/one#'), 'already exists'), (('two', 'ontology', 'Two', 'https://example.org/two#', '', 'TriG'), 'Turtle'),
                      (('two', 'graph', 'Two', 'https://example.org/two#', '', 'RDF/XML'), 'Turtle'), (('two', 'graph', 'Two', 'https://example.org/two#', '', 'Turtle', 'no address'), 'full address')):
        with pytest.raises(editing.EditError, match=why):
            make(*args)
    assert [p.name for p in tmp_path.iterdir()] == ['one.trig'] and (tmp_path / 'one.trig').read_bytes() == before
    assert main(['new', str(tmp_path / 'three.jsonld'), '--kind', 'graph', '--title', 'Three', '--namespace', 'https://example.org/three#',
                 '--conforms-to', 'https://example.org/terms']) == 0
    assert any(q.predicate.value == DCT + 'conformsTo' for q in quads(tmp_path / 'three.jsonld'))
    for wrong in (['x.jsonld', '--kind', 'ontology'], ['x.csv', '--kind', 'graph'], ['x.ttl', '--kind', 'ontology', '--conforms-to', 'https://example.org/t']):
        with pytest.raises(SystemExit):
            main(['new', str(tmp_path / wrong[0]), *wrong[1:], '--title', 'X', '--namespace', 'https://example.org/x#'])


# GF-14, GF-15: a graph cut down for one reader

def test_a_mark_is_read_and_stays_through_every_change(opened):
    session, path = opened
    assert 'part' not in source(session)
    session.mark('harbour', session.changes('harbour')['revision'], WHOLE, 'Bea, harbour pilot', FLEET)
    part = {'whole': WHOLE, 'readers': ['Bea, harbour pilot']}
    assert source(session)['part'] == part
    revise(session, [said(BOB, FOAF_NAME, 'Robert')], [said(BOB, FOAF_NAME, 'Bob')])
    assert source(session)['part'] == part
    marked = [q for q in quads(path) if q.predicate.value in (handover.SUBSET, handover.AUDIENCE)]
    assert len(marked) == 2
    before = path.read_bytes()
    for q in marked:        # planted: each statement of the mark taken away
        with pytest.raises(editing.EditError, match='part of a larger'):
            revise(session, remove=[editing.as_json(q, True)])
    everything = session.answer('term', {'source': 'harbour', 'iri': FLEET, 'removal': '1'})['remove']
    with pytest.raises(editing.EditError, match='part of a larger'):
        revise(session, remove=everything)
    assert path.read_bytes() == before
    # Opened afresh by somebody else, it still says what it is.
    assert source(Session({'harbour': path}, path.parent / 'other'))['part'] == part


def test_a_dataset_that_lists_its_subsets_is_not_taken_for_a_part(pinned, tmp_path):
    path = tmp_path / 'g.ttl'
    path.write_text(f'<{WHOLE}> a <{VOID}Dataset> ; <{VOID}subset> <{WHOLE}-1>, <{WHOLE}-2> . <{WHOLE}-1> a <{VOID}Dataset> .')
    session = Session({'g': path}, tmp_path / 'cache', contract=pinned, edit=True)
    assert 'part' not in source(session, 'g')
    revise(session, remove=[said(WHOLE, VOID + 'subset', {'iri': WHOLE + '-2'})], name='g')


def test_a_mark_is_never_put_on_the_ontology_a_graph_is_read_against(opened):
    session, path = opened
    assert source(session)['ontology'] == 'terms' and 'dataset' not in source(session)
    session.mark('harbour', session.changes('harbour')['revision'], WHOLE, 'Bea')
    (mark,) = handover.marks(quads(path))
    assert mark['part'].value.startswith('urn:uuid:')


def test_a_mark_needs_a_reader_and_two_addresses(opened):
    session, path = opened
    before = path.read_bytes()
    for whole, reader, part in ((WHOLE, ' ', ''), ('the fleet', 'Bea', ''), (WHOLE, 'Bea', 'a part'), (WHOLE, 'Bea', WHOLE)):
        with pytest.raises(editing.EditError):
            session.mark('harbour', session.changes('harbour')['revision'], whole, reader, part)
    assert path.read_bytes() == before


# GF-16: a change handed over as a list

def applied(before: list, text: str) -> list:
    store = ox.Store()
    store.extend(before)
    store.update(text)
    return list(store)


def test_the_changes_are_a_list_that_makes_the_whole_graph_right(opened):
    """The list is run on the whole graph, of which the reader had a part: what they changed is changed, and all else stays."""
    session, path = opened
    graph = {'graph': {'iri': EX + 'people'}} if source(session)['graphed'] else {}
    before = quads(path)
    unseen = ox.Quad(ox.NamedNode(EX + 'secret'), ox.NamedNode(FOAF_NAME), ox.Literal('Not for this reader'), ox.DefaultGraph())
    told = 'A "quoted"\nname\\ } ; DROP ALL'
    revise(session, [said(BOB, FOAF_NAME, told)], [said(BOB, FOAF_NAME, 'Bob')])
    revise(session, [said(BOB, FOAF_NAME, 'Never mind')])
    session.undo('harbour', session.changes('harbour')['revision'])
    revise(session, [said(ADA, T + 'knows', {'iri': BOB})])
    revise(session, remove=[said(ADA, T + 'knows', {'iri': BOB})])
    revise(session, [said(BOB, T + 'sails', {'iri': SHIP})])
    list_ = session.handover('harbour')
    key = lambda s: json.dumps(s, sort_keys=True)  # noqa: E731
    assert sorted(map(key, list_['add'])) == sorted(map(key, [{**said(BOB, FOAF_NAME, told), **graph}, {**said(BOB, T + 'sails', {'iri': SHIP}), **graph}]))
    assert list_['remove'] == [{**said(BOB, FOAF_NAME, 'Bob'), **graph}] and list_['revision'] == editing.revision(path)
    assert source(session)['unsent'] == {'added': 2, 'removed': 1}
    whole = applied([*before, unseen], list_['update'])
    assert editing.same(whole, list(handover.as_kept([*quads(path), unseen])))
    assert editing.same(applied(whole, list_['update']), whole)      # a second time, nothing more


def test_random_changes_come_to_the_difference_between_the_files(pinned, tmp_path):
    for seed in range(12):
        rng, path = random.Random(seed), tmp_path / f'{seed}.nq'
        node = lambda: {'iri': EX + rng.choice('abcde')}  # noqa: E731
        path.write_text('')
        file = editing.EditableFile(path, tmp_path / 'history')
        path.write_text(f'<{EX}a> <{EX}b> <{EX}c> .\n<{EX}a> <{EX}b> "x"@en <{EX}g> .\n')
        before = quads(path)
        for _ in range(25):
            here = [editing.as_json(q, True) for q in quads(path)]
            gone = rng.sample(here, min(len(here), rng.randrange(3)))
            new = {'subject': node(), 'predicate': node(), 'object': rng.choice([node(), {'value': 'x\n', 'language': 'en'}]), 'graph': rng.choice([None, node()])}
            if new in here and new not in gone:
                continue
            file.apply(file.revision(), [new], gone)
            if rng.random() < .3:
                file.undo(file.revision())
        add, remove = handover.net(file.changes())
        assert set(applied(before, handover.update(add, remove))) == set(quads(path)) if add or remove else set(before) == set(quads(path))
        assert {json.dumps(s, sort_keys=True) for s in add}.isdisjoint(json.dumps(s, sort_keys=True) for s in remove)


def test_a_change_to_a_thing_with_no_name_is_not_handed_over(opened):
    session, path = opened
    blank = next(s for s in session.answer('term', {'source': 'harbour', 'iri': ADA})['statements'] if s['predicate'] == T + 'address')
    town = {'subject': {'iri': blank['iri'] if 'iri' in blank else blank['blank']}, 'predicate': {'iri': T + 'town'}, 'object': {'value': 'Leith'}}
    revise(session, remove=[town])
    with pytest.raises(handover.CannotHandOver, match='no name'):
        session.handover('harbour')
    session.undo('harbour', session.changes('harbour')['revision'])
    assert session.handover('harbour')['update'] == ''


def test_a_list_that_does_not_say_what_was_changed_is_not_given(monkeypatch):
    monkeypatch.setattr(handover, '_block', lambda quads, into=None: '{ <x:a> <x:b> <x:c> }')     # planted: a writer that says something else
    with pytest.raises(handover.CannotHandOver, match='does not say'):
        handover.update([said(ADA, FOAF_NAME, 'Ada')], [])


# GF-17 to GF-19: a graph kept in a database

@pytest.fixture
def base():
    held = StandIn(f'GRAPH <{WHOLE}> {{ <{ADA}> a <{T}Person> ; <{FOAF_NAME}> "Ada" . <{BOB}> a <{T}Person> ; <{FOAF_NAME}> "Bob" . }}\n'
                   f'GRAPH <{EX}payroll> {{ <{ADA}> <{T}town> "Leith" }}\n<{EX}x> <{T}town> "Default" .')
    yield held
    held.close()


def kept(base, tmp_path, pinned, edit=True, graph=WHOLE, **more):
    return Session({}, tmp_path / 'cache', contract=pinned, edit=edit, databases={'harbour': Database(base.address + '/query', base.address + '/update', graph)}, **more)


def test_a_graph_is_opened_from_a_database_changed_and_saved_as_a_list(base, pinned, tmp_path):
    session, before = kept(base, tmp_path, pinned), base.holds()
    about = source(session)
    assert (about['kind'], about['triples'], about['database']['graph'], about['file_editable']) == ('data', 4, WHOLE, True)
    revise(session, [said(BOB, FOAF_NAME, 'Robert'), said(BOB, T + 'knows', {'iri': ADA})], [said(BOB, FOAF_NAME, 'Bob')])
    assert base.holds() == before and base.changes() == []         # nothing is sent until it is asked for
    base.store.add(ox.Quad(ox.NamedNode(EX + 'cy'), ox.NamedNode(FOAF_NAME), ox.Literal('Cy'), ox.NamedNode(WHOLE)))      # somebody else's change
    shown = session.handover('harbour')
    done = session.database_save('harbour', shown['revision'])
    assert (done['added'], done['removed']) == (2, 1)
    graph = ox.NamedNode(WHOLE)
    say = lambda s, p, o: ox.Quad(ox.NamedNode(s), ox.NamedNode(p), o, graph)  # noqa: E731
    assert base.holds() == before - {say(BOB, FOAF_NAME, ox.Literal('Bob'))} | {
        say(BOB, FOAF_NAME, ox.Literal('Robert')), say(BOB, T + 'knows', ox.NamedNode(ADA)), say(EX + 'cy', FOAF_NAME, ox.Literal('Cy'))}
    (sent,) = base.changes()
    assert 'Ada' not in sent and not any(word in sent.upper() for word in ('CLEAR', 'DROP', 'CREATE', 'LOAD'))        # never the graph as a whole
    assert source(session)['triples'] == 6 and 'unsent' not in source(session)       # and their change is here too
    with pytest.raises(editing.EditError, match='no change'):
        session.database_save('harbour', session.changes('harbour')['revision'])


def test_the_default_graph_of_a_database_is_saved_to_itself(base, pinned, tmp_path):
    session, before = kept(base, tmp_path, pinned, graph=''), base.holds()
    assert source(session)['triples'] == 1
    revise(session, [said(EX + 'y', T + 'town', 'New')])
    session.database_save('harbour', session.changes('harbour')['revision'])
    assert {str(q.subject) for q in base.holds() - before} == {f'<{EX}y>'}


def test_a_number_the_database_writes_its_own_way_is_known_again(base, pinned, tmp_path):
    session = kept(base, tmp_path, pinned)
    number = {'value': '0012.50', 'datatype': 'http://www.w3.org/2001/XMLSchema#decimal'}
    revise(session, [said(SHIP, T + 'tonnes', number)])
    session.database_save('harbour', session.handover('harbour')['revision'])
    assert '12.5"' in str(base.holds()) or '=12.5 ' in str(base.holds())
    assert 'unsent' not in source(session)


def test_a_part_kept_in_a_database_is_saved_without_touching_what_it_leaves_out(base, pinned, tmp_path):
    """The store holds the whole; the reader's copy, a part of it, is all they can change."""
    base.store.load(f'GRAPH <{WHOLE}> {{ {MARK} }}'.encode(), ox.RdfFormat.TRIG)
    session = kept(base, tmp_path, pinned)
    assert source(session)['part'] == {'whole': WHOLE, 'readers': ['mailto:bea@example.org']}
    before = base.holds()
    revise(session, remove=[said(BOB, FOAF_NAME, 'Bob')])
    session.database_save('harbour', session.changes('harbour')['revision'])
    assert before - base.holds() == {ox.Quad(ox.NamedNode(BOB), ox.NamedNode(FOAF_NAME), ox.Literal('Bob'), ox.NamedNode(WHOLE))}


def test_a_change_to_what_somebody_else_changed_saves_nothing(base, pinned, tmp_path):
    session = kept(base, tmp_path, pinned)
    revise(session, [said(BOB, FOAF_NAME, 'Robert')], [said(BOB, FOAF_NAME, 'Bob')])
    base.before_change = lambda store: store.update(f'DELETE DATA {{ GRAPH <{WHOLE}> {{ <{BOB}> <{FOAF_NAME}> "Bob" }} }}')       # planted, at the last moment
    with pytest.raises(editing.StaleError, match='Nothing was saved'):
        session.database_save('harbour', session.changes('harbour')['revision'])
    assert not any(q.object == ox.Literal('Robert') for q in base.holds())
    assert source(session)['unsent'] == {'added': 1, 'removed': 1}      # still here
    with pytest.raises(editing.EditError, match='not saved'):
        session.database_read('harbour')
    session.database_read('harbour', discard=True)
    assert source(session)['triples'] == 3 and 'unsent' not in source(session)


def test_a_change_is_carried_on_with_after_a_restart(base, pinned, tmp_path):
    revise(kept(base, tmp_path, pinned), [said(BOB, T + 'knows', {'iri': ADA})])
    base.store.add(ox.Quad(ox.NamedNode(EX + 'cy'), ox.NamedNode(FOAF_NAME), ox.Literal('Cy'), ox.NamedNode(WHOLE)))
    session = kept(base, tmp_path, pinned)
    assert source(session)['unsent'] == {'added': 1, 'removed': 0} and source(session)['triples'] == 5
    session.database_save('harbour', session.changes('harbour')['revision'])
    assert source(kept(base, tmp_path, pinned))['triples'] == 6


def test_a_thing_with_no_name_in_a_database_is_shown_and_not_changed(base, pinned, tmp_path):
    base.store.update(f'INSERT DATA {{ GRAPH <{WHOLE}> {{ <{ADA}> <{T}address> [ <{T}town> "Leith" ] }} }}')
    session = kept(base, tmp_path, pinned)
    for part in ({'iri': '_:b1'}, {'blank': 'b1'}):
        with pytest.raises(editing.EditError, match='no name'):
            revise(session, [{'subject': part, 'predicate': {'iri': T + 'town'}, 'object': {'value': 'Fife'}}])


def test_a_database_that_fails_is_told_in_words_and_changes_nothing(base, pinned, tmp_path):
    session = kept(base, tmp_path, pinned)
    revise(session, [said(BOB, T + 'knows', {'iri': ADA})])
    save = lambda: session.database_save('harbour', session.changes('harbour')['revision'])  # noqa: E731
    base.refuses = 'The disk is <b>full</b>'
    with pytest.raises(editing.EditError, match='500: The disk is <b>full</b>'):
        save()
    base.refuses, base.limit = '', 2        # planted: a database that stops short and does not say so
    with pytest.raises(editing.EditError, match='could not be read again'):
        save()
    with pytest.raises(editing.EditError, match='gave 2 of the 5'):
        session.database_read('harbour', discard=True)
    assert source(session)['unsent'] == {'added': 1, 'removed': 0}
    base.limit = None
    save()          # sent before, so nothing more changes, and it is now seen to be there
    base.close()
    with pytest.raises(editing.EditError, match='cannot be reached'):
        session.database_read('harbour')


def test_the_sign_in_comes_from_the_environment_and_goes_to_one_place_only(pinned, tmp_path, monkeypatch, capsys):
    base, other = StandIn(sign_in='Bearer s3cret'), StandIn()
    try:
        with pytest.raises(editing.EditError, match='sign in') as refused:
            kept(base, tmp_path, pinned)
        monkeypatch.setenv('PRONTOVIEW_DATABASE_TOKEN', 's3cret')
        session = kept(base, tmp_path, pinned)
        assert 's3cret' not in json.dumps(session.describe()) + str(refused.value)
        base.away = other.address + '/query'        # planted: a database that sends the caller, and the sign-in, elsewhere
        with pytest.raises(editing.EditError, match='not followed'):
            session.database_read('harbour')
        assert other.log == []
        two = {'a': Database(base.address + '/query'), 'b': Database(other.address + '/query')}
        with pytest.raises(ValueError, match='more than one database'):
            Session({}, tmp_path / 'cache', contract=pinned, databases=two)
        assert other.log == []
        monkeypatch.delenv('PRONTOVIEW_DATABASE_TOKEN')
        monkeypatch.setenv('PRONTOVIEW_DATABASE_USER', 'bea')
        monkeypatch.setenv('PRONTOVIEW_DATABASE_PASSWORD', 'pw')
        base.away, base.sign_in = '', 'Basic YmVhOnB3'
        session.database_read('harbour')
    finally:
        base.close(), other.close()


@pytest.mark.parametrize('address', ['http://db.example.org/q', 'https://bea:pw@db.example.org/q', 'ftp://127.0.0.1/q', 'https://db.example.org/q?x=1', '', 'db'])
def test_an_unsafe_database_address_is_refused(address):
    with pytest.raises(ValueError):
        Database(address)
    with pytest.raises(ValueError):
        Database('https://db.example.org/q', address or 'x')


def test_no_database_is_written_without_edit_and_no_host_or_source_names_one(base, pinned, tmp_path):
    session = kept(base, tmp_path, pinned, edit=False)
    assert source(session)['triples'] == 4 and not source(session)['file_editable']
    with pytest.raises(editing.EditError, match='--edit'):
        session.database_save('harbour', 'x')
    path = tmp_path / 'g.ttl'
    path.write_text(f'<{WHOLE}> a <{VOID}Dataset> ; <{VOID}sparqlEndpoint> <{base.address}/query> .')       # planted: a source that names a database
    asked = len(base.log)
    files = Session({'g': path}, tmp_path / 'cache', contract=pinned, edit=True)
    for act in (lambda: files.database_save('g', 'x'), lambda: files.database_read('g')):
        with pytest.raises(editing.EditError, match='not kept in a database'):
            act()
    host = ReadOnlyViewer({'g': path}, tmp_path / 'cache')
    assert all(host.answer(f'api/{p}', {})[0] == 404 for p in ('handover', 'database/save', 'database/read', 'changes'))
    assert len(base.log) == asked and 'database' not in source(files, 'g')
    with pytest.raises(TypeError):
        ReadOnlyViewer({'g': path}, databases={})


def test_a_harness_does_all_of_it(base, pinned, tmp_path):
    session = kept(base, tmp_path, pinned, workspace=tmp_path / 'made')
    call = lambda tool, **a: (lambda r: r.get('structuredContent') or r['content'][0]['text'])(Tools(session).call(tool, a))  # noqa: E731
    made = call('create_file', name='crew', kind='graph', title='Crew', namespace='https://example.org/crew#', format='TriG')
    marked = call('mark_part', source='crew', base_revision=made['revision'], whole=WHOLE, reader='Bea')
    assert source(session, 'crew')['part'] == {'whole': WHOLE, 'readers': ['Bea']}
    assert 'part of a larger' in call('change_file', source='crew', base_revision=marked['revision'], remove=[said(WHOLE, VOID + 'subset', {'iri': 'https://example.org/crew'})])
    told = call('graph_changes', source='crew')
    assert len(told['add']) == 3 and told['part']['whole'] == WHOLE and 'never put the part in its place' in told['update']
    call('change_file', source='harbour', base_revision=call('file_history', source='harbour')['revision'], add=[said(BOB, T + 'knows', {'iri': ADA})])
    assert 'not saved' in call('read_database', source='harbour')
    assert call('save_to_database', source='harbour', base_revision=call('graph_changes', source='harbour')['revision'])['added'] == 1
    assert len(base.changes()) == 1


def test_the_command_line_names_databases_and_refuses_half_a_name(base, tmp_path, monkeypatch, capsys):
    seen = {}
    monkeypatch.setattr('prontoview.mcp_server.serve', lambda session: seen.update(session=session))
    query, update = f'fleet={base.address}/query', f'fleet={base.address}/update'
    main(['mcp', '--edit', '--cache', str(tmp_path), '--database', query, '--database-update', update, '--database-graph', f'fleet={WHOLE}', '--title', 'fleet=The fleet'])
    assert source(seen['session'], 'fleet')['title'] == 'The fleet' and source(seen['session'], 'fleet')['triples'] == 4
    for wrong in (['--database', base.address], ['--database', query, '--database', query], ['--database-graph', f'fleet={WHOLE}'],
                  ['--database', query, '--database-graph', 'fleet=not an address'], ['--database', 'fleet=http://db.example.org/q']):
        with pytest.raises(SystemExit):
            main(['mcp', '--cache', str(tmp_path), *wrong])


def test_the_guide_gives_the_three_requests_as_they_are_sent(monkeypatch):
    """Whoever puts a service in front of a database builds it from docs/databases.md, so the guide says what is sent."""
    fleet = 'https://example.org/graphs/fleet'
    guide = (Path(__file__).parents[1] / 'docs/databases.md').read_text()
    written = [' '.join(block.split('```')[0].split()) for block in guide.split('```sparql\n')[1:]]
    sent = []

    def call(self, address, field, text, accept):
        sent.append((field, ' '.join(text.split())))
        return (b'{"results": {"bindings": [{"n": {"value": "0"}}]}}' if 'COUNT' in text else b''), 'application/n-triples'
    monkeypatch.setattr(database.Database, '_call', call)
    kept = database.Database('https://example.org/query', graph=fleet)
    kept.read()
    cy, sails = ox.NamedNode('https://example.org/cy'), ox.NamedNode('https://example.org/sails')
    kept.change([ox.Quad(cy, sails, ox.NamedNode('https://example.org/swan'))], [ox.Quad(cy, sails, ox.NamedNode('https://example.org/tern'))])
    assert written == [text for _, text in sent] and [field for field, _ in sent] == ['query', 'query', 'update']
