"""The ontology and its data, apart (change 018). Every source is read as two layers: the ontology (classes,
properties, shapes and headers) and the data (the items that instantiate them). A data file can be mapped onto an
ontology, on the command line, over MCP, by a host and in the browser; the items are then counted by class, what the
ontology does not define is named, and each item is checked against the SHACL rules that apply to it."""
import json
import os
import subprocess

import pytest

from prontoview import conform, views
from prontoview.cli import main
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session
from test_page import HERE, node_playwright
from test_site import FRAME, host

SHOP = '''@prefix : <https://example.org/shop#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
<https://example.org/shop> a owl:Ontology ; rdfs:label "Shop" .
:Product a owl:Class ; rdfs:label "Product" .
:Book a owl:Class ; rdfs:subClassOf :Product ; rdfs:label "Book" .
:Person a owl:Class ; rdfs:label "Person" .
:price a owl:DatatypeProperty ; rdfs:label "price" .
:author a owl:ObjectProperty ; rdfs:label "author" .
:ProductShape a sh:NodeShape ; sh:targetClass :Product ;
  sh:property [ sh:path :price ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:decimal ; sh:minInclusive 0 ] .
:BookShape a sh:NodeShape ; sh:targetClass :Book ; sh:property [ sh:path :author ; sh:class :Person ] .
'''
DATA = '''@prefix : <https://example.org/shop#> .
@prefix d: <https://example.org/shop-data/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
d:ann a :Person ; rdfs:label "Ann" .
d:good a :Book ; rdfs:label "Good book" ; :price 12.5 ; :author d:ann .
d:free a :Book ; rdfs:label "Free book" .
d:odd a :Book ; rdfs:label "Odd book" ; :price -1.5 ; :author d:good ; :colour "red" .
d:gadget a :Gadget ; rdfs:label "Gadget" .
'''


@pytest.fixture
def shop(tmp_path):
    (tmp_path / 'shop.ttl').write_text(SHOP)
    (tmp_path / 'shop-data.ttl').write_text(DATA)
    return tmp_path


def session(shop, mapped=True):
    return Session({'shop': shop / 'shop.ttl', 'shop-data': shop / 'shop-data.ttl'}, shop / 'cache',
                   about={'shop-data': {'ontology': 'shop', 'title': 'Shop data'}} if mapped else None)


def labels(rows):
    return [r['label'] for r in rows]


def test_each_term_is_in_the_ontology_or_the_data(shop):
    s = session(shop)
    ontology = labels(s.answer('search', {'source': 'shop-data', 'table': '1', 'layer': 'ontology'})['rows'])
    data = labels(s.answer('search', {'source': 'shop-data', 'table': '1', 'layer': 'data'})['rows'])
    assert ontology == ['author', 'Book', 'BookShape', 'Person', 'price', 'Product', 'ProductShape']
    assert data == ['Ann', 'Free book', 'Gadget', 'Good book', 'Odd book']
    # A file that holds both, opened alone, is split the same way.
    (shop / 'both.ttl').write_text(SHOP + DATA)
    both = Session({'both': shop / 'both.ttl'}, shop / 'cache')
    assert labels(both.answer('search', {'table': '1', 'layer': 'data'})['rows']) == data
    assert both.describe()['sources'][0]['kind'] == 'ontology'
    # Data with no ontology of its own is data, and says so.
    alone = Session({'d': shop / 'shop-data.ttl'}, shop / 'cache')
    assert alone.describe()['sources'][0]['kind'] == 'data'
    assert alone.describe()['sources'][0]['layers']['data'] == 5
    with pytest.raises(ValueError):
        s.answer('roots', {'source': 'shop-data', 'layer': 'everything'})


