"""Change 100: a page that explains something step by step links each step to what it touched. An address marks several items
together (spec 005 V-65), carries a way back to the step (spec 011 V-66), and the host may show the view inside its own page
(V-67) in a compact form (V-68). Judged in a real browser against a host, another site, the local server and published sites."""
from __future__ import annotations

from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import subprocess
import threading
from urllib.parse import parse_qs, urlsplit

import pytest

from prontoview import diagram, index
from prontoview.hosted import ReadOnlyViewer
from prontoview.publish import PublishError, publish
from prontoview.server import SECURITY_HEADERS, STATIC, Session, make_server, security_headers
from test_page import node_playwright

HERE = Path(__file__).parent
EX, T = 'https://example.org/clinic/', 'https://example.org/terms#'
TERMS = f'''@prefix t: <{T}> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
<https://example.org/terms> a owl:Ontology ; rdfs:label "Clinic terms" .
t:areas a skos:ConceptScheme ; rdfs:label "Areas" .
t:people a skos:Concept ; skos:prefLabel "People" ; skos:topConceptOf t:areas .
t:Agent a owl:Class ; rdfs:label "Agent" .
t:Person a owl:Class ; rdfs:label "Person" ; rdfs:subClassOf t:Agent ; dct:subject t:people .
t:Group a owl:Class ; rdfs:label "Group" ; rdfs:subClassOf t:Agent .
t:Dataset a owl:Class ; rdfs:label "Dataset" .
t:Scan a owl:Class ; rdfs:label "Scan" ; rdfs:subClassOf t:Dataset .
t:holds a owl:ObjectProperty ; rdfs:label "holds" ; rdfs:domain t:Group ; rdfs:range t:Dataset .
t:in a owl:ObjectProperty ; rdfs:label "is in" ; rdfs:domain t:Person ; rdfs:range t:Group .
t:next a owl:ObjectProperty ; rdfs:label "next" ; rdfs:domain t:Dataset ; rdfs:range t:Dataset .
'''
# Ada is in ten groups of twelve others each, so one drawing round her is full long before the end of the chain of datasets.
RECORDS = f'''@prefix : <{EX}> .
@prefix t: <{T}> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
:ada a t:Person ; rdfs:label "Ada" ; t:in {', '.join(f':group{i}' for i in range(10))} .
:bob a t:Person ; rdfs:label "Bob" ; t:in :group1 .
:scans a t:Scan ; rdfs:label "Scans" ; t:next :far1 .
''' + ''.join(f':group{i} a t:Group ; rdfs:label "Group {i}" .\n' for i in range(10)) \
    + ''.join(f':p{i}x{n} a t:Person ; rdfs:label "Person {i} {n}" ; t:in :group{i} .\n' for i in range(10) for n in range(12)) \
    + ''.join(f':far{i} a t:Dataset ; rdfs:label "Far {i}"' + (f' ; t:next :far{i + 1}' if i < 40 else '') + ' .\n' for i in range(1, 41))
FRAME = b'''<!DOCTYPE html><html lang="en-GB"><title>A step</title><body style="margin:0"><button id="before">Before</button>
<iframe title="What this step touched" style="width:100%;height:90vh;border:0"></iframe><button>After</button>
<script>const f = document.querySelector('iframe'), q = decodeURIComponent(location.search.slice(1));
if (q === 'sandbox') f.setAttribute('sandbox', 'allow-scripts'); else if (q) f.src = q;</script>'''


def site(viewers: dict[str, ReadOnlyViewer] | None = None, folder: Path | None = None):
    """A site: pages that try to frame a view, the web build with each host's own answers and headers, or a plain folder."""
    # What may be sent is listed before anyone asks, so an address only picks from the list and never makes a path (change 100).
    served, build = (({f.relative_to(base).as_posix(): f for f in base.rglob('*') if f.is_file()} if base else {}) for base in (folder, STATIC))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, body, kind, headers=None):
            self.send_response(status)
            for key, value in {'Content-Type': kind, 'Content-Length': str(len(body)), **(headers or {})}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == '/frame.html':
                return self.send(200, FRAME, 'text/html')
            _, first, *rest = url.path.split('/')
            viewer, path = (viewers or {}).get(first), '/'.join(rest)
            if viewer is not None:
                if path.startswith('api/'):
                    status, told = viewer.answer(path, {k: v[-1] for k, v in parse_qs(url.query).items()})
                    return self.send(status, json.dumps(told).encode(), 'application/json')
                if not path:
                    return self.send(200, (STATIC / 'index.html').read_text().replace('{{token}}', '').encode(), 'text/html; charset=utf-8', viewer.headers)
                file = build.get(path.removeprefix('static/'))
            else:
                file = served.get(url.path.strip('/') or 'index.html')
            if file is not None:
                return self.send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or 'application/octet-stream')
            self.send(200 if url.path.startswith('/steps/') else 404, b'<!DOCTYPE html><title>A step</title>', 'text/html')
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_port}/'


