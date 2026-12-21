"""The site acceptance test (spec 002 R-06), run against a stand-in for the Pronto site's host: the read-only web
build served under /pronto/viewer/ by a host that answers the reading paths through ReadOnlyViewer, behind a preview
header, with scripts from its own origin only. The same script runs against the live site in .github/workflows/site.yml."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qsl, urlsplit

import pytest

from prontoview.hosted import ReadOnlyViewer

from test_page import HERE, node_playwright
from test_editing import TEXT
from test_sources import VOCABULARY

ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'tools'))
import web_build  # noqa: E402

# Pronto's viewer policy, with the font-src the viewer's own typefaces need (ProntoView change 014).
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; "
       "frame-ancestors 'none'")
NO_FONTS = CSP.replace(" font-src 'self';", '')
FRAME = {'brand': 'Dromologue', 'product': 'Pronto', 'href': '../../',
         'nav': [{'href': '../../overview', 'label': 'Overview'}, {'href': '../../explore', 'label': 'Explore', 'current': True},
                 {'href': '../../build', 'label': 'Build'}, {'href': '../../account', 'label': 'Account'},
                 {'href': 'javascript:alert(1)', 'label': 'Planted'}],
         'section': [{'href': '../library', 'label': 'Library'}, {'href': './', 'label': 'Ontology viewer', 'current': True}]}
RULE = ('@prefix sh: <http://www.w3.org/ns/shacl#> .\n'
        'ex:VesselShape a sh:NodeShape ; sh:targetClass ex:Vessel ; sh:property [ sh:path rdfs:label ; sh:minCount 1 ] .\n')
# The demo's records: two tankers, one with no label, which the demo's rule requires.
RECORDS = ('@prefix ex: <https://example.org/onto#> .\n@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'
           '<https://example.org/records/t1> a ex:Tanker ; rdfs:label "Tanker one" .\n<https://example.org/records/t2> a ex:Tanker ; ex:built "1999" .\n')
TYPES = {'.css': 'text/css', '.js': 'application/javascript', '.woff2': 'font/woff2'}


def host(viewer, password, csp=CSP, plant_form=False, slow=0.0, plant_skills=False, unavailable=0):
    files = web_build.build()
    pages = []  # each request for the page; the first `unavailable` answer 503, as a host being deployed does
    if plant_skills:  # a planted defect (change 078): a page that sends a visitor elsewhere for the ontology skills
        files['app.js'] = files['app.js'].replace(b'https://ontology.dromologue.ai/downloads/', b'https://example.org/skills/')
    if plant_form:  # a planted defect: a page that offers a form on a read-only site
        files['app.js'] += b'\ndocument.addEventListener("DOMContentLoaded",()=>{});setTimeout(()=>document.body.append(document.createElement("form")),0);\n'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass

        def send(self, status, body, kind):
            self.send_response(status)
            self.send_header('Content-Type', kind); self.send_header('Content-Security-Policy', csp)
            self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            if self.headers.get('X-Pronto-Preview') != password:
                return self.send(401, b'preview', 'text/plain')
            url = urlsplit(self.path)
            path = url.path.removeprefix('/pronto/viewer/')
            if path in ('', 'index.html'):
                pages.append(path)
                if len(pages) <= unavailable:
                    self.send_response(503); self.send_header('Retry-After', '0'); self.send_header('Content-Length', '0')
                    return self.end_headers()
                return self.send(200, files['index.html'], 'text/html; charset=utf-8')
            if path.startswith('static/') and path[7:] in files:
                return self.send(200, files[path[7:]], TYPES[path[path.rfind('.'):]])
            if path.startswith('api/'):
                if slow and path == 'api/focus':  # a planted slow host: every focus answers late
                    time.sleep(slow)
                status, body = viewer.answer(path, dict(parse_qsl(url.query)))
                return self.send(status, json.dumps(body).encode(), 'application/json')
            self.send(404, b'{}', 'application/json')

        def do_POST(self):
            self.send(404, b'{"error": "Not found"}', 'application/json')

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run_site(url, password, served='HEAD'):
    run = subprocess.run(['node', str(HERE / 'site/site.cjs'), url], capture_output=True, text=True, timeout=180,
                         env=dict(os.environ, NODE_PATH=node_playwright(), PRONTO_PREVIEW_PASSWORD=password, SERVED=served))
    return run.returncode, json.loads(run.stdout.strip().splitlines()[-1])


@pytest.fixture
def viewer(tmp_path):
    demo = tmp_path / 'demo.ttl'
    demo.write_text(TEXT.replace('"Vessel"@en', '"Vessel practice"@en').replace('"Tanker"@en', '"Tanker practice"@en') + RULE)
    terms = tmp_path / 'terms.ttl'
    terms.write_text(VOCABULARY)
    records = tmp_path / 'records.ttl'
    records.write_text(RECORDS)
    return ReadOnlyViewer({'calderbank': demo, 'calderbank-records': records, 'terms': terms}, tmp_path / 'cache',
                          about={'calderbank': {'title': 'Calderbank, a fictional example'},
                                 'calderbank-records': {'title': 'Calderbank records', 'ontology': 'calderbank'}},
                          home_label='Back to Pronto', frame=FRAME)


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_site_check_passes_on_a_good_host_and_catches_planted_defects(viewer):
    good = host(viewer, 'secret')
    loose = host(viewer, 'secret', csp="default-src 'self'; script-src 'self' 'unsafe-inline'")
    formed = host(viewer, 'secret', plant_form=True)
    fontless = host(viewer, 'secret', csp=NO_FONTS)
    plain = viewer.session.paths['calderbank'].with_name('plain.ttl')  # the demo without its rules
    plain.write_text(viewer.session.paths['calderbank'].read_text().replace(RULE, ''))
    bare = host(ReadOnlyViewer({'calderbank': plain}, viewer.session.cache, home=None), 'secret')
    try:
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'secret')
        assert code == 0, (seen.get('failures'), seen.get('errors'), seen.get('data'), seen.get('startLayer'))
        assert seen['sources'] == ['calderbank', 'calderbank-records', 'terms'] and seen['edit'] == 404 and seen['picture'] == seen['twin']
        assert seen['startLayer'] == 'ontology'
        assert seen['data']['layers'] == ['Ontology · 3 terms', 'Data · 2 items'] and seen['data']['classes'] == ['Tanker practice 2']
        assert seen['data']['check'] == '1 of 2 items checked meet every rule that applies; 1 do not.'
        assert seen['home'] == {'href': '../', 'text': 'Back to Pronto'} and seen['banner'] == 'Calderbank, a fictional example'
        # Change 028: the host passes a frame, and the page shows ProntoView's own menu of three sites instead.
        assert seen['frame'] == {'brand': 'ProntoView', 'nav': ['Dromopronto', 'Skill-O', 'dromologue.ai'], 'current': None, 'band': False}
        assert seen['links'] == []
        assert seen['rules'] == {'shapes': 1, 'first': ['label: is required']}
        assert seen['draft'] == {'row': ['Retention', 'How long records are kept.'], 'writes': []}
        from prontoview import __version__
        assert seen['skills'] == [f'https://github.com/dromologue-ai/prontoview/releases/download/v{__version__}/prontoview-ontology-wizard.zip']
        assert seen['skillsSite'] == 'https://ontology.dromologue.ai/downloads/'
        assert seen['startOverlaps'] == [] and seen['dragOverlaps'] == []
        assert seen['vocabularies'] == {'terms': {'view': 'table', 'rows': 2, 'defined': 1}}
        assert seen['focus'].strip() == seen['chosen'] and seen['overlaps'] == []
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'wrong')
        assert code == 1 and 'the page answers 200' in seen['failures']
        code, seen = run_site(f'http://127.0.0.1:{loose.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and 'scripts only from the site itself' in seen['failures']
        code, seen = run_site(f'http://127.0.0.1:{formed.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and 'no edit form is offered' in seen['failures']
        # A host whose policy refuses the viewer's typefaces, as Pronto's did before it took change 014.
        code, seen = run_site(f'http://127.0.0.1:{fontless.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and 'the site typefaces load' in seen['failures']
        # A host that says nothing about its demo and gives no way home.
        code, seen = run_site(f'http://127.0.0.1:{bare.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and {'the Calderbank demo is labelled as a fictional example', 'a link back to the site',
                                 "the demo's rules are shown in words",
                                 "the demo's records are offered as data mapped onto its ontology"} <= set(seen['failures'])
    finally:
        for server in (good, loose, formed, bare):
            server.shutdown(); server.server_close()


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_site_check_waits_for_a_slow_site(viewer):
    # Change 054: on a slow host each source's starting term answers after the check has seen the source's table or
    # banner, and redraws the page under the next click. The check waits until nothing the page asked for is in flight.
    # Without that wait, this host fails it with a click that times out, as the live site did one run in four.
    slow = host(viewer, 'secret', slow=1.5)
    try:
        code, seen = run_site(f'http://127.0.0.1:{slow.server_port}/pronto/viewer/', 'secret')
    finally:
        slow.shutdown(); slow.server_close()
    assert code == 0, (seen.get('failures'), seen.get('errors'))
    assert seen['draft'] == {'row': ['Retention', 'How long records are kept.'], 'writes': []}


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_site_check_waits_for_a_host_being_deployed(viewer):
    # Change 080: a release tells Pronto, which deploys at once, and the site check started by the same release met
    # the host mid-deploy, twice on 20 December. Before this change the check judged the first 503 and failed.
    deploying = host(viewer, 'secret', unavailable=2)
    try:
        code, seen = run_site(f'http://127.0.0.1:{deploying.server_port}/pronto/viewer/', 'secret')
    finally:
        deploying.shutdown(); deploying.server_close()
    assert code == 0, (seen.get('failures'), seen.get('errors'))
    assert seen['waited'] == 2 and seen['status'] == 200


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_site_check_holds_a_release_to_the_checks_it_had(viewer):
    # Change 054: main's check names the release served and refuses one older than the oldest it knows.
    good = host(viewer, 'secret')
    elsewhere = host(viewer, 'secret', plant_skills=True)
    try:
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'secret', served='v0.16.0')
        assert code == 0 and seen['served'] == 'v0.16.0', seen.get('failures')
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'secret', served='v0.15.2')
        assert code == 1 and 'the site serves v0.16.0 or later, the oldest release this check knows' in seen['failures']
        # Change 059: a page whose skills name another release than the one the site serves is caught.
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'secret', served='v99.0.0')
        assert code == 1 and 'Build your own offers the skills of the release the site serves' in seen['failures']
        # Change 078: from 0.31.0 a page that does not link to the ontology site for the ontology skills is caught.
        code, seen = run_site(f'http://127.0.0.1:{elsewhere.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and seen['failures'] == ['Build your own links to the ontology site for the ontology skills']
    finally:
        good.shutdown(); good.server_close()
        elsewhere.shutdown(); elsewhere.server_close()