def test_mapped_data_is_counted_by_class_and_what_the_ontology_lacks_is_named(shop):
    s = session(shop)
    told = next(x for x in s.describe()['sources'] if x['name'] == 'shop-data')
    assert told['kind'] == 'data' and told['ontology'] == 'shop' and told['layers'] == {'ontology': 7, 'data': 5}
    m = s.answer('overview', {'source': 'shop-data'})['data']
    assert [(c['label'], c['count'], c['defined']) for c in m['classes']] == [('Book', 3, True), ('Gadget', 1, False), ('Person', 1, True)]
    assert labels(m['undefined_properties']) == ['colour']
    # Unmapped, the same data knows none of the shop's classes: the planted gap the mapping is shown to fill.
    bare = session(shop, mapped=False).answer('overview', {'source': 'shop-data'})['data']
    assert all(not c['defined'] for c in bare['classes'])
    assert labels(s.answer('search', {'source': 'shop-data', 'table': '1', 'class': 'https://example.org/shop#Book'})['rows']) == \
        ['Free book', 'Good book', 'Odd book']


def test_each_item_is_checked_against_the_rules_that_apply_to_it(shop):
    s = session(shop)
    term = lambda iri: s.answer('term', {'source': 'shop-data', 'iri': 'https://example.org/shop-data/' + iri})
    good, free, odd = term('good'), term('free'), term('odd')
    assert good['layer'] == 'data' and good['conformance']['conforms'] and good['conformance']['rules'] == 2
    assert [c['label'] for c in good['classes']] == ['Book']
    assert [p['message'] for p in free['conformance']['problems']] == ['price: is required']
    assert sorted(p['message'] for p in odd['conformance']['problems']) == ['author: Good book is not a Person', 'price: "-1.5" is not at least 0']
    summary = s.answer('search', {'source': 'shop-data', 'check': '1'})
    assert (summary['items'], summary['checked'], summary['conforming'], summary['without_rules'], summary['failing']) == (5, 5, 1, 2, 2)
    assert [x['label'] for x in summary['examples']] == ['Free book', 'Odd book']
    # A shape that is switched off judges nothing.
    (shop / 'off.ttl').write_text(SHOP.replace('sh:targetClass :Product ;', 'sh:targetClass :Product ; sh:deactivated true ;')
                                  + DATA)
    off = Session({'o': shop / 'off.ttl'}, shop / 'cache')
    assert off.answer('term', {'iri': 'https://example.org/shop-data/free'})['conformance']['problems'] == []


def test_each_kind_of_rule_says_what_is_wrong():
    import pyoxigraph as ox
    store = ox.Store()
    store.load(b'''@prefix : <https://e.org/#> . @prefix sh: <http://www.w3.org/ns/shacl#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
    :S a sh:NodeShape ; sh:targetClass :T ; sh:property
      [ sh:path :code ; sh:pattern "^[A-Z]+$" ; sh:minLength 2 ; sh:maxLength 3 ] ,
      [ sh:path :level ; sh:in ( "low" "high" ) ] , [ sh:path :tag ; sh:hasValue :must ] ,
      [ sh:path :when ; sh:datatype xsd:date ] , [ sh:path :link ; sh:nodeKind sh:IRI ] , [ sh:path :many ; sh:maxCount 1 ] ,
      [ sh:path :n ; sh:maxExclusive 10 ] , [ sh:path [ sh:inversePath :owns ] ; sh:minCount 1 ] , [ sh:path :x ; sh:uniqueLang true ] .
    :i a :T ; :code "abcd" ; :level "mid" ; :when "7 Dec" ; :link "text" ; :many 1, 2 ; :n 10 .''', ox.RdfFormat.TURTLE)
    result = conform.Rules([store]).check('https://e.org/#i')
    assert sorted(p['constraint'] for p in result['problems']) == sorted(
        ['pattern', 'maxLength', 'in', 'hasValue', 'datatype', 'nodeKind', 'maxCount', 'maxExclusive', 'minCount'])
    assert result['unchecked'] == ['uniqueLang']


