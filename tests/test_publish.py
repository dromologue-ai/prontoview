"""Publishing a few small sources as a static site (change 027): `prontoview publish` writes the page and the sources,
any file server shows them read-only with every view answered in the browser, and bad settings are refused."""
import functools
import http.server
import json
import os
import subprocess
import threading

import pytest

from prontoview.cli import main
from prontoview.publish import PublishError, publish
from test_page import HERE, node_playwright

ONTOLOGY = '''@prefix act: <https://example.org/ns/actions#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
act: a owl:Ontology ; rdfs:label "Meeting actions" .
act:Action a owl:Class ; rdfs:label "Action" ; rdfs:comment "Work someone agreed to do." .
act:Person a owl:Class ; rdfs:label "Person" .
act:owner a owl:ObjectProperty ; rdfs:label "owner" .
act:status a owl:ObjectProperty ; rdfs:label "status" .
act:open a skos:Concept ; skos:prefLabel "Open" .
act:done a skos:Concept ; skos:prefLabel "Done" .
act:ActionShape a sh:NodeShape ; sh:targetClass act:Action ;
  sh:property [ sh:path act:owner ; sh:maxCount 1 ; sh:message "An action has at most one owner." ] ;
  sh:property [ sh:path act:status ; sh:minCount 1 ; sh:in ( act:open act:done ) ; sh:message "An action is open, done or dropped." ] .
'''
DATA = '''@prefix act: <https://example.org/ns/actions#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix : <https://example.org/records/> .
:tom a act:Person ; rdfs:label "Tom" .
:dev a act:Person ; rdfs:label "Dev" .
:troughs a act:Action ; rdfs:label "Get quotes" ; act:owner :tom, :dev ; act:status act:open .
:council a act:Action ; rdfs:label "Write to the council" ; act:status "unassigned" .
:keys a act:Action ; rdfs:label "Cut spare keys" ; act:owner :tom ; act:status act:done .
'''


def files(tmp_path):
    (tmp_path / 'onto.ttl').write_text(ONTOLOGY)
    (tmp_path / 'data.ttl').write_text(DATA)
    return tmp_path / 'onto.ttl', tmp_path / 'data.ttl'


def test_publish_writes_the_page_the_sources_and_what_names_them(tmp_path):
    onto, data = files(tmp_path)
    out = tmp_path / 'site'
    assert main(['publish', str(out), '--source', f'actions={onto}', '--source', f'first={data}', '--map', 'first=actions',
                 '--title', 'actions=Meeting actions', '--title', 'first=First draft', '--home', '../', '--page-title', 'An example']) == 0
    told = json.loads((out / 'sources.json').read_text())
    assert [s['name'] for s in told['sources']] == ['actions', 'first']
    assert told['sources'][1] == {'name': 'first', 'file': 'sources/first.ttl', 'title': 'First draft', 'kind': 'data', 'ontology': 'actions'}
    assert told['kit']['archetypes'] and told['contract']['version']
    page = (out / 'index.html').read_text()
    assert '<meta name="prontoview-published" content="sources.json">' in page and '<title>An example</title>' in page
    assert '{{token}}' not in page and (out / 'static/app.js').is_file() and (out / 'sources/actions.ttl').read_text() == ONTOLOGY + '\n'


def test_the_page_the_server_serves_never_asks_for_published_sources():
    # Only a page publish wrote names the file, so the local server and every host keep asking their own API.
    from prontoview.publish import STATIC
    assert 'prontoview-published' not in (STATIC / 'index.html').read_text()


@pytest.mark.parametrize('change, refusal', [
    (dict(sources=['Bad Name=x.ttl']), 'lower-case letters'),
    (dict(sources=['a=missing.ttl']), 'There is no file'),
    (dict(maps=['a=nowhere']), 'must be a source given'),
    (dict(maps=['b=a']), 'not a source given with --source'),
    (dict(about=['a=spreadsheet']), 'must be one of'),
    (dict(home='javascript:alert(1)'), '--home must be'),
    (dict(sources=[]), 'at least one source'),
])
def test_publish_refuses_what_the_page_could_not_show(tmp_path, change, refusal):
    onto, _ = files(tmp_path)
    settings = dict(sources=[f'a={onto}'], about=[], titles=[], descriptions=[], maps=[], home=None)
    settings.update(change)
    if 'missing.ttl' in str(settings['sources']):
        settings['sources'] = [str(s).replace('missing.ttl', str(tmp_path / 'missing.ttl')) for s in settings['sources']]
    with pytest.raises(PublishError, match=refusal):
        publish(tmp_path / 'site', settings['sources'], settings['about'], settings['titles'], settings['descriptions'],
                settings['maps'], settings['home'])


def test_publish_refuses_a_file_that_is_not_turtle(tmp_path):
    bad = tmp_path / 'bad.ttl'
    bad.write_text('this is not turtle .')
    with pytest.raises(PublishError, match='not valid Turtle'):
        publish(tmp_path / 'site', [f'a={bad}'])


