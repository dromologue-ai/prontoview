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