def test_data_is_mapped_from_the_command_line_and_a_wrong_name_is_refused(shop, capsys):
    with pytest.raises(SystemExit):
        main(['mcp', str(shop / 'shop.ttl'), '--map', 'shop-data.ttl=nothing.ttl'])
    assert 'DATA=ONTOLOGY' in capsys.readouterr().err
    s = Session({'shop.ttl': shop / 'shop.ttl', 'shop-data.ttl': shop / 'shop-data.ttl'}, shop / 'cache')
    s.map('shop-data.ttl', 'shop.ttl')
    assert s.describe()['sources'][1]['ontology'] == 'shop.ttl'
    with pytest.raises(ValueError):
        s.map('shop.ttl', 'shop.ttl')
    s.map('shop-data.ttl', '')
    assert s.describe()['sources'][1]['ontology'] is None


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_visitor_sees_the_ontology_and_the_data_apart_and_maps_data_in_the_browser(shop):
    viewer = ReadOnlyViewer({'shop': shop / 'shop.ttl', 'shop-data': shop / 'shop-data.ttl'}, shop / 'cache',
                            about={'shop-data': {'ontology': 'shop', 'title': 'Shop data'}}, frame=FRAME)
    server = host(viewer, 'secret')
    try:
        run = subprocess.run(['node', str(HERE / 'browser/layers.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/', 'secret',
                              str(shop / 'shop.ttl'), str(shop / 'shop-data.ttl'), os.environ.get('PRONTOVIEW_LAYERS_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['ontologyAlone'] == {'switchShown': False, 'map': True, 'picker': seen['ontologyAlone']['picker']}
    # The list names the ontology families (change 066): the ontology, then the data mapped onto it, and no group by kind.
    assert seen['groups'] == [] and seen['listed'] == ['Shop', 'Shop data']
    hosted = seen['hosted']
    assert hosted['eyebrow'] == 'Data · mapped onto Shop' and hosted['pressed'] == 'data'
    assert hosted['layers'] == ['Ontology · 7 terms', 'Data · 5 items'] and hosted['panel'] == 'Data on Shop'
    assert hosted['classes'] == ['Book 3', 'Gadget 1 not in the ontology', 'Person 1']
    assert hosted['warnings'] == ['Properties the ontology does not define: colour.']
    assert hosted['check']['said'] == '1 of 5 items checked meet every rule that applies; 2 have no rule that applies; 2 do not.'
    assert hosted['check']['failing'] == ['Free book · price: is required',
                                          'Odd book · author: Good book is not a Person; price: "-1.5" is not at least 0'] or \
        hosted['check']['failing'] == ['Free book · price: is required',
                                       'Odd book · price: "-1.5" is not at least 0; author: Good book is not a Person']
    assert seen['hostedItem']['line'] == 'Data · an item of Book'
    assert seen['hostedItem']['conformance'][0] == 'Does not meet 2 rules of the 2 rules that apply to it:'
    assert seen['hostedGood']['conformance'] == ['Meets every rule that applies to it (2 rules).']
    assert seen['hostedOntology'] == ['author', 'Book', 'BookShape', 'Person', 'price', 'Product', 'ProductShape']
    # Mapped in the browser, onto the host's ontology and onto a draft of it: the same reading and the same check.
    for mapped in (seen['mapped'], seen['onDraft']):
        assert mapped['layers'] == hosted['layers'] and mapped['classes'] == hosted['classes']
        assert mapped['warnings'] == hosted['warnings']
        assert mapped['check']['said'] == hosted['check']['said']
        assert sorted(mapped['check']['failing']) == sorted(hosted['check']['failing']) or \
            [sorted(x.split(' · ')[1].split('; ')) for x in mapped['check']['failing']] == \
            [sorted(x.split(' · ')[1].split('; ')) for x in hosted['check']['failing']]
        assert sorted(mapped['check']['commonest']) == sorted(hosted['check']['commonest'])
    assert seen['mapped']['eyebrow'] == 'Data · mapped onto Shop · draft in this browser'
    assert sorted(seen['mappedItem']['conformance']) == sorted(seen['hostedItem']['conformance'])
    assert sorted(seen['onDraftItem']['conformance']) == sorted(seen['hostedItem']['conformance'])
    # Reading the host's ontology for the classes and properties the data uses asks about two it does not define
    # (Gadget and colour), which the host rightly answers with 404; nothing else may go wrong.
    missing = [e for e in seen['errors'] if '404 (Not Found)' in e]
    assert len(missing) == 2
    assert seen['writes'] == [] and [e for e in seen['errors'] if e not in missing] == []
