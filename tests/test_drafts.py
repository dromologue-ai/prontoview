"""Creating in the browser (change 016): on a read-only host, as on the hosted site, a visitor makes a taxonomy and an
ontology from nothing, adds terms and a rule, downloads the ontology as Turtle, keeps the drafts across a reload, opens a
file from the computer and deletes a draft, and the host receives nothing but GET requests."""
import json
import os
import subprocess

import pyoxigraph as ox
import pytest

from prontoview.hosted import ReadOnlyViewer
from test_page import HERE, node_playwright
from test_editing import TEXT
from test_site import FRAME, host
from test_sources import VOCABULARY


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_visitor_creates_edits_keeps_and_downloads_drafts_and_the_host_receives_no_write(tmp_path):
    demo = tmp_path / 'demo.ttl'
    demo.write_text(TEXT)
    upload = tmp_path / 'kit.ttl'
    upload.write_text(VOCABULARY)
    viewer = ReadOnlyViewer({'calderbank': demo}, tmp_path / 'cache', about={'calderbank': {'title': 'Calderbank, a fictional example'}},
                            frame=FRAME)
    server = host(viewer, 'secret')
    try:
        run = subprocess.run(['node', str(HERE / 'browser/drafts.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/', 'secret',
                              str(upload), os.environ.get('PRONTOVIEW_DRAFTS_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['firstForms'] == 0  # nothing to fill in until the visitor chooses to create
    assert seen['taxonomy'] == {'eyebrow': 'Taxonomy · draft in this browser', 'view': 'picture', 'empty': 'No terms yet'}
    assert seen['tree'] == ['Tanker broader Vessel'] and seen['taxonomyFocus'] == 'Tanker' and seen['parents'] == ['Fleet kinds', 'Vessel']
    assert seen['undone'].startswith('Saved') and seen['afterUndo'] == []
    assert seen['rule'] == 'Name: is required; is text' and seen['shapes'] == ['ShipShape']
    assert seen['download']['name'] == 'fleet.ttl'
    graph = {(str(t.subject), str(t.predicate), str(t.object)) for t in ox.parse(seen['download']['text'].encode(), format=ox.RdfFormat.TURTLE)}
    ship, shape = '<https://example.org/fleet#ship>', '<https://example.org/fleet#ShipShape>'
    assert (ship, '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>', '<http://www.w3.org/2002/07/owl#Class>') in graph
    assert (shape, '<http://www.w3.org/ns/shacl#targetClass>', ship) in graph
    assert ('<https://example.org/fleet>', '<http://purl.org/dc/terms/title>', '"Fleet"@en') in graph
    assert seen['kept'] == ['Fleet kinds (taxonomy)', 'Fleet (ontology)']
    assert seen['opened'] == {'view': 'table', 'eyebrow': 'Vocabulary · draft in this browser', 'rows': ['Archive', 'Retention']}
    assert seen['armed'] == 'Delete it: press again' and seen['left'] == ['Fleet kinds (taxonomy)', 'Fleet (ontology)']
    assert seen['writes'] == [] and seen['errors'] == []


def _ontology(title: str, classes: int) -> str:
    """An ontology of so many classes, each named, described and under another."""
    lines = ['@prefix owl: <http://www.w3.org/2002/07/owl#> .', '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .',
             '@prefix e: <https://example.org/large/> .', f'e:o a owl:Ontology ; rdfs:label "{title}" .', 'e:C0 a owl:Class ; rdfs:label "Top" .']
    lines += [f'e:C{i} a owl:Class ; rdfs:label "Class {i}" ; rdfs:comment "What counts as a thing of class {i}, said in one sentence." ; '
              f'rdfs:subClassOf e:C{i // 8} .' for i in range(1, classes)]
    return '\n'.join(lines) + '\n'


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_every_edit_is_kept_whatever_the_size_and_a_failure_is_said(tmp_path):
    """V-55, change 087. Before it, an ontology of 1,000 classes lost its seventh edit and every later one, one of 3,000
    its second, and one of 10,000 did not open, each without a word."""
    demo, large, huge = tmp_path / 'demo.ttl', tmp_path / 'large.ttl', tmp_path / 'huge.ttl'
    demo.write_text(TEXT)
    large.write_text(_ontology('Large', 3_000))
    huge.write_text(_ontology('Huge', 10_000))
    server = host(ReadOnlyViewer({'demo': demo}, tmp_path / 'cache'), 'secret', )
    try:
        run = subprocess.run(['node', str(HERE / 'browser/keeping.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/', str(large), str(huge)],
                             capture_output=True, text=True, timeout=300, env=dict(os.environ, NODE_PATH=node_playwright(), PREVIEW='secret'))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    start = seen['opened']
    each = (seen['edited'] - start) // 12  # the statements one new class makes
    assert start == 11_999 + 1 and each >= 2 and seen['edited'] == start + 12 * each == seen['reloaded']
    assert seen['tabs'] == start + 14 * each and seen['undone'] == start
    assert seen['huge'] == 40_000
    assert 'Renamed' in seen['moved']['text'] and seen['moved']['old'] is None and seen['movedOnce'] == 1
    assert 'Not opened: This browser has no room left' in seen['fullOpen']
    assert 'Not saved: This browser has no room left' in seen['fullEdit'] and seen['fullHeld'][0] == seen['fullHeld'][1]
    assert 'lost when you close the page' in seen['none']['note'] and seen['none']['count'] == start + each
    assert seen['errors'] == []
