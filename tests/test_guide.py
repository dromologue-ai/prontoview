"""Build your own (change 059): a visitor to a hosted site finds, beside the menu and at the address #build, the three
ways to build an ontology of their own, downloads ProntoView's own skill from the page's own release and is sent to the
ontology site for the ontology skills (change 078), opens its guides, and builds an ontology in words, with links and
details, while the host receives nothing but GET requests."""
import json
import os
import re
import subprocess
from pathlib import Path

import pyoxigraph as ox
import pytest

from prontoview import __version__
from prontoview.hosted import ReadOnlyViewer
from test_page import HERE, node_playwright
from test_editing import TEXT
from test_site import FRAME, host

ROOT = Path(__file__).resolve().parents[1]
GUIDE = (ROOT / 'client/src/guide.ts').read_text()


ONTOLOGY_SITE = 'https://ontology.dromologue.ai/downloads/'


def guide_problems(text: str, version: str, skills: list[str], root: Path, ontology: list[str] | None = None) -> list[str]:
    """What is wrong with the guide's release, skills and guides: each must match the package and the repository.

    SKILLS are ProntoView's own, each offered for download; ONTOLOGY are the ontology skills, offered only by the ontology
    site, so the guide must link there and offer none of them itself (change 078)."""
    ontology = _ontology_skills() if ontology is None else ontology
    found = []
    release = re.search(r"export const RELEASE = '([^']+)'", text)
    if not release or release.group(1) != version:
        found.append(f"the guide names release {release.group(1) if release else 'none'}, not {version}")
    named = re.findall(r"\['([\w-]+)', '(?:[^'\\]|\\.)*'\]", text[text.index('export const SKILLS'):text.index('];', text.index('export const SKILLS'))])
    for skill in skills:
        if skill not in named:
            found.append(f'the guide offers no download of the skill {skill}')
    for skill in named:
        if skill in ontology:
            found.append(f'the guide offers {skill}, which the ontology site offers')
        elif skill not in skills:
            found.append(f'the guide offers {skill}, which no release carries')
    site = re.search(r"export const ONTOLOGY_SKILLS = '([^']+)'", text)
    if not site or site.group(1) != ONTOLOGY_SITE or 'link(ONTOLOGY_SKILLS' not in text:
        found.append(f'the guide does not link to {ONTOLOGY_SITE} for the ontology skills')
    guides = text[text.index('export const GUIDES'):text.index('];', text.index('export const GUIDES'))]
    for path in re.findall(r"\['([^']+)', '", guides):
        if not (root / path).is_file():
            found.append(f'the guide links to {path}, which is not in the repository')
    return found


def _ontology_skills() -> list[str]:
    """The ontology skills: those skills/pack.yaml lists, whose source is the ontology site."""
    return sorted(re.findall(r'^  - ([a-z0-9-]+)$', (ROOT / 'skills/pack.yaml').read_text(), re.M))


def _skills() -> list[str]:
    """ProntoView's own skills: every skill in skills/ that is not an ontology skill."""
    return sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md') if p.parent.name not in _ontology_skills())


def test_the_guide_names_this_release_every_skill_and_guides_that_exist():
    assert guide_problems(GUIDE, __version__, _skills(), ROOT) == []
    # Planted: a release left behind, a skill added without a download, a download of no skill, and a guide moved away.
    assert guide_problems(GUIDE, '99.0.0', _skills(), ROOT) == ['the guide names release ' + __version__ + ', not 99.0.0']
    assert guide_problems(GUIDE, __version__, [*_skills(), 'a-new-skill'], ROOT) == ['the guide offers no download of the skill a-new-skill']
    assert guide_problems(GUIDE, __version__, _skills()[:-1], ROOT) == [f'the guide offers {_skills()[-1]}, which no release carries']
    # Change 078 planted: an ontology skill offered here as well as on the ontology site, and the link to that site lost.
    again = GUIDE.replace("export const SKILLS: [string, string][] = [", "export const SKILLS: [string, string][] = [\n  ['test-an-ontology', 'Check it.'],")
    assert guide_problems(again, __version__, _skills(), ROOT) == ['the guide offers test-an-ontology, which the ontology site offers']
    lost = GUIDE.replace(ONTOLOGY_SITE, 'https://example.org/skills/')
    assert guide_problems(lost, __version__, _skills(), ROOT) == [f'the guide does not link to {ONTOLOGY_SITE} for the ontology skills']
    moved = GUIDE.replace("'docs/build-your-own.md'", "'docs/gone.md'")
    assert guide_problems(moved, __version__, _skills(), ROOT) == ['the guide links to docs/gone.md, which is not in the repository']


