"""An implementer's operations with no record chosen: a new record, the source as a whole, its vocabulary and its taxonomy
(spec 018, change 097), against the reference implementer in tests/reference_service.py."""
import json
import os
import subprocess
import threading
from pathlib import Path

import anyio
import pytest

from prontoview.server import Authoring, Session, make_server
from test_mcp import data, harness, params
from test_page import node_playwright

HERE = Path(__file__).resolve().parent
NAME = 'records:library'
SHELF = 'https://example.org/ns/shelf#'


@pytest.fixture
def session(reference, tmp_path):
    return Session({}, tmp_path / 'cache', Authoring(reference.url), {NAME: reference.root})


def test_a_new_record_starts_from_what_the_implementer_gives_and_is_named_once_made(session, reference):
    start = session.begin(NAME, 'save-book')
    assert start['given'] and start['new'] is True and start['revision'] == reference.revision
    assert {'value': 'history', 'label': 'History'} in start['choices']['section']
    status, answer = session.operate(NAME, 'save-book', {'id': 'history-03', 'section': 'history', 'label': 'Locks'},
                                     {'author': ['person-ines-vale']}, start['new'], start['revision'])
    assert status == 200 and answer['made'] == 'https://example.org/riverside#history-03'
    # A stale start is refused by the implementer, and nothing is added.
    status, answer = session.operate(NAME, 'save-book', {'id': 'history-04', 'section': 'history', 'label': 'Quays'},
                                     {'author': ['person-ines-vale']}, True, start['revision'])
    assert status == 409 and answer['refusal'] == 'A newer revision was published' and len(reference.library['books']) == 7


def test_the_source_as_a_whole_starts_from_what_it_is_now(session, reference):
    start = session.begin(NAME, 'save-library')
    assert start['values'] == {'name': 'Riverside library', 'version': '1.0.0'} and start['new'] is False
    status, answer = session.operate(NAME, 'save-library', start['values'], start['repeated'], start['new'], start['revision'])
    assert status == 200 and 'made' not in answer and reference.library['name'] == 'Riverside library'


def test_an_implementer_that_gives_no_start_leaves_an_empty_form_at_its_revision(session, reference):
    reference.starts = False
    assert session.begin(NAME, 'save-book') == {'revision': reference.revision, 'values': {}, 'repeated': {}, 'new': True, 'given': False}
    assert session.begin(NAME, 'save-library')['new'] is False


def test_with_no_record_and_no_start_the_reason_is_given(reference, tmp_path):
    reference.starts = False
    for held in ('books', 'sections', 'people', 'classes', 'subjects'):
        reference.library[held] = []
    reference.revision = reference._publish()
    session = Session({}, tmp_path / 'cache', Authoring(reference.url), {NAME: reference.root})
    with pytest.raises(ValueError, match='does not say which revision'):
        session.begin(NAME, 'save-book')
    reference.starts = True     # an implementer that gives a start lets the first record be added
    start = session.begin(NAME, 'save-section')
    status, answer = session.operate(NAME, 'save-section', {'id': 'first', 'label': 'First'}, {}, start['new'], start['revision'])
    assert status == 200 and answer['made'].endswith('section-first')


@pytest.mark.parametrize('planted', [
    {'revision': None}, {'values': {'shelf-mark': 'x'}}, {'values': {'author': 'Ada'}}, {'repeated': {'author': 'person-ada-moor'}},
    {'new': 'yes'}, {'choices': {'section': [{'label': 'no value'}]}}, {'choices': {'section': ['fiction']}}, {'values': []}])
def test_a_planted_bad_start_is_refused(session, reference, planted):
    sound = reference.start('save-book')
    reference.start = lambda operation: dict(sound, **planted)
    with pytest.raises(ValueError, match='starting inputs for save-book that cannot be read'):
        session.begin(NAME, 'save-book')


def test_an_operation_that_only_changes_what_is_there_is_not_started(session, reference, pinned, tmp_path):
    with pytest.raises(ValueError, match='choose the record'):
        session.begin(NAME, 'remove-book')
    with pytest.raises(ValueError, match='declared operation table'):
        session.begin(NAME, 'burn-books')
    shut = Session({}, tmp_path / 'other', Authoring(reference.url), {NAME: reference.root}, True)
    with pytest.raises(ValueError, match='read-only'):
        shut.begin(NAME, 'save-book')
    from prontoview.hosted import ReadOnlyViewer
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    assert ReadOnlyViewer({'library': path}, tmp_path / 'hosted').answer('api/operation', {'operation': 'save-book'})[0] == 404


