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
    assert [s['name'] for s in sources['sources']] == ['tool-library', 'records']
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