@pytest.fixture(scope='module')
def files(tmp_path_factory):
    folder = tmp_path_factory.mktemp('clinic')
    (folder / 'terms.ttl').write_text(TERMS)
    (folder / 'records.ttl').write_text(RECORDS)
    return folder


@pytest.fixture(scope='module')
def seen(files, tmp_path_factory):
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    sources = {'terms': files / 'terms.ttl', 'records': files / 'records.ttl', 'opened': files / 'records.ttl'}
    about = {'records': {'ontology': 'terms'}, 'opened': {'ontology': 'terms', 'open': 'data'}}
    cache = tmp_path_factory.mktemp('cache')
    told = dict(about=about, home='../', home_label='Back to our site')
    host, host_url = site({'viewer': ReadOnlyViewer(sources, cache, framing='same-origin', **told), 'closed': ReadOnlyViewer(sources, cache, **told)})
    other, other_url = site()
    given = [f'terms={files / "terms.ttl"}', f'records={files / "records.ttl"}']
    shut, shared, unlimited = (tmp_path_factory.mktemp(n) for n in ('shut', 'shared', 'unlimited'))
    publish(shut, given, maps=['records=terms'], framing='none')
    publish(unlimited, given, maps=['records=terms'])
    publish(shared, given, maps=['records=terms'], framing='same-origin')
    published, published_url = site(folder=shut)
    framed, framed_url = site(folder=shared)
    unset, unset_url = site(folder=unlimited)
    session = Session({'records': files / 'records.ttl'}, cache, read_only=True)
    local = make_server(session)
    threading.Thread(target=local.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['node', str(HERE / 'browser/arrival.cjs'), host_url, other_url, f'http://127.0.0.1:{local.server_port}/?token={session.token}',
                              published_url, framed_url, unset_url, os.environ.get('PRONTOVIEW_ARRIVAL_SHOTS', '')],
                             capture_output=True, text=True, timeout=240, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        for server in (host, other, published, framed, unset, local):
            server.shutdown()
            server.server_close()


def test_the_tests_own_site_sends_only_what_it_lists(files):
    """A planted way out of the folder is refused: the address is looked up, never joined to a path."""
    (files / 'site').mkdir(exist_ok=True)
    (files / 'site/index.html').write_text('listed')
    server, _ = site(folder=files / 'site')
    try:
        for path, status in (('/', 200), ('/index.html', 200), ('/../terms.ttl', 404), (f'/{files}/terms.ttl', 404), ('//etc/passwd', 404)):
            ask = HTTPConnection('127.0.0.1', server.server_port, timeout=10)
            ask.request('GET', path)
            assert ask.getresponse().status == status, path
            ask.close()
    finally:
        server.shutdown()
        server.server_close()


FOUR = ['Ada, Person, in focus, marked', 'Far 40, Dataset, marked', 'Group 9, Group, marked', 'Scans, Scan, marked']


def test_an_address_marks_several_items_in_the_drawing_and_in_its_words(seen):
    """The fourth item is forty steps from the others, far past what one drawing holds: drawn round the first alone, as
    before, it is missing (the planted defect, held by the test of the drawing itself below)."""
    four = seen['four']
    assert four['strip'] == {'items': ['Ada', 'Group 9', 'Scans', 'Far 40'], 'missing': '', 'notes': []}
    assert four['marks']['shapes'] == FOUR == four['marks']['twin'] and four['marks']['rings'] == 4
    assert four['marks']['focus'] == 'Ada' and four['marks']['view'] == 'Data \u00b7 Graph'
    # Each is in sight at first, and none is under the zoom buttons or the strip at the drawing's foot.
    assert four['marks']['outside'] == 0 == seen['compact']['marks']['outside'] == seen['ownWindow']['outside']
    assert seen['reloaded'] == FOUR and seen['errors'] == []


def test_the_marks_stay_while_a_person_moves_and_can_be_cleared(seen):
    assert seen['moved']['marks']['focus'] == 'Scans' and 'Ada, Person, marked' in seen['moved']['marks']['shapes']
    assert seen['returned'] == 'Ada'
    cleared = seen['cleared']
    assert cleared['strip'] is None and cleared['shapes'] == [] and 'items=' not in cleared['hash'] and cleared['at'] == 'view'


def test_an_item_the_source_does_not_hold_is_named_and_the_others_kept(seen):
    unknown = seen['unknown']
    assert unknown['strip']['items'] == ['Ada', 'Scans', 'Group 9'] and len(unknown['shapes']) == 3
    assert unknown['strip']['missing'] == f'Not found in this source: {EX}nobody"><b>x</b>' and unknown['markup'] == 0
    # With none of them held, the source opens where it would have, and says so.
    assert seen['none']['strip']['items'] == [] and 'no-one' in seen['none']['strip']['missing'] and seen['none']['focus']
    assert seen['many']['shapes'] == 12 and seen['many']['strip']['notes'] == ['The link names 2 more; only the first 12 are read.']


def test_every_drawing_marks_what_it_holds_and_says_what_it_does_not(seen):
    told = seen['ontology']
    assert told['hierarchy']['shapes'] == ['Agent, class, marked', 'Person, class, in focus, marked', 'holds, object link, marked']
    assert told['links']['shapes'] == told['links uml']['shapes'] == ['Agent, class, marked', 'Group holds Dataset (object link), marked',
                                                                      'Person, class, in focus, marked']
    assert told['concepts']['shapes'] == ['People, concept, in focus, marked']
    assert told['concepts']['strip']['items'] == ['Person (marked at People)', 'Agent (not in this drawing)', 'holds (not in this drawing)']
    assert told['hierarchy map']['tiles'] == {'drawn': 1, 'twin': ['Agent 3 terms, marked']}
    assert seen['ring']['named'] == ['Ada, marked'] == seen['ring']['twin'] and 'view=picture' in seen['ring']['hash']
    assert seen['ring']['strip']['items'][1] == 'Group 9 (not in this drawing)'
    # A published site, read in the browser, marks and says exactly what the reading code does.
    assert seen['published'] == told and seen['ownWindow']['shapes'] == FOUR
    # Opened as data there is no drawing: the items are listed over the first one's page, and open from the list.
    assert len(seen['asData']['strip']['items']) == 4 and seen['asData']['heading'] == 'Ada'
    assert len(seen['asDataMoved']['strip']['items']) == 4 and seen['asDataMoved']['heading'] == 'Group 9'


def test_a_reader_goes_back_to_the_step_they_came_from(seen):
    back = seen['back']
    assert back['bar']['href'].endswith('/steps/3?at=a%2Fb#here') and back['about']['href'] == back['title'] == back['bar']['href']
    # The label is text: its markup is shown as written, and the mark that turns text round is gone.
    assert back['bar']['words'] == '\u2190 Back to <b>step</b> 3' and back['markup'] == 0
    assert seen['backKept'] == back and seen['followed'] == back['bar']['href'] and seen['sent'] == []
    assert seen['unlabelled']['bar']['words'] == '\u2190 Back to the page you came from'


def test_a_return_link_that_could_leave_the_site_is_dropped_and_the_hosts_own_stands(seen):
    """Twenty-seven planted links: other sites by scheme, by two slashes, backslashes, white space and control characters,
    slashes written in code once and twice over, dots that work out to two slashes, and script in every place."""
    assert seen['refused'] == {}
    assert seen['refusedAtFirst']['bar'] is None and seen['refusedAtFirst']['about']['words'] == 'Back to our site'


def test_only_pages_of_the_same_origin_may_frame_a_view_and_only_where_that_is_allowed(seen):
    shown = {name: told if name == 'sandboxed' else told['shown'] for name, told in seen['frames'].items() if not name.startswith('open')}
    assert shown == {'same': True, 'other': False, 'closedSame': False, 'closedOther': False, 'publishedSame': False, 'publishedOther': False,
                     'framedSame': True, 'framedOther': False, 'nested': False, 'sandboxed': False}
    assert 'cannot be shown inside another page' in seen['frames']['publishedOther']['words']
    assert seen['serverFrames'] == [False, False]


def test_a_published_site_with_no_limit_set_is_framed_as_before(seen, files, tmp_path):
    assert [seen['frames'][name]['shown'] for name in ('openSame', 'openOther', 'openPlain')] == [True, True, True]
    publish(tmp_path / 'plain', [f'terms={files / "terms.ttl"}'])
    assert 'prontoview-framing' not in (tmp_path / 'plain/index.html').read_text()


def test_the_compact_form_is_the_drawing_its_words_and_the_details_by_keyboard(seen):
    told = seen['compact']
    assert told['first'] == {'bar': ['Show as text', 'Details'], 'drawing': True, 'words': False, 'detail': 'Ada', 'skip': '#view', 'sideways': False}
    assert told['text']['words'] and not told['text']['drawing'] and told['text']['bar'][0] == 'Show as a picture'
    for name in ('Skip to the view', 'Show as text', 'Details', 'Ada, Person, in focus, marked', 'Far 40, Dataset, marked', 'Close the details'):
        assert name in told['reached'], name
    assert not any('Search' in name or 'Menu' in name for name in told['reached'])
    # Moving in the frame adds no step to the page round it, whose Back button stays its own.
    assert told['opened']['detail'] == 'Group 9' and told['opened']['steps'] == 0 and told['closed'] is False
    # The page round it moves the view to the next step by its address alone.
    assert told['next'] == {'strip': {'items': ['Scans', 'Bob'], 'missing': '', 'notes': []},
                            'shapes': ['Bob, Person, marked', 'Scans, Scan, in focus, marked']}
    assert told['phone']['drawing'] and not told['phone']['sideways']


def test_an_address_that_uses_none_of_this_opens_as_before(seen):
    plain = seen['plain']
    assert plain['strip'] is None and not plain['compact'] and plain['leads']['bar'] is None and plain['leads']['about']['words'] == 'Back to our site'
    assert plain['hash'].split('#')[1] == 'source=records&layer=data&focus=https%3A%2F%2Fexample.org%2Fclinic%2Fada'


def test_the_drawing_holds_every_item_named_and_refuses_one_it_cannot_find(files, tmp_path):
    ix = index.open_source([files / 'records.ttl'], tmp_path, ontology=[files / 'terms.ttl'])
    try:
        asked = [EX + 'ada', EX + 'far40']
        alone = diagram.diagram(ix, 'data', asked[0])
        assert EX + 'far40' not in {n['iri'] for n in alone['nodes']}   # why the drawing is asked for them
        assert alone == diagram.diagram(ix, 'data', asked[0], named=[]) and not any('named' in n for n in alone['nodes'])
        both = diagram.diagram(ix, 'data', asked[0], named=asked)
        assert sorted(n['iri'] for n in both['nodes'] if n.get('named')) == asked and len(both['nodes']) == both['limit']
        with pytest.raises(KeyError):
            diagram.diagram(ix, 'data', asked[0], named=[EX + 'nobody'])
        with pytest.raises(ValueError, match='at most 12'):
            diagram.diagram(ix, 'data', named=[f'{EX}far{i}' for i in range(1, 14)])
    finally:
        ix.close()


def test_framing_is_refused_unless_asked_for_and_never_opened_to_another_site(files, tmp_path):
    told = {'terms': files / 'terms.ttl'}
    assert security_headers() == SECURITY_HEADERS == ReadOnlyViewer(told, tmp_path / 'cache').headers
    assert "frame-ancestors 'none'" in SECURITY_HEADERS['Content-Security-Policy']
    allowed = ReadOnlyViewer(told, tmp_path / 'cache', framing='same-origin').headers
    assert allowed == {**SECURITY_HEADERS, 'Content-Security-Policy': SECURITY_HEADERS['Content-Security-Policy'].replace("frame-ancestors 'none'", "frame-ancestors 'self'")}
    for wrong in ('*', 'https://example.com', 'any', ''):
        with pytest.raises(ValueError, match='same-origin'):
            ReadOnlyViewer(told, tmp_path / 'cache', framing=wrong)
        with pytest.raises(PublishError, match='none, same-origin'):
            publish(tmp_path / 'refused', [f'terms={files / "terms.ttl"}'], framing=wrong)
    assert not (tmp_path / 'refused').exists()
