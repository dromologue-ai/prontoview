"""The page in a real browser (design: every picture has a text twin; S-03). Runs where Node and Playwright are
installed, which continuous integration arranges."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading

import pytest

from prontoview.server import Session, make_server

HERE = Path(__file__).resolve().parent


def node_playwright():
    if not shutil.which('node'):
        return None
    root = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
    probe = subprocess.run(['node', '-e', "require('playwright')"], capture_output=True, env=dict(os.environ, NODE_PATH=root))
    return root if probe.returncode == 0 else None


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_search_picture_twin_and_tree_work_in_a_browser(pinned, tmp_path):
    path = tmp_path / 'example.ttl'
    text = pinned.files['kit/fixtures/example.ttl'].decode()
    # A label that would run as markup if the page ever rendered source text as HTML.
    text += '\n<https://example.org/x#planted> <http://www.w3.org/2000/01/rdf-schema#label> "<img src=x onerror=alert(1)> retention planted" .\n'
    path.write_text(text)
    session = Session({'example': path}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/page.cjs'), url, os.environ.get('PRONTOVIEW_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['renderer'] in ('webgl', '2d')
    assert seen['expanded'] == 'true'
    assert 'retention' in seen['focus']
    assert seen['picture'] == seen['twin'] and len(seen['picture']) > 3
    assert seen['injected'] == 0
    assert 'PracticeShape' in seen['shapes'] or seen['focus'].startswith('<img')
    assert seen['treeFocus'] == 'treeitem'
    assert seen['errors'] == []


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_map_opens_clusters_and_reports_its_frame_rate(pinned, tmp_path):
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    session = Session({'example': path}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/map.cjs'), url, os.environ.get('PRONTOVIEW_MAP_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['labels'] >= 1 and seen['twin'] >= seen['labels']
    assert seen['opened']
    assert seen['errors'] == []
    print('map frame rate with 50,000 tiles:', seen['fps'])
    # The 60-frame budget is held on a machine with a GPU; a software renderer only has to keep the map usable.
    assert seen['fps'] >= int(os.environ.get('PRONTOVIEW_MIN_FPS', '10'))


@pytest.mark.pronto
@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_pronto_record_is_edited_from_the_inputs_pronto_gives(pinned, tmp_path):
    from conftest import PRONTO, pronto_available
    from prontoview.conformance import _ProntoService
    from prontoview.server import Authoring
    if not pronto_available():
        pytest.skip('needs a Pronto checkout (PRONTO_CHECKOUT)')
    service = _ProntoService(PRONTO, pinned.files['kit/fixtures/example.json'], tmp_path)
    # The page shows the fixture's graph, so its records are the ones the catalogue holds.
    (service.root / 'framework/ontology/catalogue.ttl').write_bytes(pinned.files['kit/fixtures/example.ttl'])
    os.environ['PRONTOVIEW_TEST_TOKEN'] = service.token
    session = Session({}, tmp_path / 'cache', Authoring(service.url, 'PRONTOVIEW_TEST_TOKEN'), {'pronto:fixture': service.root}, contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        before = service.catalogue()['document']
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/edit.cjs'), url, os.environ.get('PRONTOVIEW_EDIT_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
        after = service.catalogue()['document']
    finally:
        server.shutdown(); server.server_close()
        service.stop()
    practice = next(p for p in before['practices'] if p['id'] == seen['values']['id'])
    assert seen['values']['statement'] == practice['statement'] and seen['values']['discipline'] == practice['discipline']
    assert seen['values']['measure'].split('\n') == practice['proof']
    assert 'save-practice' in seen['forms'] and seen['notes'] == []
    assert seen['message'].startswith('Pronto accepted'), seen['message']
    assert next(p for p in after['practices'] if p['id'] == practice['id']) == practice
    assert seen['errors'] == []


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_file_of_ones_own_is_edited_in_the_page_and_undone(pinned, tmp_path):
    from test_editing import TEXT
    import pyoxigraph as ox
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    session = Session({'onto.ttl': path}, tmp_path / 'cache', contract=pinned, edit=True)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/fileedit.cjs'), url, os.environ.get('PRONTOVIEW_FILE_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['added'].startswith('Saved') and 'Ship' in seen['labels']
    assert seen['created'].startswith('Saved') and 'Barge' in seen['focus']
    assert seen['removed'].startswith('Saved') and seen['undone'].startswith('Saved')
    graph = {(str(t.subject), str(t.predicate), str(t.object)) for t in ox.parse(path.read_bytes(), format=ox.RdfFormat.TURTLE)}
    vessel, barge = '<https://example.org/onto#Vessel>', '<https://example.org/onto#Barge>'
    assert (vessel, '<http://www.w3.org/2000/01/rdf-schema#label>', '"Ship"@en') in graph  # the removal was undone
    assert (barge, '<http://www.w3.org/2000/01/rdf-schema#subClassOf>', vessel) in graph
    assert [c['note'] for c in session.files['onto.ttl'].changes()][:3] == ['Add a statement', 'Add Barge', 'Remove label']
    assert seen['errors'] == []


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_labels_never_overlap_around_a_crowded_focus(pinned, tmp_path):
    # Ten parents and eleven children with long labels: more than one row holds on either side.
    sub = '<http://www.w3.org/2000/01/rdf-schema#subClassOf>'
    label = '<http://www.w3.org/2000/01/rdf-schema#label>'
    lines = [f'<https://example.org/c#hub> {label} "crowded hub" .']
    for i in range(10):
        lines += [f'<https://example.org/c#hub> {sub} <https://example.org/c#p{i}> .',
                  f'<https://example.org/c#p{i}> {label} "parent with a long descriptive label {i}" .']
    for i in range(11):
        lines += [f'<https://example.org/c#k{i}> {sub} <https://example.org/c#hub> .',
                  f'<https://example.org/c#k{i}> {label} "child with a long descriptive label {i}" .']
    path = tmp_path / 'crowd.nt'
    path.write_text('\n'.join(lines) + '\n')
    session = Session({'crowd': path}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/crowd.cjs'), url, 'crowded', os.environ.get('PRONTOVIEW_CROWD_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['labels'] >= 22
    assert seen['overlaps'] == []
    assert seen['errors'] == []