def test_the_built_page_carries_the_guide_of_this_release():
    built = (ROOT / 'src/prontoview/static/app.js').read_text()
    assert f'"{__version__}"' in built or f"'{__version__}'" in built
    assert 'Build your own' in built and 'Link it to another class' in built


def test_the_release_publishes_the_skills_the_guide_offers():
    """The guide downloads ProntoView's own skills from the release's assets, so the release must publish each as NAME.zip,
    and only those: the ontology skills are downloaded from the ontology site (change 078)."""
    release = (ROOT / '.github/workflows/release.yml').read_text()
    assert 'prontoview skills --zip "$RUNNER_TEMP/skills"' in release
    for name in _skills():
        assert f'cp "$RUNNER_TEMP/skills/{name}.zip" dist/' in release
    for name in _ontology_skills():
        assert f'{name}.zip' not in release


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_visitor_finds_the_guide_and_builds_an_ontology_in_words(tmp_path):
    demo = tmp_path / 'demo.ttl'
    demo.write_text(TEXT)
    viewer = ReadOnlyViewer({'calderbank': demo}, tmp_path / 'cache', about={'calderbank': {'title': 'Calderbank, a fictional example'}},
                            frame=FRAME)
    server = host(viewer, 'secret')
    try:
        run = subprocess.run(['node', str(HERE / 'browser/guide.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/', 'secret',
                              os.environ.get('PRONTOVIEW_GUIDE_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['byAddress'] == 'Build your own' and seen['visible'] is True
    assert seen['ways'] == ['1. In this browser', '2. With an AI app', '3. On your computer', 'Guides']
    release = f'https://github.com/dromologue-ai/prontoview/releases/download/v{__version__}/'
    assert seen['skills'] == [release + f'{name}.zip' for name in _skills()]
    assert seen['skillsSite'] == ONTOLOGY_SITE
    # Change 068: each guide opens as a page of ProntoView's own site, starting with the introduction.
    assert seen['guides'][0] == 'https://prontoview.dromologue.ai/guides/introduction.html'
    assert all(re.fullmatch(r'https://prontoview\.dromologue\.ai/guides/[\w-]+\.html', g) for g in seen['guides']), seen['guides']
    assert f'prontoview@v{__version__}' in seen['code'] and 'prontoview wizard' in seen['code']
    assert seen['linked'].startswith('Saved') and seen['detailed'].startswith('Saved')
    graph = {(str(t.subject), str(t.predicate), str(t.object)) for t in ox.parse(seen['download']['text'].encode(), format=ox.RdfFormat.TURTLE)}
    rota = 'https://example.org/rota#'
    a, label = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>', '<http://www.w3.org/2000/01/rdf-schema#label>'
    domain, range_ = '<http://www.w3.org/2000/01/rdf-schema#domain>', '<http://www.w3.org/2000/01/rdf-schema#range>'
    shift, volunteer = f'<{rota}shift>', f'<{rota}Volunteer>'
    assert (volunteer, a, '<http://www.w3.org/2002/07/owl#Class>') in graph and (volunteer, label, '"Volunteer"@en') in graph
    for link in ('isStaffedBy', 'isLedBy'):
        prop = f'<{rota}{link}>'
        assert {(prop, a, '<http://www.w3.org/2002/07/owl#ObjectProperty>'), (prop, domain, shift), (prop, range_, volunteer)} <= graph
    start = f'<{rota}startDate>'
    assert {(start, a, '<http://www.w3.org/2002/07/owl#DatatypeProperty>'), (start, domain, shift),
            (start, range_, '<http://www.w3.org/2001/XMLSchema#date>'), (start, label, '"start date"@en')} <= graph
    # Exactly one Volunteer class: the second link found the first by its name, whatever its case.
    assert len({s for s, p, o in graph if p == label and o.lower() == '"volunteer"@en'}) == 1
    assert seen['writes'] == [] and seen['errors'] == []
