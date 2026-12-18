"""A person's own marks on a source (spec 005 V-36 to V-39, change 053): colours, tags and notes on its terms and how they
like it laid out, kept in a JSON file beside the source and never in the source itself."""
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from prontoview import personal
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session, make_server
from test_page import node_playwright

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / 'taxonomy'
CLINIC = 'https://example.org/clinic#'


def call(url, headers=None, data=None, method=None):
    try:
        with urlopen(Request(url, headers=headers or {}, data=data, method=method)) as response:
            return response.status, json.loads(response.read())
    except HTTPError as exc:
        return exc.code, json.loads(exc.read())


@pytest.fixture
def clinic(pinned, tmp_path):
    folder = tmp_path / 'project'
    folder.mkdir()
    path = folder / 'clinic.ttl'
    shutil.copy(FIXTURES / 'clinic.ttl', path)
    session = Session({'clinic': path}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'

    def send(body):
        headers = {'X-ProntoView-Token': session.token, 'Content-Type': 'application/json', 'Origin': base}
        return call(base + '/api/personal', headers, json.dumps(dict(body, source='clinic')).encode(), 'POST')

    def read():
        return call(base + '/api/personal?source=clinic', {'X-ProntoView-Token': session.token})
    yield path, session, send, read
    server.shutdown(); server.server_close()


def test_marks_are_kept_beside_the_source_and_never_in_it(clinic):
    """V-36: a colour, tags and a note on a term are kept in clinic.prontoview.json, and the source is unchanged byte for
    byte; reading them back gives each term's marks and every tag with its count."""
    path, _, send, read = clinic
    before = path.read_bytes()
    status, told = send({'iri': CLINIC + 'Room', 'marks': {'label': 'Room', 'colour': '#2A6F97', 'tags': ['estate', ' Estate ', 'review'],
                                                            'note': 'Ask facilities.\nTwo floors.'}})
    assert status == 200 and told['accepted'] and told['file'] == 'clinic.prontoview.json'
    assert told['marks'] == {'label': 'Room', 'colour': '#2a6f97', 'tags': ['estate', 'review'], 'note': 'Ask facilities.\nTwo floors.'}
    assert send({'iri': CLINIC + 'Clinician', 'marks': {'tags': ['review']}})[0] == 200
    assert path.read_bytes() == before
    kept = json.loads((path.parent / 'clinic.prontoview.json').read_text())
    assert kept['prontoview'] == 'personal' and kept['version'] == 1 and kept['source'] == 'clinic.ttl'
    assert set(kept['elements']) == {CLINIC + 'Room', CLINIC + 'Clinician'}
    status, shown = read()
    assert status == 200 and shown['writable'] and shown['absent'] == []
    assert shown['elements'][CLINIC + 'Room']['colour'] == '#2a6f97'
    assert shown['tags'] == [{'tag': 'estate', 'count': 1}, {'tag': 'review', 'count': 2}]
    # Clearing every mark removes the term's entry.
    assert send({'iri': CLINIC + 'Clinician', 'marks': {}})[0] == 200
    assert CLINIC + 'Clinician' not in read()[1]['elements']
    # Planted defect: the overlay is not read as statements of the source.
    assert path.read_bytes() == before


def test_a_mark_on_a_term_that_has_gone_is_kept_and_said_to_be_absent(clinic):
    """V-37: when a term leaves the source its marks stay, listed as absent with the label they were made under, until the
    person forgets them; marks on terms still there are untouched."""
    path, _, send, read = clinic
    send({'iri': CLINIC + 'Room', 'marks': {'label': 'Room', 'note': 'Ask facilities.'}})
    send({'iri': CLINIC + 'Scanner', 'marks': {'label': 'Scanner', 'colour': '#aa3300'}})
    text = path.read_text().replace(':Room a owl:Class ; arc:inGroup :Resources ; rdfs:label "Room" .', '')
    text = text.replace('rdfs:range :Room', 'rdfs:range :Appointment')
    path.write_text(text)
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 5_000_000_000))
    import time
    time.sleep(1.1)
    status, shown = read()
    assert status == 200 and shown['absent'] == [CLINIC + 'Room']
    assert shown['elements'][CLINIC + 'Room'] == {'label': 'Room', 'note': 'Ask facilities.'}
    assert shown['elements'][CLINIC + 'Scanner']['colour'] == '#aa3300'
    assert send({'forget': CLINIC + 'Room'})[0] == 200
    shown = read()[1]
    assert shown['absent'] == [] and CLINIC + 'Room' not in shown['elements']
    assert send({'forget': CLINIC + 'Room'})[0] == 400


