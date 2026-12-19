"""ProntoView's own site (change 061): each release writes it from its own commit, publishes it, and fails unless the
live site serves exactly what was built. Every difference the check must catch is planted."""
import hashlib
import json
import re
import shutil
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import urllib.request

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import official_site  # noqa: E402
from prontoview import __version__  # noqa: E402


@pytest.fixture(scope='module')
def site(tmp_path_factory):
    folder = tmp_path_factory.mktemp('site')
    skills = folder / 'dist'
    skills.mkdir()
    for name, _ in official_site.SKILLS:
        (skills / f'{name}.zip').write_bytes(f'zip of {name}'.encode())
    record = official_site.write(folder / 'site', skills)
    return folder / 'site', record


def serve(folder: Path):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=10) as answer:
        return answer.read()


def test_the_site_is_this_release(site):
    folder, record = site
    assert record['release'] == __version__
    assert record['app.js'] == hashlib.sha256((folder / 'viewer/static/app.js').read_bytes()).hexdigest()
    page = (folder / 'index.html').read_text()
    assert f'<meta name="prontoview-release" content="{__version__}">' in page
    assert f"prontoview@v{__version__}'" in page and 'href="viewer/"' in page and 'href="viewer/#build"' in page
    assert re.findall(r'href="skills/([\w-]+)\.zip"', page) == [name for name, _ in official_site.SKILLS]
    for path in re.findall(rf'blob/v{re.escape(__version__)}/([^"]+)"', page):
        assert (ROOT / path).is_file(), path
    sources = json.loads((folder / 'viewer/sources.json').read_text())
    # Calderbank opens first (change 066), its records mapped onto it, then the kit's smaller tool library.
    assert [(s['name'], s['kind'], s.get('ontology')) for s in sources['sources']] == [
        ('calderbank', 'ontology', None), ('calderbank-records', 'data', 'calderbank'),
        ('tool-library', 'ontology', None), ('records', 'data', 'tool-library')]
    assert all('fictional' in s['title'] for s in sources['sources'] if s['name'] != 'records')
    assert 'prontoview-published' in (folder / 'viewer/index.html').read_text()


def test_the_site_offers_every_skill_the_repository_has():
    assert sorted(name for name, _ in official_site.SKILLS) == sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md'))


def test_a_site_serving_the_release_passes_the_check(site):
    folder, record = site
    server = serve(folder)
    try:
        assert official_site.problems(fetch, f'http://127.0.0.1:{server.server_port}/', record) == []
    finally:
        server.shutdown(); server.server_close()


@pytest.mark.parametrize('plant, words', [
    (lambda f: (f / 'viewer/static/app.js').write_text('an old viewer'), "the viewer's script"),
    (lambda f: (f / 'skills/build-an-ontology.zip').unlink(), 'the skill build-an-ontology is missing'),
    (lambda f: (f / 'release.json').write_text(json.dumps({'release': '0.0.1'})), 'names release 0.0.1'),
    (lambda f: (f / 'release.json').unlink(), 'serves no release.json'),
    (lambda f: (f / 'index.html').write_text('<p>An old front page</p>'), 'does not name release'),
])
def test_each_planted_difference_is_found(site, tmp_path, plant, words):
    folder, record = site
    copy = tmp_path / 'served'
    shutil.copytree(folder, copy)
    plant(copy)
    server = serve(copy)
    try:
        found = official_site.problems(fetch, f'http://127.0.0.1:{server.server_port}/', record)
    finally:
        server.shutdown(); server.server_close()
    assert any(words in problem for problem in found), found