def test_a_harness_adds_a_record_and_a_class(reference, tmp_path):
    async def steps(client):
        start = data(await client.call_tool('operation_inputs', {'operation': 'save-class'}))
        made = data(await client.call_tool('apply_operation', {'operation': 'save-class', 'values': {'id': 'Map', 'label': 'Map'},
                                                              'repeated': {'synonym': ['Chart']}, 'new': start['new'], 'base_revision': start['revision']}))
        refused = await client.call_tool('operation_inputs', {'operation': 'remove-book'})
        return made, refused
    made, refused = anyio.run(harness, params('--records', str(reference.root), '--authoring', reference.url, '--cache', str(tmp_path / 'cache')), steps)
    assert made['made'] == SHELF + 'Map' and reference.library['classes'][-1]['synonym'] == ['Chart']
    assert refused.is_error


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
@pytest.mark.parametrize('starts', [True, False], ids=['an implementer of contract 2.1', 'an implementer of contract 2.0'])
def test_everything_is_added_and_changed_from_the_page_alone(session, reference, starts):
    reference.starts = starts
    # Planted: the class a record holds is no longer among its choices, and saving the record must not lose it.
    held = reference.record
    def record(iri):
        found = held(iri)
        if found and found['kind'] == 'class':
            found['operations']['save-class']['choices'] = {'parent': [{'value': 'Section'}]}
        return found
    reference.record = record
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/operations.cjs'), url, '' if starts else 'bare', os.environ.get('PRONTOVIEW_OPERATIONS_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    said, library = seen['said'], reference.library
    assert seen['focus'] and seen['errors'] == []
    assert seen['offered'] == ['Records', 'Name and version', 'Add books from a pack', 'Add: Section', 'Add: Book',
                               'Vocabulary', 'Add: Class', 'Taxonomy', 'Add: Concept']
    # Each refusal is in the implementer's words, what was typed is kept, and nothing was changed by it.
    assert said['bad section'] == 'Refused: An identifier uses lowercase letters, digits and hyphens, starting with a letter' and seen['kept'] == 'Poetry'
    assert said['book with no author'] == 'Refused: A book needs at least one author'
    assert said['bad version'] == 'Refused: A version is three numbers, such as 1.0.0'
    assert said['no pack'] == 'Refused: Choose a pack' and said['class there'] == 'Refused: The class Book already exists'
    # What was added is what comes into view, and what the implementer now holds.
    assert (said['section shows'], said['book shows'], said['class shows'], said['subject shows']) == ('Poetry', 'Harbour Lines', 'Atlas', 'Coast')
    assert {'id': 'poetry', 'label': 'Poetry'} in library['sections']
    book = next(b for b in library['books'] if b['id'] == 'poetry-01')
    assert (book['section'], book['label'], book['author']) == ('poetry', 'Harbour Lines', ['person-ada-moor', 'person-tom-hale'])
    assert (library['name'], library['version']) == ('Riverside and Quay', '1.1.0')
    assert {'seaside-01', 'seaside-02'} <= {b['id'] for b in library['books']}
    atlas = next(c for c in library['classes'] if c['id'] == 'Atlas')
    assert atlas['parent'] == 'Book' and atlas['synonym'] == ['Book of maps', 'Map book', 'Chart book']
    assert seen['heading'] == ['Change this term'] and seen['synonyms'] == 'Book of maps\nMap book'
    assert next(s for s in library['subjects'] if s['id'] == 'coast')['broader'] == 'nature'
    assert seen['beside'] == ['Add: Section'] and seen['sent'] == 1
    assert seen['table'] == ['Add: Section', 'Add: Book', 'Add: Class', 'Add: Concept']
    if starts:
        assert seen['library'] == ['Riverside library', '1.0.0'] and seen['unknown'] == []
        assert seen['sections'] == ['None chosen', 'Fiction', 'History', 'Science', 'Poetry'] and seen['legend'] == 'author'
    else:
        assert seen['library'] == ['', ''] and 'does not say what these are now' in seen['unknown'][0]