@pytest.mark.parametrize('marks, words', [
    ({'colour': 'red'}, 'six hexadecimal digits'),
    ({'colour': '#12345g'}, 'six hexadecimal digits'),
    ({'tags': [f't{i}' for i in range(21)]}, 'at most 20 tags'),
    ({'tags': ['a' * 41]}, 'at most 40 characters'),
    ({'tags': ['bad\u0007tag']}, 'control characters'),
    ({'note': 'x' * 4001}, 'at most 4000 characters'),
    ({'note': '<script>alert(1)</script>', 'size': 3}, 'Unknown annotations: size'),
])
def test_a_mark_that_cannot_be_kept_is_refused_and_nothing_is_written(clinic, marks, words):
    """V-38: each refusal says why, and the file is not made."""
    path, _, send, _ = clinic
    status, told = send({'iri': CLINIC + 'Room', 'marks': marks})
    assert status == 400 and words in told['error']
    assert not (path.parent / 'clinic.prontoview.json').exists()


def test_a_note_is_kept_as_text_and_never_as_markup(clinic):
    """V-38: a note that looks like markup is kept as the words it is; the page shows it as text (checked in the browser)."""
    _, _, send, read = clinic
    assert send({'iri': CLINIC + 'Room', 'marks': {'note': '<img src=x onerror=alert(1)>'}})[0] == 200
    assert read()[1]['elements'][CLINIC + 'Room']['note'] == '<img src=x onerror=alert(1)>'


def test_a_file_of_the_same_name_that_is_not_ours_is_never_written_over(clinic):
    """V-38: a clinic.prontoview.json that holds something else is refused, byte for byte as it was."""
    path, _, send, read = clinic
    theirs = path.parent / 'clinic.prontoview.json'
    theirs.write_text('{"something": "else"}')
    status, told = send({'iri': CLINIC + 'Room', 'marks': {'colour': '#000000'}})
    assert status == 400 and 'not a ProntoView personal file' in told['error']
    assert theirs.read_text() == '{"something": "else"}'
    assert read()[0] == 400


def test_a_later_version_is_read_and_never_written_and_unknown_keys_are_kept(clinic):
    """V-37: a file of a later version is read for what is understood and not written; a key this version does not know
    is kept when the file is written; one damaged mark drops only itself."""
    path, _, send, read = clinic
    file = path.parent / 'clinic.prontoview.json'
    file.write_text(json.dumps({'prontoview': 'personal', 'version': 1, 'source': 'clinic.ttl', 'shared': {'with': 'team'},
                                'elements': {CLINIC + 'Room': {'colour': 'not a colour'}, CLINIC + 'Scanner': {'tags': ['kit'], 'pinned': True}}}))
    shown = read()[1]
    assert set(shown['elements']) == {CLINIC + 'Scanner'} and shown['tags'] == [{'tag': 'kit', 'count': 1}]
    assert send({'iri': CLINIC + 'Scanner', 'marks': {'tags': ['kit', 'loan']}})[0] == 200
    kept = json.loads(file.read_text())
    assert kept['shared'] == {'with': 'team'} and kept['elements'][CLINIC + 'Scanner'] == {'pinned': True, 'tags': ['kit', 'loan']}
    later = dict(kept, version=2)
    file.write_text(json.dumps(later))
    shown = read()[1]
    assert not shown['writable'] and 'later ProntoView' in shown['reason'] and shown['elements'][CLINIC + 'Scanner']['tags'] == ['kit', 'loan']
    status, told = send({'iri': CLINIC + 'Scanner', 'marks': {}})
    assert status == 400 and 'later ProntoView' in told['error']
    assert json.loads(file.read_text()) == later


def test_the_layout_is_kept_and_checked(clinic):
    """V-39: the view a source opens in and the terms moved in each picture are kept as fractions of the picture."""
    path, _, send, read = clinic
    status, told = send({'layout': {'view': 'taxonomy', 'pinned': {CLINIC + 'Room': {'up ' + CLINIC + 'Appointment': [0.25, 0.75]}}}})
    assert status == 200
    assert read()[1]['layout'] == {'view': 'taxonomy', 'pinned': {CLINIC + 'Room': {'up ' + CLINIC + 'Appointment': [0.25, 0.75]}}}
    for bad in ({'view': 'cinema'}, {'pinned': {CLINIC + 'Room': {'k': [1.5, 0]}}}, {'pinned': {CLINIC + 'Room': {'k': [True, 0]}}},
                {'zoom': 2}, {'pinned': {'not an iri': {}}}):
        assert send({'layout': bad})[0] == 400, bad
    assert read()[1]['layout']['view'] == 'taxonomy'


def test_a_read_only_view_keeps_no_marks_on_disk(pinned, tmp_path):
    """V-38: a read-only session refuses to write a mark, and a host's read-only build has no path for marks at all."""
    path = tmp_path / 'clinic.ttl'
    shutil.copy(FIXTURES / 'clinic.ttl', path)
    session = Session({'clinic': path}, tmp_path / 'cache', contract=pinned, read_only=True)
    assert not session.personal('clinic')['writable']
    with pytest.raises(PermissionError):
        session.personalise('clinic', {'iri': CLINIC + 'Room', 'marks': {'colour': '#000000'}})
    assert not (tmp_path / 'clinic.prontoview.json').exists()
    viewer = ReadOnlyViewer({'clinic': FIXTURES / 'clinic.ttl'}, tmp_path / 'cache2')
    assert viewer.answer('api/personal', {'source': 'clinic'})[0] == 404


