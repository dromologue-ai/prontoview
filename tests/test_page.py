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