def test_publish_refuses_more_statements_than_a_page_can_hold(tmp_path, monkeypatch):
    # Spec 011 H-04: the limit is 200,000 statements (change 045); a planted limit below the example's size must be refused.
    import prontoview.publish as published
    onto, _ = files(tmp_path)
    monkeypatch.setattr(published, 'LIMIT', 1)
    with pytest.raises(PublishError, match='publish no more than 1'):
        publish(tmp_path / 'site', [f'a={onto}'])
    assert not (tmp_path / 'site' / 'sources.json').exists()


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_plain_file_server_shows_the_published_sources_and_their_faults(tmp_path):
    onto, data = files(tmp_path)
    out = tmp_path / 'site'
    publish(out, [f'actions={onto}', f'first={data}'], titles=['actions=Meeting actions', 'first=First draft'], maps=['first=actions'])
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    handler.log_message = lambda *a: None
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['node', str(HERE / 'browser/published.cjs'), f'http://127.0.0.1:{server.server_port}/',
                              os.environ.get('PRONTOVIEW_PUBLISHED_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['first'] == 'Meeting actions' and seen['sources'] == ['Meeting actions', 'First draft']
    assert seen['brand'] == {'tag': 'SPAN', 'href': None}  # change 067: no home named, so the title links nowhere
    assert 'Meeting actions' in seen['eyebrow']
    assert seen['summary'].endswith('2 do not.'), seen['summary']
    assert seen['problems'] == ['An action has at most one owner.', 'An action is open, done or dropped.']
    assert seen['downloadHidden'] and seen['stored'] is None  # published sources are not drafts and are never kept
    assert seen['errors'] == []
    # The host is asked for the page, what names the sources and the sources: no API, no write.
    assert seen['asked'] == ['GET /', 'GET /sources.json', 'GET /sources/actions.ttl', 'GET /sources/first.ttl']


def test_a_published_site_carries_its_readings_and_no_local_path(tmp_path):
    # Spec 005 V-24 and 011 H-01 (changes 040 to 043): the questions, answers, facets and linked files are written beside
    # the source; each linked file beside it is copied once and named by its place in the site.
    import test_readings as r
    (tmp_path / 'org.ttl').write_text(r.ONTOLOGY)
    (tmp_path / 'records.ttl').write_text(r.DATA)
    (tmp_path / 'pictures').mkdir()
    (tmp_path / 'pictures' / 'platform.png').write_bytes(r.PNG)
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'docs' / 'charter.pdf').write_bytes(b'%PDF-1.4 a charter')
    out = tmp_path / 'site'
    told = publish(out, [f'org={tmp_path / "org.ttl"}', f'records={tmp_path / "records.ttl"}'], maps=['records=org'])
    entries = {e['name']: e for e in told['sources']}
    assert entries['records']['readings'] == 'readings/records.json'
    readings = json.loads((out / 'readings' / 'records.json').read_text())
    assert [q['words'] for q in readings['questions']['items']][:2] == ['A question that changes things', 'A question that only asks']
    assert sorted(tuple(c['label'] for c in row) for row in readings['answers'][r.O + 'Q-members']['rows']) == [('Payments', 'Bea'), ('Platform', 'Ada')]
    linked = {f['name']: f for f in readings['linked'][r.D + 'platform']}
    assert linked['platform.png']['url'] == 'files/records/1.png' and (out / 'files' / 'records' / '1.png').read_bytes() == r.PNG
    assert linked['charter.pdf']['where'] == 'local' and linked['missing.png']['where'] == 'unavailable'
    assert linked['platform']['address'] == 'https://example.com/platform'
    # No folder of the publisher's computer reaches the site, in any file it wrote.
    for written in out.rglob('*.json'):
        assert str(tmp_path) not in written.read_text() and 'file:' not in written.read_text(), written
    # A source that declares none of these has no readings file, so the page asks for nothing more.
    plain = tmp_path / 'plain'
    onto, _ = files(tmp_path)
    publish(plain, [f'a={onto}'])
    assert not (plain / 'readings').exists()


# Issue #51: classes under a parent the source only names, such as prov:Entity, the way most real ontologies are written.
SHOP = '''@prefix : <https://example.org/shop#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:Order a owl:Class ; rdfs:label "Order" ; rdfs:subClassOf prov:Entity .
:Invoice a owl:Class ; rdfs:label "Invoice" ; rdfs:subClassOf prov:Entity .
:Delivery a owl:Class ; rdfs:label "Delivery" ; rdfs:subClassOf prov:Activity .
:Return a owl:Class ; rdfs:label "Return" ; rdfs:subClassOf prov:Activity .
:Item a owl:Class ; rdfs:label "Item" .
:Book a owl:Class ; rdfs:label "Book" ; rdfs:subClassOf :Item .
:Note a owl:Class ; rdfs:label "Note" .
'''


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_published_hierarchy_has_the_tops_the_server_gives(tmp_path):
    """Issue #51, spec 005 V-50: a published view's map and outline start from the same tops as the server's reading,
    parents the source only names included. Planted defect: the page's reading before the fix drew only Item."""
    from prontoview import index, views
    source = tmp_path / 'shop.ttl'
    source.write_text(SHOP)
    ix = index.open_source(source, tmp_path / 'cache')
    server_map = sorted(i['label'] for i in views.map_view(ix, None, 100, layer='ontology', perspective='hierarchy')['items'])
    server_tops = [i['label'] for i in views.roots(ix, 0, 100, 'ontology', 'hierarchy')['items']]
    assert server_map == ['Activity', 'Entity', 'Item']
    out = tmp_path / 'site'
    publish(out, [f'shop={source}'])
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    handler.log_message = lambda *a: None
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['node', str(HERE / 'browser/tops.cjs'), f'http://127.0.0.1:{server.server_port}/'],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    assert seen['map'] == server_map
    assert sorted(seen['outline']) == sorted(server_tops), (seen['outline'], server_tops)
