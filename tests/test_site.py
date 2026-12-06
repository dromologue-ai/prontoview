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
from urllib.parse import parse_qsl, urlsplit

import pytest

from prontoview.hosted import ReadOnlyViewer

from test_page import HERE, node_playwright
from test_editing import TEXT

ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'tools'))
import web_build  # noqa: E402

CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"


def host(viewer, password, csp=CSP, plant_form=False):
    files = web_build.build()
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
                return self.send(200, files['index.html'], 'text/html; charset=utf-8')
            if path.startswith('static/') and path[7:] in files:
                return self.send(200, files[path[7:]], 'text/css' if path.endswith('.css') else 'application/javascript')
            if path.startswith('api/'):
                status, body = viewer.answer(path, dict(parse_qsl(url.query)))
                return self.send(status, json.dumps(body).encode(), 'application/json')
            self.send(404, b'{}', 'application/json')

        def do_POST(self):
            self.send(404, b'{"error": "Not found"}', 'application/json')

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run_site(url, password):
    run = subprocess.run(['node', str(HERE / 'site/site.cjs'), url], capture_output=True, text=True, timeout=180,
                         env=dict(os.environ, NODE_PATH=node_playwright(), PRONTO_PREVIEW_PASSWORD=password))
    return run.returncode, json.loads(run.stdout.strip().splitlines()[-1])


@pytest.fixture
def viewer(tmp_path):
    demo = tmp_path / 'demo.ttl'
    demo.write_text(TEXT.replace('"Vessel"@en', '"Vessel practice"@en').replace('"Tanker"@en', '"Tanker practice"@en'))
    return ReadOnlyViewer({'calderbank': demo}, tmp_path / 'cache')


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_site_check_passes_on_a_good_host_and_catches_planted_defects(viewer):
    good = host(viewer, 'secret')
    loose = host(viewer, 'secret', csp="default-src 'self'; script-src 'self' 'unsafe-inline'")
    formed = host(viewer, 'secret', plant_form=True)
    try:
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'secret')
        assert code == 0, seen
        assert seen['sources'] == ['calderbank'] and seen['edit'] == 404 and seen['picture'] == seen['twin']
        assert seen['focus'].strip() == seen['chosen'] and seen['overlaps'] == []
        code, seen = run_site(f'http://127.0.0.1:{good.server_port}/pronto/viewer/', 'wrong')
        assert code == 1 and 'the page answers 200' in seen['failures']
        code, seen = run_site(f'http://127.0.0.1:{loose.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and 'scripts only from the site itself' in seen['failures']
        code, seen = run_site(f'http://127.0.0.1:{formed.server_port}/pronto/viewer/', 'secret')
        assert code == 1 and 'no edit form is offered' in seen['failures']
    finally:
        for server in (good, loose, formed):
            server.shutdown(); server.server_close()
