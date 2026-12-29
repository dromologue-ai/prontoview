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
    import zipfile
    # Every skill in skills/, as `prontoview skills --zip` writes them: the site must still serve only its own (change 078).
    for name in (p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md')):
        with zipfile.ZipFile(skills / f'{name}.zip', 'w') as z:
            z.writestr(f'{name}/SKILL.md', f'---\nname: {name}\n---\n')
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
    assert f"prontoview@v{__version__}'" in page and 'href="viewer/"' in page and 'href="editor/#new"' in page
    assert re.findall(r'href="skills/([\w-]+)\.zip"', page) == [name for name, _ in official_site.SKILLS]
    # Change 078: the page offers the viewer and its own skill only, and sends a visitor to the ontology site for the
    # ontology skills, which the site never serves itself.
    assert [name for name, _ in official_site.SKILLS] == ['prontoview-ontology-wizard']
    assert 'Download the viewer' in page and 'href="downloads/"' in page and 'href="https://ontology.dromologue.ai/downloads/" data-skills-site' in page
    ontology = re.findall(r'^  - ([a-z0-9-]+)$', (ROOT / 'skills/pack.yaml').read_text(), re.M)
    assert ontology and not any(f'{name}.zip' in page for name in ontology)
    assert sorted(p.name for p in (folder / 'skills').iterdir()) == ['prontoview-ontology-wizard.zip']
    # Change 068: every guide is a page of the site, never a link to the Markdown on GitHub.
    assert re.findall(r'href="guides/([\w-]+)\.html"', page) == ['introduction', 'build-your-own'] and 'href="guides/"' in page
    assert 'blob/' not in page and 'href="guides/introduction.html"' in page
    assert record['guides'] == {official_site.page_name(p): hashlib.sha256((folder / f'guides/{official_site.page_name(p)}.html').read_bytes()).hexdigest()
                                for p, _ in official_site.GUIDES}
    sources = json.loads((folder / 'viewer/sources.json').read_text())
    # The Dromologue ontology opens first (change 101), then the kit's small tool library; each is one source with its records in
    # it, shown by the page's Data switch, so no records source stands beside it (issue #52).
    assert [(s['name'], s['kind'], s.get('ontology')) for s in sources['sources']] == [
        ('dromologue', 'ontology', None), ('tool-library', 'ontology', None)]
    assert [s['title'] for s in sources['sources']] == ['The Dromologue ontology', 'A tool library, a fictional example']
    assert 'prontoview-published' in (folder / 'viewer/index.html').read_text()


def test_the_site_offers_every_skill_prontoview_owns_and_none_the_ontology_site_offers():
    ontology = re.findall(r'^  - ([a-z0-9-]+)$', (ROOT / 'skills/pack.yaml').read_text(), re.M)
    own = sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md') if p.parent.name not in ontology)
    assert sorted(name for name, _ in official_site.SKILLS) == own
    assert official_site.ONTOLOGY_SKILLS == 'https://ontology.dromologue.ai/downloads/'


def test_a_site_serving_the_release_passes_the_check(site):
    folder, record = site
    server = serve(folder)
    try:
        assert official_site.problems(fetch, f'http://127.0.0.1:{server.server_port}/', record) == []
    finally:
        server.shutdown(); server.server_close()


@pytest.mark.parametrize('plant, words', [
    (lambda f: (f / 'viewer/static/app.js').write_text('an old viewer'), "the viewer's script"),
    (lambda f: (f / 'skills/prontoview-ontology-wizard.zip').unlink(), 'the skill prontoview-ontology-wizard is missing'),
    (lambda f: (f / 'release.json').write_text(json.dumps({'release': '0.0.1'})), 'names release 0.0.1'),
    (lambda f: (f / 'release.json').unlink(), 'serves no release.json'),
    (lambda f: (f / 'index.html').write_text('<p>An old front page</p>'), 'does not name release'),
    (lambda f: (f / 'guides/introduction.html').write_text('<p>An old guide</p>'), 'the guide introduction'),
    (lambda f: (f / 'guides/using.html').unlink(), 'the guide using is missing'),
    (lambda f: (f / 'editor/index.html').write_text('<p>An old editor</p>'), "the site's editor/index.html"),
    (lambda f: (f / 'editor-dark.png').unlink(), "the site's editor-dark.png is missing"),
    (lambda f: (f / 'analytics.js').write_text('an old script'), "the site's analytics.js"),
    (lambda f: (f / 'moving/moving.js').write_text('an old script'), "the site's moving/moving.js"),
    (lambda f: (f / 'came.js').unlink(), "the site's came.js is missing"),
    (lambda f: (f / 'handover/handover.js').unlink(), "the site's handover/handover.js is missing"),
    (lambda f: (f / 'sitemap.xml').unlink(), "the site's sitemap.xml is missing"),
    (lambda f: (f / 'downloads/dromologue.ttl').write_text('an old example'), 'the download dromologue.ttl'),
    (lambda f: (f / 'downloads/dromologue.ttl').unlink(), 'the download dromologue.ttl is missing'),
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


def test_every_guide_is_a_page_of_the_site(site):
    """Change 068: each guide is written as a page in the site's style; a link to another guide leads to its page, a
    link to any other file of the repository leads to it at the release's tag, and every page a guide links to exists."""
    folder, _ = site
    tag = f'v{__version__}'
    for path, _ in official_site.GUIDES:
        page = (folder / f'guides/{official_site.page_name(path)}.html').read_text()
        assert page.startswith('<!DOCTYPE html>') and 'href="../site.css"' in page and f'content="{__version__}"' in page
        assert '<h1 id=' in page and f'blob/{tag}/{path}' in page, path
        ids = set(re.findall(r' id="([^"]+)"', page))
        for href in re.findall(r'href="([^"]+)"', page):
            if href.startswith('#'):
                assert href[1:] in ids, (path, href)
            elif href.endswith('.md') or '.md#' in href:
                assert href.startswith(f'{official_site.REPOSITORY}/blob/{tag}/'), (path, href)
                assert (ROOT / href.split(f'/blob/{tag}/')[1].split('#')[0]).is_file(), (path, href)
            elif not re.match(r'^[a-z]+:', href):
                assert (folder / 'guides' / href.split('#')[0]).resolve().exists() or href in ('../', './'), (path, href)
    built = (folder / 'guides/build-your-own.html').read_text()
    assert 'href="wizard.html"' in built and 'href="create-an-ontology.html"' in built
    assert f'href="{official_site.REPOSITORY}/blob/{tag}/README.md#set-up-your-ai-app"' in built
    method = (folder / 'guides/create-an-ontology.html').read_text()
    assert 'name: create-an-ontology' not in method  # the skill's front matter is not shown
    index = (folder / 'guides/index.html').read_text()
    assert re.findall(r'href="([\w-]+)\.html"', index) == [official_site.page_name(p) for p, _ in official_site.GUIDES]


def test_a_guide_is_data_never_markup(tmp_path, monkeypatch):
    """Planted: a guide carrying raw HTML and a script link is shown as text, and its link is not made live."""
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'docs/planted.md').write_text('# Planted\n\n<script>alert(1)</script>\n\n[click](javascript:alert(1))\n')
    monkeypatch.setattr(official_site, 'ROOT', tmp_path)
    monkeypatch.setattr(official_site, 'GUIDES', [('docs/planted.md', 'Planted')])
    page = official_site.render_guide('docs/planted.md', '9.9.9', set())
    assert '<script>' not in page and '&lt;script&gt;' in page and 'href="javascript:' not in page


def test_the_introduction_is_a_guide_and_the_viewer_links_the_site_pages():
    """The viewer's Build your own panel links each guide's page on the site, which the site must write."""
    assert official_site.GUIDES[0][0] == 'docs/introduction.md'
    panel = (ROOT / 'client/src/guide.ts').read_text()
    listed = re.findall(r"\['([^']+\.md)', '", panel[panel.index('export const GUIDES'):])
    assert listed and set(listed) <= {p for p, _ in official_site.GUIDES}
    assert "export const SITE = 'https://prontoview.ai/'" in panel and '/blob/' not in panel


def perspectives_agree(guide: str, client: str) -> bool:
    """Whether the guide's table gives the viewer's perspectives, in its order and with its words."""
    listed = client[client.index('const PERSPECTIVES'):client.index('const viewButtons')]
    shown = re.findall(r"\['\w+', '(\w+)', '([^']+)'\]", listed)
    told = re.findall(r'^\| \*\*(\w+)\*\* \| (.+?) \|$', guide, re.M)
    return len(shown) == 5 and [n for n, _ in told] == [n for n, _ in shown] and all(
        says.startswith(words) for (_, words), (_, says) in zip(told, shown))


def test_the_introduction_gives_the_viewers_perspectives():
    """The introduction names the perspectives a reader then meets in the viewer (change 096)."""
    guide = (ROOT / 'docs/introduction.md').read_text()
    client = (ROOT / 'client/src/main.ts').read_text()
    assert perspectives_agree(guide, client)
    # The planted defects: a perspective left out, and two in the wrong order.
    concepts, vocabulary = (next(x for x in guide.splitlines() if x.startswith(f'| **{n}**')) for n in ('Concepts', 'Vocabulary'))
    assert not perspectives_agree(guide.replace(concepts + '\n', ''), client)
    assert not perspectives_agree(guide.replace(f'{concepts}\n{vocabulary}', f'{vocabulary}\n{concepts}'), client)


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
    assert 'set -o pipefail' in check
    assert re.findall(r'official_site\.py check (\S+) ', check) == ['"$PAGES"', official_site.SITE]
    assert 'schedule' not in flow[True]  # the site is published by releases alone, never by a timer


def test_the_check_needs_nothing_but_the_standard_library():
    """The check runs in a read-only job with no project installed, so it must not import ProntoView."""
    text = (ROOT / 'tools/official_site.py').read_text()
    top = text[:text.index('def ')]
    assert 'import prontoview' not in top and 'from prontoview' not in top


def named(store) -> set:
    """The statements of a store that name no blank node, which are the same whichever file they were read from."""
    import pyoxigraph as ox
    return {q for q in store if not isinstance(q.subject, ox.BlankNode) and not isinstance(q.object, ox.BlankNode)}


def test_the_first_example_is_the_framework_whole_and_nothing_else(site):
    """Change 101: the first example is the Dromologue ontology as its publisher gives it: the three files the ontology
    skills carry, joined with nothing added, so the download is those files byte for byte, the viewer's source holds
    their every statement, and every term they declare is the framework's own. No file of the site names a term of the example it replaced.
    Planted defects: the Operators core left out, and a term of one particular business declared beside the framework."""
    import pyoxigraph as ox
    folder, _ = site
    files = official_site.DROMOLOGUE
    assert [f.name for f in files] == ['dromologue.ttl', 'method.ttl', 'operators.ttl']
    whole = '\n'.join(f.read_text(encoding='utf-8') for f in files).encode()
    assert (folder / 'downloads/dromologue.ttl').read_bytes() == whole

    def declared_elsewhere(text: bytes) -> list[str]:
        """The terms a source declares outside the framework's own addresses."""
        store = ox.Store()
        store.load(text, ox.RdfFormat.TURTLE)
        subjects = {q.subject.value for q in store if isinstance(q.subject, ox.NamedNode)}
        return sorted(s for s in subjects if not s.startswith('https://ontology.dromologue.ai/'))

    def joined(files) -> ox.Store:
        store = ox.Store()
        for file in files:
            store.load(file.read_bytes(), ox.RdfFormat.TURTLE)
        return store

    published = joined([folder / 'viewer/sources/dromologue.ttl'])
    assert len(published) == len(joined(files)) and named(published) == named(joined(files))
    assert len(joined(files[:-1])) < len(published)  # planted: the Operators core left out
    assert declared_elsewhere(whole) == []
    planted = whole + b'\n<https://example.org/bank#Lender> a <http://www.w3.org/2002/07/owl#Class> .\n'
    assert declared_elsewhere(planted) == ['https://example.org/bank#Lender']
    tops = {q.object.value.rsplit('/', 1)[1] for q in published.quads_for_pattern(
        ox.NamedNode('https://ontology.dromologue.ai/scheme/'), ox.NamedNode('http://www.w3.org/2004/02/skos/core#hasTopConcept'), None)}
    assert tops == {'Obligations', 'Objectives', 'Observations', 'Operators', 'Organisation', 'OperatingModel'}
    # The example it replaced is gone from the repository and from every file of the site.
    assert not (ROOT / 'examples').exists()
    assert [str(p.relative_to(folder)) for p in sorted(folder.rglob('*')) if p.suffix in ('.html', '.json', '.ttl')
            and 'dromologue.ai/ns/practices' in p.read_text(encoding='utf-8')] == []


def test_no_page_of_the_site_names_the_example_it_replaced(site):
    """Change 085: Calderbank is gone from the site: its pages, its guides, its viewer's sources and its downloads."""
    folder, _ = site
    naming = lambda root: [str(p.relative_to(root)) for p in sorted(root.rglob('*'))  # noqa: E731
                           if 'calderbank' in p.name.lower() or p.suffix in ('.html', '.json', '.ttl') and 'calderbank' in p.read_text().lower()]
    assert naming(folder) == []


def test_the_tool_library_carries_its_records(site):
    """Issue #52: the tool library's records are in its own source, every statement of the kit's three files."""
    import pyoxigraph as ox
    folder, _ = site
    published = ox.Store()
    published.load((folder / 'viewer/sources/tool-library.ttl').read_bytes(), ox.RdfFormat.TURTLE)
    kit = ox.Store()
    for name in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl'):
        kit.load((official_site.KIT / name).read_bytes(), ox.RdfFormat.TURTLE)
    assert len(published) == len(kit) and named(published) == named(kit)


# Budgets in milliseconds for a shared continuous-integration runner; measured at under a second for each on a laptop.
OPENING_BUDGETS = {'first': 15_000, 'records': 10_000}


def test_a_visitor_opens_the_framework_first_and_then_its_records(site):
    """Change 101: the site's viewer opens on the Dromologue ontology, on a term of its own, and lists each example once. Issue #52: the example's records
    open from its own Data switch, each step within its budget, measured in a real browser on every run. Issue #51: the
    hierarchy map of the whole source shows every cluster the server's reading gives, not one. Change 067: its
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
    import rdflib
    framework = rdflib.Graph()
    for file in official_site.DROMOLOGUE:
        framework.parse(file, format='turtle')
    own = {str(label) for term, label in framework.subject_objects(rdflib.RDFS.label) if (term, rdflib.RDF.type, rdflib.OWL.Class) in framework}
    assert seen['banner'] == 'The Dromologue ontology' and seen['focus'] in own, seen['focus']
    assert seen['options'] == ['The Dromologue ontology', 'A tool library, a fictional example'] and seen['groups'] == []
    # The records are the example's data, behind its Data switch: the fixed answers the framework names, and no more.
    data = int(re.search(r'Data · ([\d,]+) items', seen['layers'][1]).group(1).replace(',', ''))
    assert data == len(set(framework.subjects(rdflib.RDF.type, rdflib.OWL.NamedIndividual))) > 0, seen['layers']
    assert re.search(r'[\d,]+ items, each an instance', seen['panel']), seen['panel']
    # Issue #51: some of the example's classes sit under classes it only borrows, such as prov:Agent; each is a cluster,
    # where the page drew only one before.
    assert seen['clusters'] >= 3, seen['clusters']
    # Change 067: a click on the ProntoView title returns to the site's front page.
    assert seen['brand'] == {'tag': 'A', 'href': '../'} and seen['landed'] == {'path': '/', 'heading': 'Create, edit and view ontologies online'}
    assert all(seen[k] <= budget for k, budget in OPENING_BUDGETS.items()), seen
    assert seen['errors'] == []


def _masthead_problems(page: str, up: str) -> list[str]:
    """What a page's header lacks of the viewer's mark and name, the site's menu and the tab's icon (issue #54)."""
    wanted = [f'<link rel="icon" href="{up}mark.svg" type="image/svg+xml">', '<header class="site-header">',
              '<span class="mark" aria-hidden="true"></span><span class="brand-word">Dromologue</span><span class="brand-product">ProntoView</span>',
              '<nav class="site-nav" aria-label="Primary">', f'href="{up}viewer/"', f'href="{up}guides/"', f'href="{up}downloads/"',
              f'href="{official_site.REPOSITORY}">GitHub</a>']
    return [w for w in wanted if w not in page]


def test_every_page_carries_the_mark_and_the_menu(site):
    """Issue #54: every page of the site shows the viewer's mark and name, the menu of the site's pages and the mark as
    the tab's icon, and the menu marks the page a visitor is on."""
    folder, _ = site
    pages = {'index.html': '', 'guides/index.html': '../', 'downloads/index.html': '../'}
    pages.update({f'guides/{official_site.page_name(p)}.html': '../' for p, _ in official_site.GUIDES})
    for name, up in pages.items():
        page = (folder / name).read_text()
        assert _masthead_problems(page, up) == [], name
        assert page.count('<header') == 1, name
    assert 'aria-current="page">Downloads<' in (folder / 'downloads/index.html').read_text()
    assert 'aria-current="page">Learn<' in (folder / 'guides/using.html').read_text()
    icon = (folder / 'mark.svg').read_text()
    assert icon.startswith('<svg') and '#c2410c' in icon and '<script' not in icon
    # Planted: the header every page had before, a name with no mark, menu or icon, is found wanting.
    assert len(_masthead_problems('<head></head><header><a href="./">ProntoView</a></header>', '')) == 8


def test_the_downloads_page_lists_every_file_with_its_size_and_digest(site):
    """Issue #55: the Downloads page links every file the release publishes for download, with its size, and SHA256SUMS
    holds each file's digest. Change 078: it offers the viewer and ProntoView's own skill, links to the ontology site for
    the ontology skills, and offers none of them itself."""
    folder, record = site
    page = (folder / 'downloads/index.html').read_text()
    offered = re.findall(r'<td><a href="([^"]+)">', page)
    files = [f'skills/{name}.zip' for name, _ in official_site.SKILLS]
    files += ['downloads/dromologue.ttl', 'downloads/tool-library.ttl', 'downloads/SHA256SUMS']
    assert sorted((folder / 'downloads' / href).resolve() for href in offered) == sorted((folder / f).resolve() for f in files)
    assert re.findall(r'<td class="size">([^<]+)</td>', page) == [official_site._size((folder / 'downloads' / h).stat().st_size) for h in offered]
    sums = dict(reversed(line.split('  ')) for line in (folder / 'downloads/SHA256SUMS').read_text().splitlines())
    assert sorted(sums) == sorted(f for f in files if f != 'downloads/SHA256SUMS')
    assert all(hashlib.sha256((folder / f).read_bytes()).hexdigest() == digest for f, digest in sums.items())
    assert record['downloads'] == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (folder / 'downloads').iterdir()}
    assert f"prontoview@v{__version__}'" in page and 'href="https://ontology.dromologue.ai/downloads/" data-skills-site' in page
    ontology = re.findall(r'^  - ([a-z0-9-]+)$', (ROOT / 'skills/pack.yaml').read_text(), re.M)
    assert not any(name in page for name in ontology) and 'prontoview-skills.zip' not in page
    tools = (folder / 'downloads/tool-library.ttl').read_text()
    assert all((official_site.KIT / n).read_text() in tools for n in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl'))
    front = (folder / 'index.html').read_text()
    assert 'prontoview-skills.zip' not in front and 'href="downloads/"' in front
    # Planted: a page that leaves a file out no longer offers every file.
    left_out = page.replace('<td><a href="tool-library.ttl">', '<td><a href="#">')
    assert sorted(re.findall(r'<td><a href="([^"#]+)">', left_out)) != sorted(offered)


# The look the site shares with its sibling site (issue #58): the sibling's tokens, value for value, in light and dark,
# and the rules that set its masthead, measure and type. Copied from the sibling's stylesheet on 20 December 2026.
SHARED_TOKENS = {
    'bg': ('#ffffff', '#17151a'), 'raised': ('#f6f5f3', '#25222a'), 'line': ('#e7e4e0', '#38343d'),
    'line-strong': ('#d4d0ca', '#5a5461'), 'ink': ('#1d1b19', '#ece8f1'), 'muted': ('#55504a', '#c2bbc9'),
    'faint': ('#6f6962', '#a8a0b0'), 'gold': ('#c2410c', '#c2410c'), 'gold-ink': ('#b23c0b', '#ff9a5c'),
    'gold-soft': ('#fdf1ea', '#3b2216'), 'plum': ('#4a2660', '#d3b5ea'), 'plum-soft': ('#efe7f3', '#2e2238'),
    'band': ('#4a2660', '#4a2660'), 'on-band': ('#ffffff', '#ffffff'), 'on-band-muted': ('#efe7f3', '#efe7f3'),
    'focus-ring': ('#c2410c', '#ff9a5c')}
SHARED_RULES = [
    'color-scheme: light dark;', '--measure: 960px;',
    'body { margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.6 var(--sans); -webkit-font-smoothing: antialiased; }',
    '.mast { max-width: var(--measure); margin: 0 auto; padding: 14px 32px; display: flex; align-items: center; gap: 28px; flex-wrap: wrap; }',
    '.mark { width: 16px; height: 16px; border: 2px solid var(--gold); transform: rotate(45deg); margin: 0 4px; flex: none; }',
    '.brand-word { font-family: var(--mono); font-size: 13px; font-weight: 500; letter-spacing: 0.2em; text-transform: uppercase; color: var(--on-band); }',
    '.site-nav a[aria-current="page"] { color: var(--on-band); box-shadow: inset 0 -2px 0 var(--gold); }',
    'main { max-width: var(--measure); margin: 0 auto; padding: 40px 32px 64px; }',
    '.eyebrow { font-family: var(--mono); font-size: 12px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--plum); margin: 0; }',
    'h2 { font-size: 1.3rem; margin: 40px 0 12px; padding-top: 16px; border-top: 1px solid var(--line); }',
    '.lede { font-size: 1.1rem; color: var(--muted); max-width: 46rem; }',
    '.site-footer p { max-width: var(--measure); margin: 0 auto; padding: 20px 32px; font-size: 14px; color: var(--muted); }',
    ".brand-product { font-family: var(--mono); font-size: 13px; letter-spacing: 0.2em; text-transform: uppercase; color: #ff9a5c; padding-left: 14px; border-left: 1px solid var(--on-band-rule); }",
    '.concept { border: 1px solid var(--line); border-left: 3px solid var(--plum); border-radius: 2px; padding: 14px 18px; background: var(--bg); }',
    '.concept .code { font-family: var(--mono); font-size: 12px; color: var(--faint); margin-left: 8px; }']


def _look_problems(css: str) -> list[str]:
    """Where a stylesheet differs from the look the site shares with its sibling."""
    root = css[css.index(':root {'):css.index('}', css.index(':root {'))] if ':root {' in css else ''
    found = []
    for name, (light, dark) in SHARED_TOKENS.items():
        value = re.search(rf'--{name}:\s*(light-dark\(\s*(#\w+),\s*(#\w+)\s*\)|#\w+)', root)
        got = (value.group(2), value.group(3)) if value and value.group(2) else (value.group(1),) * 2 if value else None
        if got != (light, dark):
            found.append(f'--{name} is {got}, not {(light, dark)}')
    found += [f'missing: {rule}' for rule in SHARED_RULES if rule not in css]
    return found


def test_the_site_shares_its_siblings_look(site):
    """Issue #58: the site's stylesheet carries the sibling's tokens in light and dark and its masthead, measure and
    type; every page uses the classes those rules style; and every text on its ground meets WCAG 2.2 AA on both sides."""
    from test_look import ratio
    folder, _ = site
    assert _look_problems((folder / 'site.css').read_text()) == []
    for name in ('index.html', 'guides/index.html', 'guides/using.html', 'downloads/index.html'):
        page = (folder / name).read_text()
        assert all(f'class="{c}"' in page for c in ('skip', 'site-header', 'mast', 'eyebrow', 'site-footer')), name
        assert '<main id="main">' in page, name
        # The sibling's layout: eyebrow, title and lede open every page, and every page ends with the same footer.
        assert re.search(r'<main id="main">\n<p class="eyebrow">.*?</p>\n<h1[ >]', page, re.S), name
        assert 'Published by <a href="https://dromologue.ai/">Dromologue</a>' in page, name
    front = (folder / 'index.html').read_text()
    assert '<p class="lede">' in front and front.count('class="button') == 3  # its three ways in (change 089)
    for side in (0, 1):
        t = {k: v[side] for k, v in SHARED_TOKENS.items()}
        for text, ground in [('ink', 'bg'), ('muted', 'bg'), ('faint', 'bg'), ('gold-ink', 'bg'), ('plum', 'bg'),
                             ('muted', 'raised'), ('on-band', 'band'), ('on-band-muted', 'band'), ('ink', 'raised')]:
            assert ratio(t[text], t[ground]) >= 4.5, (side, text, ground)
    # Planted: the light-only stylesheet the site had before this change is found to differ.
    old = ('body { margin: 0; font-family: "IBM Plex Sans", sans-serif; color: #1d1b19; background: #fff; }\n'
           'header { background: #4a2660; color: #fff; padding: 14px 24px; }\n')
    assert len(_look_problems(old)) == len(SHARED_TOKENS) + len(SHARED_RULES)


def _pages(folder: Path) -> dict[str, str]:
    """Each page of the site by its address below the site's own, the viewer, the editor and the pages that bring work across (R-21, R-22) aside."""
    return {str(p.relative_to(folder)).removesuffix('index.html'): p.read_text()
            for p in folder.rglob('*.html') if not {'viewer', 'editor', 'handover', 'moving'} & set(p.relative_to(folder).parts)}


def _search_problems(pages: dict[str, str]) -> list[str]:
    """What the pages lack that a search engine or a shared link reads (R-18)."""
    found, titles, abouts = [], {}, {}
    for path, page in pages.items():
        address = official_site.SITE + path
        title = re.findall(r'<title>([^<]+)</title>', page)
        about = re.findall(r'<meta name="description" content="([^"]+)">', page)
        if len(title) != 1 or len(about) != 1:
            found.append(f'{path} has no single title and description')
            continue
        for words, taken, what in ((title[0], titles, 'title'), (about[0], abouts, 'description')):
            if words in taken:
                found.append(f'{path} shares its {what} with {taken[words]}')
            taken[words] = path
        wanted = [f'<link rel="canonical" href="{address}">', f'<meta property="og:url" content="{address}">',
                  f'<meta property="og:title" content="{title[0]}">', f'<meta property="og:image" content="{official_site.SITE}share.png">']
        found += [f'{path} lacks {w}' for w in wanted if w not in page]
    return found


def test_search_engines_find_every_page_at_one_address(site):
    """Change 086: every page has its own title and description and names its one preferred address, and the sitemap lists
    exactly the pages the site has, with the viewer."""
    folder, _ = site
    pages = _pages(folder)
    assert len(pages) == len(official_site.GUIDES) + 3 and _search_problems(pages) == []
    assert '<title>Online ontology editor and viewer | ProntoView</title>' in pages['']
    listed = re.findall(r'<loc>([^<]+)</loc>', (folder / 'sitemap.xml').read_text())
    assert f'Sitemap: {official_site.SITE}sitemap.xml' in (folder / 'robots.txt').read_text().splitlines()
    # The editor and the examples, the viewer's own page twice, are told apart too (change 089).
    for place in ('editor/', 'viewer/'):
        page = (folder / place / 'index.html').read_text()
        assert f'<link rel="canonical" href="{official_site.SITE}{place}">' in page and page.count('name="description"') == 1
        assert ('prontoview-start' in page) == (place == 'editor/')
    assert sorted(listed) == sorted(official_site.SITE + p for p in [*pages, 'editor/', 'viewer/'])
    # Planted: a page with no preferred address, one naming the copy at GitHub Pages, and two pages with one title.
    planted = dict(pages)
    planted['downloads/'] = re.sub(r'<link rel="canonical"[^>]*>', '', pages['downloads/'])
    planted['guides/'] = pages['guides/'].replace(official_site.SITE, 'https://dromologue-ai.github.io/prontoview/')
    planted['guides/copy.html'] = pages['guides/using.html']
    words = '\n'.join(_search_problems(planted))
    assert 'downloads/ lacks <link rel="canonical"' in words and 'guides/ lacks' in words and 'shares its title' in words


def test_the_site_counts_visits_with_consent_and_the_viewer_never_does(site):
    """Change 086, in a real browser: at the site's own address a page asks, keeps the answer, and
    tells Google what was answered; at any other address nothing is asked of Google; the viewer loads no analytics at all,
    here or in the copy a person installs."""
    import os
    import subprocess
    from test_page import HERE, node_playwright
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    folder, _ = site
    run = subprocess.run(['node', str(HERE / 'browser/analytics.cjs'), str(folder)], capture_output=True, text=True, timeout=180,
                         env=dict(os.environ, NODE_PATH=node_playwright()))
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout.strip().splitlines()[-1])
    assert seen['other'] == {'google': [], 'banner': 0, 'choice': False}
    assert seen['first']['google'] == ['https://www.googletagmanager.com/gtag/js?id=G-E6VCG1C7ZC'] and seen['first']['banner'] == 1
    defaults = [a[2] for a in seen['first']['layer'] if a[:2] == ['consent', 'default']]
    asked = next(d for d in defaults if 'region' in d)
    assert asked['analytics_storage'] == 'denied' and {'GB', 'FR', 'DE', 'CH', 'NO'} <= set(asked['region']) and len(asked['region']) == 32
    assert all(d['ad_storage'] == 'denied' for d in defaults)
    # Nothing is granted before the visitor answers.
    assert not [a for a in seen['first']['layer'] if a[:2] == ['consent', 'update']]
    denied, granted = (['consent', 'update', {'analytics_storage': v}] for v in ('denied', 'granted'))
    assert seen['declined'] == {'kept': 'denied', 'banner': 0, 'last': denied}
    # The answer holds on the next page, before Google is told of the visit.
    order = seen['later']['layer']
    assert seen['later']['banner'] == 0 and order.index(denied) < next(i for i, a in enumerate(order) if a[0] == 'config')
    assert seen['again'] == {'banner': 1, 'focus': 'Accept analytics'}
    assert seen['accepted'] == {'kept': 'granted', 'last': granted}
    assert seen['start'] == ['event', 'prontoview_start', {'choice': 'create'}]
    assert seen['viewer'] == {'google': [], 'layer': [], 'banner': 0}
    assert seen['errors'] == []
    # Nothing a person installs or a host serves names the analytics.
    for path in (ROOT / 'src/prontoview').rglob('*'):
        if path.is_file() and path.suffix in ('.py', '.js', '.html', '.css'):
            assert not re.search(r'googletagmanager|G-E6VCG1C7ZC', path.read_text(encoding='utf-8')), path


def test_a_visitor_creates_opens_copies_and_comes_back(site, tmp_path):
    """R-19 and V-57, change 089: the front page's ways in lead to the editor's start page, which keeps what is made."""
    import os
    import subprocess
    from test_drafts import FORMS
    from test_page import HERE, node_playwright
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    from rdflib import Graph
    (tmp_path / 'zoo.owl').write_text(Graph().parse(data=FORMS, format='turtle').serialize(format='xml'))
    (tmp_path / 'notes.owl').write_text('These are notes, not an ontology.')
    folder, _ = site
    server = serve(folder)
    try:
        run = subprocess.run(['node', str(HERE / 'browser/editor.cjs'), f'http://127.0.0.1:{server.server_port}/', str(tmp_path / 'zoo.owl'), str(tmp_path / 'notes.owl')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
    finally:
        server.shutdown(); server.server_close()
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout.strip().splitlines()[-1])
    assert seen['front'] == {'ways': ['Create new', 'Open a file', 'Try an example'], 'drop': True}
    assert seen['newFocus'] == 'card' and seen['download'] and seen['back'] == ['Garden'] and seen['reloads']
    assert seen['refused'].startswith('Not opened: It could not be read as Turtle') and seen['mine'] == ['Zoo', 'Zoo', 'Garden']
    assert seen['editable'] and seen['copyOffered'] == {'copy': False, 'example': True}
    assert seen['left'] == ['A tool library, a fictional example, my copy', 'Zoo', 'Zoo']
    assert seen['viewer'] == {'copy': True, 'start': False}
    assert max(seen['phone']) <= 0
    assert seen['plain'] == {'ways': ['editor/#new', 'editor/', 'viewer/'], 'drop': False}
    assert seen['asked'] == [] and seen['errors'] == []


def test_the_site_tells_the_service_who_is_asking(site):
    """R-19 and A-01, change 090: the editor alone names the service, and the client document names the editor's own address."""
    folder, record = site
    client, told = json.loads((folder / 'client.json').read_text()), json.loads((folder / 'editor/sources.json').read_text())['saving']
    assert client['client_id'] == told['client'] == official_site.SITE + 'client.json' and client['redirect_uris'] == [official_site.SITE + 'editor/']
    assert client['token_endpoint_auth_method'] == 'none' and told['resource'].startswith('https://') and told['label'] and told['ways']
    assert record['site']['client.json'] == hashlib.sha256((folder / 'client.json').read_bytes()).hexdigest()
    assert 'saving' not in json.loads((folder / 'viewer/sources.json').read_text())
    page = (folder / 'index.html').read_text()
    assert 'href="editor/#account"' in page


# Words that say a person's work never leaves the browser, which is untrue where they can sign in and save it (A-07).
NEVER_LEAVES = re.compile(r'stays in your browser|never sent to|not sent to this site|sent nowhere|need no account', re.I)


def test_the_site_says_what_it_stores(site):
    """A-07, change 090: the front page says what is stored, where and until when, and no page says that nothing ever is."""
    folder, _ = site
    page = ' '.join((folder / 'index.html').read_text().split())
    assert 'We store what you save in your Dromopronto account until you delete it' in page
    assert 'href="https://dromopronto.ai/privacy"' in page
    assert 'If you do not sign in, your work is kept only in this browser and we store none of it' in page
    for file in [folder / 'index.html', folder / 'guides/build-your-own.html']:
        assert not NEVER_LEAVES.search(' '.join(file.read_text().split())), file.name
    # Planted: the two sentences that this change corrected.
    assert NEVER_LEAVES.search('Your file stays in your browser and is not sent to this site.')
    assert NEVER_LEAVES.search('It is never sent to the site you are on, so download it to keep it.')


def test_what_a_visitor_made_at_the_old_addresses_is_brought_across(site):
    """R-21 and R-22, in a real browser: drafts, marks and settings kept at the site's two former addresses are brought to
    the new one when the person presses the button; nothing there is written over, no key to an account is carried, a
    visitor with nothing there goes straight on, and no other site is given or gives anything."""
    import os
    import subprocess
    from test_page import HERE, node_playwright
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    folder, _ = site
    run = subprocess.run(['node', str(HERE / 'browser/moving.cjs'), str(folder)], capture_output=True, text=True, timeout=180,
                         env=dict(os.environ, NODE_PATH=node_playwright()))
    assert run.returncode == 0, run.stderr
    seen = json.loads(run.stdout.strip().splitlines()[-1])
    assert seen['told'] == seen['brought'] == seen['left'] == ['Garden', 'Orchard'] and seen['opened'] in seen['brought']
    assert seen['kept'] == {'theme': 'dark', 'account': None, 'another': None}
    assert (seen['note'], seen['nothing']) == (0, 0)
    assert seen['markup'] == [0, '<b>There</b>'] and seen['first'] == ['Here first', 'light']
    assert seen['marks'] == '{"mine":1}'
    assert seen['stranger'] == {'got': [], 'given': None, 'framed': 0}
    assert seen['errors'] == [] and seen['elsewhere'] == []


def _move_problems(folder: Path) -> list[str]:
    """Where the pages that bring work across name other addresses than the site's settings do (R-21, R-22)."""
    new, old = official_site.SITE.rstrip('/'), official_site.FORMER.rstrip('/')
    read = lambda name: (folder / name).read_text()
    wanted = {'handover/handover.js': [f"const NEW = '{old}'"], 'came.js': [f"location.origin !== '{new}'", f"'{old}/moving/'"],
              'moving/moving.js': [f"OLD = '{old}', NEW = '{new}', OLDEST = '{official_site.FIRST.removesuffix('/prontoview/')}'"],
              'moving/index.html': [f'frame-src {official_site.FIRST}handover/">', "default-src 'none'; script-src 'self'", f'<link rel="canonical" href="{new}/">', 'content="noindex"']}
    return [f'{name} lacks {words}' for name, every in wanted.items() for words in every if words not in read(name)]


def test_the_pages_that_bring_work_across_name_the_sites_addresses(site, tmp_path):
    """R-21, R-22: each names the addresses that the site's settings name and may frame the first address's handover page
    alone; the editor and the examples frame nothing; and search engines are not told of them."""
    folder, record = site
    assert _move_problems(folder) == []
    for place in ('editor', 'viewer'):
        page = (folder / place / 'index.html').read_text()
        assert 'frame-src' not in page and ('Content-Security-Policy" content="default-src \'none\'' in page) == (place == 'editor')
        assert page.count('<script src="../came.js"></script>') == (place == 'editor')
    assert {'came.js', *official_site.HANDOVER, *official_site.MOVING} <= set(record['site'])
    listed = (folder / 'sitemap.xml').read_text()
    assert 'handover' not in listed and 'moving' not in listed
    # Planted: the handover page giving to the new address, which a browser would not let read it, as a rename would do.
    copy = tmp_path / 'site'
    shutil.copytree(folder, copy)
    script = copy / 'handover/handover.js'
    script.write_text(script.read_text().replace(official_site.FORMER.rstrip('/'), official_site.SITE.rstrip('/')))
    assert len(_move_problems(copy)) == 1
