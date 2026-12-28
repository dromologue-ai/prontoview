"""Editing an ontology file of your own (spec 002 E-01 to E-05): checked changes written back to the file, a history
that can be undone, refusals that change nothing, and the same controls as every other change through the server."""
import json
import threading

import pytest
import pyoxigraph as ox

from prontoview import editing
from prontoview.server import Session, make_server

from test_server import call

EX = 'https://example.org/onto#'
TEXT = f"""@prefix ex: <{EX}> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
# A comment that stays.
ex:Vessel a owl:Class ; rdfs:label "Vessel"@en .
ex:Tanker a owl:Class ; rdfs:subClassOf ex:Vessel ; rdfs:label "Tanker"@en ; ex:note [ rdfs:label "anonymous" ] .
"""


def iri(name):
    return {'iri': EX + name}


def label(subject, text):
    return {'subject': iri(subject), 'predicate': {'iri': editing.RDFS_LABEL}, 'object': {'value': text, 'language': 'en'}}


def triples(path):
    return set(ox.parse(path.read_bytes(), format=ox.RdfFormat.TURTLE))


@pytest.fixture
def onto(tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    return editing.EditableFile(path, tmp_path / 'history'), path


def test_a_change_is_written_back_with_the_files_prefixes_and_can_be_undone(onto):
    source, path = onto
    before = source.revision()
    original = triples(path)
    result = source.apply(before, [label('Tanker', 'Oil tanker')], [label('Tanker', 'Tanker')], 'Rename')
    text = path.read_text()
    assert result['revision'] == source.revision() != before
    assert '"Oil tanker"@en' in text and '"Tanker"@en' not in text
    assert '@prefix ex:' in text and 'ex:Tanker' in text
    assert source.changes()[0]['note'] == 'Rename'
    again = source.undo(result['revision'])
    assert again['undid'] == 1
    named = lambda ts: {(t.subject, t.predicate, t.object) for t in ts
                        if not isinstance(t.subject, ox.BlankNode) and not isinstance(t.object, ox.BlankNode)}
    assert named(triples(path)) == named(original) and len(triples(path)) == len(original)
    with pytest.raises(editing.EditError, match='no change to undo'):
        source.undo(source.revision())


def test_the_rest_of_the_text_stays_and_saving_twice_gives_the_same_bytes(onto):
    source, path = onto
    first = source.apply(source.revision(), [label('Vessel', 'Ship')], [])
    once = path.read_bytes()
    assert not first['whole'] and b'# A comment that stays.' in once and b'[ rdfs:label "anonymous" ]' in once
    source.apply(first['revision'], [], [label('Vessel', 'Ship')])
    source.apply(source.revision(), [label('Vessel', 'Ship')], [])
    assert path.read_bytes() == once


@pytest.mark.parametrize('add, remove, reason', [
    ([], [label('Vessel', 'Not there')], 'Not in the file'),
    ([label('Vessel', 'Vessel')], [], 'Already in the file'),
    ([{'subject': {'iri': 'not an iri'}, 'predicate': {'iri': EX + 'p'}, 'object': {'value': 'x'}}], [], 'not valid'),
    ([{'subject': {'value': 'x'}, 'predicate': {'iri': EX + 'p'}, 'object': {'value': 'x'}}], [], 'must be an IRI'),
    ([{'subject': iri('a'), 'predicate': iri('p')}], [], 'exactly a subject'),
    ([], [], 'adds and removes nothing'),
])
def test_a_planted_bad_change_is_refused_and_changes_nothing(onto, add, remove, reason):
    source, path = onto
    before = path.read_bytes()
    with pytest.raises(editing.EditError, match=reason):
        source.apply(source.revision(), add, remove)
    assert path.read_bytes() == before and source.changes() == []


def test_a_stale_revision_is_refused(onto):
    source, path = onto
    old = source.revision()
    source.apply(old, [label('Vessel', 'Ship')], [])
    with pytest.raises(editing.StaleError):
        source.apply(old, [label('Vessel', 'Boat')], [])


def test_the_server_edits_only_with_edit_and_only_from_its_own_page(pinned, tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    for edit_on in (False, True):
        session = Session({'onto': path}, tmp_path / 'cache', contract=pinned, edit=edit_on)
        server = make_server(session)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}'
        headers = {'Cookie': 'prontoview=' + session.token, 'X-ProntoView-Token': session.token,
                   'Origin': base, 'Content-Type': 'application/json'}
        try:
            status, _, body = call(base + '/api/changes?source=onto', headers)
            if not edit_on:
                assert status == 400 and session.describe()['sources'][0]['file_editable'] is False
                continue
            revision = json.loads(body)['revision']
            change = json.dumps({'source': 'onto', 'base_revision': revision, 'add': [label('Vessel', 'Ship')], 'remove': []}).encode()
            assert call(base + '/api/change', dict(headers, Origin='https://outside.invalid'), change, 'POST')[0] == 403
            assert call(base + '/api/change', {k: v for k, v in headers.items() if k != 'X-ProntoView-Token'}, change, 'POST')[0] == 403
            status, _, body = call(base + '/api/change', headers, change, 'POST')
            assert status == 200 and json.loads(body)['accepted']
            assert call(base + '/api/change', headers, change, 'POST')[0] == 409
            status, _, body = call(base + '/api/term?' + 'source=onto&iri=' + EX.replace('#', '%23') + 'Vessel', headers)
            assert 'Ship' in [s.get('value') for s in json.loads(body)['statements']]
        finally:
            server.shutdown(); server.server_close()


def test_a_read_only_session_never_opens_a_file_for_editing(pinned, tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    session = Session({'onto': path}, tmp_path / 'cache', contract=pinned, read_only=True, edit=True)
    assert session.files == {}