def test_a_folder_opened_as_a_source_does_not_read_marks_as_statements(pinned, tmp_path):
    """V-36: a personal file in a folder opened as a source is JSON, and is never read as JSON-LD."""
    folder = tmp_path / 'clinic'
    folder.mkdir()
    shutil.copy(FIXTURES / 'clinic.ttl', folder / 'clinic.ttl')
    (folder / 'clinic.prontoview.json').write_text(json.dumps(personal.empty('clinic.ttl')))
    (folder / 'stray.json').write_text('{"@id": "https://example.org/stray", "http://www.w3.org/2000/01/rdf-schema#label": "Stray"}')
    from prontoview import index
    files = [p.name for p in index.source_files(folder)]
    assert 'clinic.prontoview.json' not in files and 'stray.json' in files   # planted: an ordinary JSON-LD file is still read
    assert personal.path_for(folder / 'clinic.ttl.gz') == folder / 'clinic.prontoview.json'
    assert personal.path_for(folder) == tmp_path / 'clinic.prontoview.json'


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_person_marks_terms_in_the_page(pinned, tmp_path):
    """V-36 to V-39 in the page: a colour, tags and a note set in the detail panel, said in words in the picture's text
    twin, kept beside the source, shown as text; a term moved in the picture stays put when the page opens again; the
    actions sit in one menu."""
    folder = tmp_path / 'project'
    folder.mkdir()
    path = folder / 'clinic.ttl'
    shutil.copy(FIXTURES / 'clinic.ttl', path)
    before = path.read_bytes()
    session = Session({'clinic': path}, tmp_path / 'cache', contract=pinned, edit=True)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f'http://127.0.0.1:{server.server_port}'
        run = subprocess.run(['node', str(HERE / 'browser/personal.cjs'), base, session.token, CLINIC + 'Room',
                              os.environ.get('PRONTOVIEW_PERSONAL_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    assert seen['saved'].startswith('Your annotations are kept in clinic.prontoview.json')
    assert seen['marks'] == 'Your colour #2a6f97. Your tags: estate, review. Your note: <b>not bold</b>'
    assert seen['noteIsText'] and seen['twin'].endswith('(your colour #2a6f97; your tags: estate, review)')
    assert seen['ringColour'] == 'rgb(42, 111, 151)'  # the ring of the term's shape in the diagram
    assert seen['tagList'] == ['estate (1)', 'review (1)']
    assert seen['menu'] == {'closed': True, 'items': seen['menu']['items'], 'opened': True}
    assert 'Create' in seen['menu']['items'] and 'Open a file' in seen['menu']['items']
    # The picture says it is busy while a new one is asked for, so nothing acts on the shapes it is about to replace.
    assert seen['busyWhileDrawing'] == 'true'
    assert seen['pinnedAfterReload'] and seen['viewAfterReload'] == 'picture', seen['where']
    kept = json.loads((folder / 'clinic.prontoview.json').read_text())
    assert kept['elements'][CLINIC + 'Room'] == {'label': 'Room', 'colour': '#2a6f97', 'tags': ['estate', 'review'], 'note': '<b>not bold</b>'}
    assert CLINIC + 'Room' in kept['layout']['pinned']
    assert path.read_bytes() == before


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_on_a_read_only_host_marks_are_kept_in_the_browser(tmp_path):
    """V-38: on a host's read-only build the marks are kept in the visitor's browser, outlive a reload, download as the
    file the local server would keep, and the host receives nothing but GET requests."""
    from test_site import FRAME, host
    viewer = ReadOnlyViewer({'clinic': FIXTURES / 'clinic.ttl'}, tmp_path / 'cache', frame=FRAME)
    server = host(viewer, 'secret')
    try:
        run = subprocess.run(['node', str(HERE / 'browser/personal-hosted.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/', 'secret'],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == [] and seen['writes'] == []
    assert seen['where'].startswith('Your annotations are kept in this browser only')
    assert seen['kept'] == 'Your tags: mine. Your note: Seen on the hosted view.'
    # Change 063: the person's colours, tags and notes are called annotations wherever the page names them.
    assert seen['menuItem'] == 'Download my annotations'
    assert seen['saidMarks'] == [], seen['saidMarks']
    assert seen['download']['name'] == 'clinic.prontoview.json'
    told = seen['download']['file']
    assert told['prontoview'] == 'personal' and told['version'] == 1
    assert [m['tags'] for m in told['elements'].values()] == [['mine']]
