"""Every reading a source declares, used in a real browser (changes 038 to 044).

The same fictional organisation as the unit tests: questions drawn as a heat map and a diagram, facets and start points,
a picture and a document beside the data, a crowded relation, two data sources compared and a reference that allows
"unknown". The page is driven by tests/browser/extensions.cjs, then a published site of the same files is opened."""
from __future__ import annotations

import functools
import http.server
import json
import os
import subprocess
import threading

import pytest

from prontoview.publish import publish
from prontoview.server import Session, make_server
from test_page import HERE, node_playwright
import test_readings as r
import test_references as refs

O, D = r.O, r.D


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_page_offers_every_new_reading(tmp_path):
    folder = tmp_path / 'org'
    folder.mkdir()
    (folder / 'org.ttl').write_text(r.ONTOLOGY)
    (folder / 'records.ttl').write_text(r.DATA)
    (folder / 'pictures').mkdir()
    (folder / 'pictures' / 'platform.png').write_bytes(r.PNG)
    (folder / 'docs').mkdir()
    (folder / 'docs' / 'charter.pdf').write_bytes(b'%PDF-1.4 a charter')
    run = r.DATA.replace('org:spend 120', 'org:spend 90').replace('d:bea a org:Person ; rdfs:label "Bea" ; org:memberOf d:payments .', '')
    (folder / 'run.ttl').write_text(run)
    (folder / 'crowd.ttl').write_text(r.crowd())
    (folder / 'costorg.ttl').write_text(refs.ONTOLOGY)
    (folder / 'costs.ttl').write_text(refs.DATA)
    names = ('org', 'records', 'run', 'crowd', 'costorg', 'costs')
    s = Session({n: folder / f'{n}.ttl' for n in names}, tmp_path / 'cache', edit=True,
                about={'records': {'ontology': 'org'}, 'run': {'ontology': 'org', 'note': 'simulated'},
                       'crowd': {'ontology': 'org'}, 'costs': {'ontology': 'costorg'}})
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    site = tmp_path / 'site'
    publish(site, [f'org={folder / "org.ttl"}', f'records={folder / "records.ttl"}'], maps=['records=org'])
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    handler.log_message = lambda *a: None
    static = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=static.serve_forever, daemon=True).start()
    try:
        drive = subprocess.run(['node', str(HERE / 'browser/extensions.cjs'), f'http://127.0.0.1:{server.server_port}', s.token,
                                f'http://127.0.0.1:{static.server_port}/', O, D],
                               capture_output=True, text=True, timeout=300, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert drive.returncode == 0, drive.stderr
        seen = json.loads(drive.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close(); static.shutdown(); static.server_close()

    # Opening another source by its address says the panel is busy until its term is shown (change 061).
    assert seen['busyWhileOpening'] == 'true'
    assert seen['errors'] == []
    # The first view's address names its source, its perspective and its focus, the first start point, and never the session token.
    assert seen['first'] == {'search': '', 'hash': '#source=org&perspective=concepts&focus=' + O + 'Team'}
    # Questions: a heat map with its numbers as text and its table, a diagram with its arrows, and an address for each.
    assert seen['heat']['cells'] >= 4 and sorted(seen['heat']['values']) == ['120', '30', '75']
    assert 'heat map' in seen['heat']['label'].lower() and len(seen['heat']['table']) == 3
    assert seen['heat']['pressed'].lower().startswith('question')
    assert sorted(seen['diagram']['nodes']) == ['Ask', 'Build', 'Triage']
    assert sorted(seen['diagram']['arrows']) == ['Ask to Triage', 'Triage to Build']
    assert 'question=' + O + 'Q-flow' in seen['diagram']['address']
    assert 'question=' + O + 'Q-heat' in seen['back']
    assert seen['refused'] == 'A question may not ask another service, so this one is not run'
    # Facets and start points, and a class opened as a table whose address says so.
    assert seen['start'] == ['Team', 'Platform']
    assert seen['facets'] == ['People', 'Work', 'Money']
    assert seen['classTable']['rows'] == ['Ada', 'Bea'] and 'class=' + O + 'Person' in seen['classTable']['address']
    # A picture beside the source, a document to open, a web link that is only a link, and what cannot be read.
    linked = seen['linked']
    assert linked['img'] == 'data:image/png;base64,' and linked['alt']
    assert linked['open'] == ['Open charter.pdf'] and seen['download'] == 'charter.pdf'
    assert linked['web'] == [['https://example.com/platform', 'noopener noreferrer nofollow']]
    assert len(linked['unavailable']) == 2
    assert 'How much does each team spend on each service?' in linked['questions']
    # A crowded relation of several classes, opened by class first.
    assert seen['classes'] == ['Person (14)', 'Service (4)', 'No class (3)']
    assert [t for t in seen['services'] if t.startswith('Service')] == ['Service 0', 'Service 1', 'Service 2', 'Service 3']
    # Two data sources compared, and the run's note on its items.
    assert seen['compare']['status'] == ('12 items in records, 11 items in run (simulated): 10 the same, 1 changed, '
                                         '1 only in the first, 0 only in the second.')
    assert seen['compare']['headings'] == ['Only in records (1)']
    assert seen['compare']['changed'] == ['Use 1 spend: 120 spend: 90']
    assert 'simulated' in seen['note']
    # A reference that allows "unknown".
    assert 'an item of Person or Team, or "unknown"' in seen['reference']['hint'] and 'unknown' in seen['reference']['options']
    assert 'Platform' in seen['found']
    # The published site answers the same question and shows the same picture, from what publish worked out.
    assert sorted(seen['publishedAnswer']) == ['Payments Bea', 'Platform Ada']
    assert seen['publishedPicture'].startswith('files/records/') and seen['publishedPicture'].endswith('.png')
    assert seen['publishedFacets'] == ['People', 'Work', 'Money']


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_term_opened_while_a_source_opens_keeps_the_focus(tmp_path, monkeypatch):
    # A planted slow reading: the source's facets take two seconds, so the person opens a term before the source has
    # finished opening. The source's start point must not take the focus from it afterwards.
    import time
    from prontoview import readings
    slow = readings.facets
    monkeypatch.setattr(readings, 'facets', lambda index: (time.sleep(2), slow(index))[1])
    (tmp_path / 'org.ttl').write_text(r.ONTOLOGY)
    (tmp_path / 'records.ttl').write_text(r.DATA)
    s = Session({'org': tmp_path / 'org.ttl', 'records': tmp_path / 'records.ttl'}, tmp_path / 'cache', about={'records': {'ontology': 'org'}})
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        drive = subprocess.run(['node', str(HERE / 'browser/opening.cjs'), f'http://127.0.0.1:{server.server_port}', s.token, D + 'bea'],
                               capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert drive.returncode == 0, drive.stderr
        seen = json.loads(drive.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen == {'shown': D + 'bea', 'errors': []}


def _late_focus(tmp_path, monkeypatch, what):
    # A planted slow answer: every focus but Bea's takes two seconds, so the source's start point is answered after the
    # person has moved on.
    import time
    from prontoview import views
    quick = views.focus
    monkeypatch.setattr(views, 'focus', lambda index, iri: (iri != D + 'bea' and time.sleep(2), quick(index, iri))[1])
    (tmp_path / 'org.ttl').write_text(r.ONTOLOGY)
    (tmp_path / 'records.ttl').write_text(r.DATA)
    s = Session({'org': tmp_path / 'org.ttl', 'records': tmp_path / 'records.ttl'}, tmp_path / 'cache', about={'records': {'ontology': 'org'}})
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        drive = subprocess.run(['node', str(HERE / 'browser/latefocus.cjs'), f'http://127.0.0.1:{server.server_port}', s.token, what],
                               capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert drive.returncode == 0, drive.stderr
        return json.loads(drive.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_focus_answered_late_does_not_draw_over_a_later_one(tmp_path, monkeypatch):
    # The person opens Bea; the late answer must be dropped, leaving Bea's panel as it was drawn (change 048).
    assert _late_focus(tmp_path, monkeypatch, D + 'bea') == {'shown': D + 'bea', 'kept': True, 'errors': []}


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_focus_answered_late_does_not_draw_over_the_create_panel(tmp_path, monkeypatch):
    # The person asks to create a source; the late answer must not replace the Create panel (change 054).
    assert _late_focus(tmp_path, monkeypatch, 'create') == {'shown': ['Create'], 'busy': False, 'errors': []}
