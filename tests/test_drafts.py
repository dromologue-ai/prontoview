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
    assert seen['tree'] == ['Tanker broader Vessel', 'Vessel in scheme Fleet kinds'] and seen['taxonomyFocus'] == 'Tanker' and seen['parents'] == ['Fleet kinds', 'Vessel']
    assert seen['undone'].startswith('Saved') and seen['afterUndo'] == ['Vessel in scheme Fleet kinds']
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


FORMS = '''@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix e: <https://example.org/zoo#> .
<https://example.org/zoo> a owl:Ontology ; rdfs:label "Zoo"@en ; owl:versionInfo "1 < 2 & 3" .
e:Animal a owl:Class ; rdfs:label "Animal"@en, "Tier"@de ; rdfs:comment """Two
lines, and a caf\u00e9.""" .
e:Keeper a owl:Class ; rdfs:label "Keeper" .
e:feeds a owl:ObjectProperty ; rdfs:domain e:Keeper ; rdfs:range e:Animal .
e:Lion a owl:Class ; rdfs:label "Lion" ; rdfs:subClassOf e:Animal,
  [ a owl:Restriction ; owl:onProperty e:fedBy ; owl:minCardinality "1"^^xsd:nonNegativeInteger ] .
e:Being a owl:Class ; owl:unionOf ( e:Animal e:Keeper ) .
'''
XML = ('<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:owl="http://www.w3.org/2002/07/owl#" '
       'xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#" xml:base="https://example.org/zoo">')


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_owl_and_json_ld_files_open_whole_and_a_file_not_read_is_refused_in_words(tmp_path):
    """V-56, change 088. Before it, the page took each of these for Turtle and refused it."""
    from rdflib import Graph
    from rdflib.compare import isomorphic
    whole = Graph().parse(data=FORMS, format='turtle')
    demo = tmp_path / 'demo.ttl'
    demo.write_text(TEXT)
    named = '<owl:Class rdf:about="#Lion"><rdfs:label>Lion</rdfs:label></owl:Class>'
    good = {'zoo.owl': whole.serialize(format='xml'), 'zoo.jsonld': whole.serialize(format='json-ld'), 'zoo.json': whole.serialize(format='json-ld', auto_compact=True),
            'turtle.owl': FORMS}
    files = {name: text.encode() for name, text in good.items()}
    # A long list is read in parts: what links the parts, named or not, and what each holds unnamed, must stay as it was.
    many = json.dumps({'@context': {'e': 'https://example.org/zoo#', 'name': 'http://www.w3.org/2000/01/rdf-schema#label'}, '@graph': [
        {'@id': f'e:i{n}', '@type': 'e:Item', 'name': f'Item {n}', 'e:next': {'@id': f'e:i{n + 1}'}, 'e:in': {'@id': '_:hub'},
         'e:part': {'name': f'Part of {n}'}} for n in range(120)] + [{'@id': '_:hub', 'name': ['Hub', '_:not a name']}]})
    files['many.jsonld'] = many.encode()
    files['long.jsonld'] = json.dumps([{'@id': f'https://example.org/zoo#C{n}', '@type': ['http://www.w3.org/2002/07/owl#Class'],
                                        'http://www.w3.org/2000/01/rdf-schema#label': [{'@value': f'Class {n}'}]} for n in range(10_000)]).encode()
    files['short.owl'] = ('<?xml version="1.0"?>\n<!DOCTYPE rdf:RDF [ <!ENTITY owl "http://www.w3.org/2002/07/owl#" > ]>\n<!-- a note <a xmlns:stray="https://example.org/zoo#"> -->\n' + XML
                          + '<rdf:Description rdf:about="#Lion"><rdf:type rdf:resource="&owl;Class"/></rdf:Description></rdf:RDF>\n<!-- end -->\n').encode()
    files['latin.owl'] = ('<?xml version="1.0" encoding="ISO-8859-1"?>\n' + XML + named.replace('>Lion<', '>Caf\u00e9<') + '</rdf:RDF>').encode('latin-1')
    refused = {
        'cut.owl': ('<?xml version="1.0"?>' + XML + named, 'stops before its end'),
        'broken.owl': (XML + '<owl:Class rdf:about="#Lion"></rdf:RDF></rdf:RDF>', 'RDF/XML: '),
        'nested.owl': ('<!DOCTYPE rdf:RDF [<!ENTITY a "ha"><!ENTITY b "&a;&a;">]>' + XML + named.replace('>Lion<', '>&b;<') + '</rdf:RDF>', 'b is made from another, a'),
        'outside.owl': ('<!DOCTYPE rdf:RDF [<!ENTITY a SYSTEM "file:///etc/passwd">]>' + XML + named.replace('>Lion<', '>&a;<') + '</rdf:RDF>', 'RDF/XML: '),
        'other.owx': ('<?xml version="1.0"?><Ontology xmlns="http://www.w3.org/2002/07/owl#" ontologyIRI="https://example.org/zoo"></Ontology>', 'it is OWL/XML'),
        'page.xml': ('<!DOCTYPE html><html><body>Hello</body></html>', 'does not describe RDF'),
        'away.jsonld': ('{"@context": "https://elsewhere.example/context", "@id": "https://example.org/a", "name": "x"}', 'fetches nothing a file names'),
        'broken.jsonld': ('{"@id": "https://example.org/a", ', 'JSON-LD: '),
        'plain.json': ('{"name": "x"}', 'holds no statements')}
    files.update({name: text.encode() for name, (text, _) in refused.items()})
    for name, data in files.items():
        (tmp_path / name).write_bytes(data)
    server = host(ReadOnlyViewer({'demo': demo}, tmp_path / 'cache'), 'secret', )
    try:
        run = subprocess.run(['node', str(HERE / 'browser/formats.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/',
                              *(str(tmp_path / name) for name in files)],
                             capture_output=True, text=True, timeout=300, env=dict(os.environ, NODE_PATH=node_playwright(), PREVIEW='secret'))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    for name in good:
        assert isomorphic(Graph().parse(data=seen['files'][name]['text'], format='turtle'), whole), name
    assert isomorphic(Graph().parse(data=seen['files']['many.jsonld']['text'], format='turtle'), Graph().parse(data=many, format='json-ld'))
    assert sum(1 for _ in ox.parse(seen['files']['long.jsonld']['text'].encode(), format=ox.RdfFormat.TURTLE)) == 20_000
    assert (':Lion a owl:Class' in seen['files']['short.owl']['text']) and 'Caf\u00e9' in seen['files']['latin.owl']['text']
    # A short name that only a remark declares is not one of the file's.
    assert 'stray' not in seen['files']['short.owl']['text']
    for name, (_, why) in refused.items():
        assert why in seen['files'][name].get('refused', ''), (name, seen['files'][name])
    assert 'could not be loaded' in seen['unloaded']['refused']
    # The reader is asked for only once a file needs it, and nothing is ever asked of another host.
    assert seen['before'] == [] and seen['errors'] == []
    assert any(a.endswith('/static/formats.js') for a in seen['asked'])
    assert all(a.startswith((f'http://127.0.0.1:{server.server_port}/', 'blob:', 'data:')) for a in seen['asked'])