def test_the_release_publishes_and_checks_the_site():
    flow = yaml.safe_load((ROOT / '.github/workflows/release.yml').read_text())
    jobs = flow['jobs']
    built = [step.get('run', '') for step in jobs['release']['steps']]
    assert any('official_site.py write' in r and 'meta/site-release.json' in r for r in built)
    assert any(str(step.get('uses', '')).startswith('actions/upload-pages-artifact@') for step in jobs['release']['steps'])
    assert jobs['site']['needs'] == ['release', 'publish'] and jobs['site']['permissions'] == {'pages': 'write', 'id-token': 'write'}
    assert [str(step['uses']).split('@')[0] for step in jobs['site']['steps']] == ['actions/deploy-pages']
    assert jobs['site-check']['permissions'] == {'contents': 'read'} and 'site' in jobs['site-check']['needs']
    check = next(step['run'] for step in jobs['site-check']['steps'] if 'official_site.py check' in step.get('run', ''))
    assert 'set -o pipefail' in check and '"$PAGES"' in check and 'https://dromologue.ai/prontoview/' in check
    assert 'schedule' not in flow[True]  # the site is published by releases alone, never by a timer


def test_the_check_needs_nothing_but_the_standard_library():
    """The check runs in a read-only job with no project installed, so it must not import ProntoView."""
    text = (ROOT / 'tools/official_site.py').read_text()
    top = text[:text.index('def ')]
    assert 'import prontoview' not in top and 'from prontoview' not in top


def test_calderbank_is_published_whole_and_unchanged(site, tmp_path):
    """Change 066: the published Calderbank holds every statement of its files, the ontology's three joined and the
    records taken out of their named graphs. Planted defect: a file left out, or a graph's statements dropped."""
    import gzip
    import pyoxigraph as ox
    folder, _ = site
    def count(data: bytes, form) -> int:
        store = ox.Store()
        store.load(data, form)
        return len(store)
    published = {name: count((folder / f'viewer/sources/{name}.ttl').read_bytes(), ox.RdfFormat.TURTLE)
                 for name in ('calderbank', 'calderbank-records')}
    files = official_site.CALDERBANK
    ontology = ox.Store()
    for name in official_site.CALDERBANK_ONTOLOGY:
        ontology.load(gzip.decompress((files / name).read_bytes()), ox.RdfFormat.TURTLE)
    records = {(q.subject, q.predicate, q.object) for q in ox.parse(gzip.decompress((files / 'records.nq.gz').read_bytes()), ox.RdfFormat.N_QUADS)}
    assert published == {'calderbank': len(ontology), 'calderbank-records': len(records)} == {'calderbank': 57042, 'calderbank-records': 35714}
    # The planted defect: one of the ontology's files left out is a smaller ontology, which the check refuses.
    short = ox.Store()
    for name in official_site.CALDERBANK_ONTOLOGY[:2]:
        short.load(gzip.decompress((files / name).read_bytes()), ox.RdfFormat.TURTLE)
    assert len(short) != published['calderbank']


# Budgets in milliseconds for a shared continuous-integration runner; measured at under a second for each on a laptop.
OPENING_BUDGETS = {'first': 15_000, 'records': 10_000}


def test_a_visitor_opens_calderbank_first_and_then_its_records(site):
    """Change 066: the site's viewer opens on Calderbank, lists each family once, ontology before its records, and opens
    the records mapped onto it, each within its budget, measured in a real browser on every run. Change 067: its
    ProntoView title is a link that returns to the site's front page."""
    import os
    import subprocess
    from test_page import HERE, node_playwright
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    folder, _ = site
    server = serve(folder)
    try:
        run = subprocess.run(['node', str(HERE / 'browser/official.cjs'), f'http://127.0.0.1:{server.server_port}/viewer/'],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    print('official site opening (ms):', {k: seen[k] for k in OPENING_BUDGETS})
    assert seen['banner'] == 'Calderbank, a fictional example'
    assert seen['options'] == ['Calderbank, a fictional example', 'Calderbank records, a fictional example',
                               'A tool library, a fictional example', "The tool library's records"] and seen['groups'] == []
    assert seen['eyebrow'].startswith('Data · mapped onto Calderbank')
    # Change 067: a click on the ProntoView title returns to the site's front page.
    assert seen['brand'] == {'tag': 'A', 'href': '../'} and seen['landed'] == {'path': '/', 'heading': 'ProntoView'}
    assert all(seen[k] <= budget for k, budget in OPENING_BUDGETS.items()), seen
    assert seen['errors'] == []
