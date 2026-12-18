"""The hierarchy keeps its links apart, and ontologies are drawn in the VOWL 2 notation (change 056, spec 005 V-40 to V-42;
change 060 draws them as a VOWL diagram of each perspective).

The hierarchy has two parts: its classes and concepts, where every class is shown, and its links, each with the classes it
connects. Each term the picture draws is named by its VOWL element, and a class is drawn joined to the classes it links
to, the link's label on the line between them."""
import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

from prontoview import index, notation, views
from prontoview.server import Session, make_server
from test_page import HERE, node_playwright

SHOP = Path(__file__).resolve().parent / 'vowl' / 'shop.ttl'
S = 'https://example.org/shop#'
OWL = 'http://www.w3.org/2002/07/owl#'
RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
RDFS = 'http://www.w3.org/2000/01/rdf-schema#'
XSD = 'http://www.w3.org/2001/XMLSchema#'


@pytest.fixture
def shop(tmp_path):
    return index.open_source(SHOP, tmp_path / 'cache')


def labels(items):
    return [i['label'] for i in items]


def test_links_have_their_own_section_and_every_class_is_in_the_hierarchy(shop):
    classes = views.roots(shop)
    # Before change 056 the tops were Party, related to, Order and name: two links in the hierarchy of classes, and no
    # Product, Old product or Voucher, which are in no hierarchy.
    assert labels(classes['items']) == ['Party', 'Order', 'Old product', 'Product', 'Voucher']
    assert not any(i['element'] in notation.PROPERTY_ELEMENTS for i in classes['items'])
    links = views.roots(shop, section='links')
    assert labels(links['items']) == ['made in', 'name', 'related to', 'sku']
    found = {i['label']: i for i in links['items']}
    assert labels(found['made in']['domain']) == ['Product'] and labels(found['made in']['range']) == ['Country']
    assert found['made in']['range'][0]['element'] == 'external'
    assert found['related to']['domain'] == [] and found['related to']['range'] == []
    assert found['name']['range'][0]['element'] == 'datatype'
    # A link's own hierarchy opens under it, each with the classes it connects.
    under = views.children(shop, S + 'relatedTo')['items']
    assert [(i['label'], labels(i['domain']), labels(i['range'])) for i in under] == [
        ('contains', ['Order'], ['Product']), ('placed by', ['Order'], ['Customer'])]
    assert labels(views.children(shop, S + 'Party')['items']) == ['Company', 'Person']
    with pytest.raises(ValueError):
        views.roots(shop, section='properties')


def test_each_term_is_named_by_its_vowl_element(shop):
    marks = notation.elements(shop, [S + 'Party', S + 'Voucher', S + 'OldProduct', 'https://example.org/elsewhere#Country',
                                     OWL + 'Thing', RDFS + 'Literal', XSD + 'string', S + 'placedBy', S + 'name', S + 'sku'])
    assert marks == {S + 'Party': 'class', S + 'Voucher': 'rdfs-class', S + 'OldProduct': 'deprecated',
                     'https://example.org/elsewhere#Country': 'external', OWL + 'Thing': 'thing', RDFS + 'Literal': 'literal',
                     XSD + 'string': 'datatype', S + 'placedBy': 'object-property', S + 'name': 'datatype-property',
                     S + 'sku': 'datatype-property'}
    # The planted defect: sku's first type is owl:FunctionalProperty, which alone would make it an object link.
    assert notation.element(S + 'sku', {OWL + 'FunctionalProperty'}, True) == 'object-property'
    assert notation.element(S + 'x', {RDF + 'Property'}, True) == 'rdf-property'
    assert notation.element(S + 'x', set(), True) is None   # a term VOWL has no element for keeps the page's look


def test_a_class_is_drawn_with_its_links_and_a_link_between_its_classes(shop):
    order = views.focus(shop, S + 'Order')
    assert order['focus']['element'] == 'class' and 'ends' not in order
    assert [(l['label'], l['direction'], l['element'], l['other']['label'], l['other']['element']) for l in order['links']['items']] == [
        ('contains', 'out', 'object-property', 'Product', 'class'), ('placed by', 'out', 'object-property', 'Customer', 'class')]
    assert [c['element'] for c in order['children']['items']] == ['class']
    customer = views.focus(shop, S + 'Customer')
    assert [(l['label'], l['direction'], l['other']['label']) for l in customer['links']['items']] == [('placed by', 'in', 'Order')]
    assert customer['parents'][0]['element'] == 'class'
    placed = views.focus(shop, S + 'placedBy')
    assert 'links' not in placed and placed['focus']['element'] == 'object-property'
    assert labels(placed['ends']['domain']) == ['Order'] and labels(placed['ends']['range']) == ['Customer']
    # A data link that names no range: none is given, and the page draws a literal there.
    assert views.focus(shop, S + 'sku')['ends']['range'] == []


def test_the_page_draws_vowl_from_the_server_and_from_a_draft(pinned, tmp_path):
    # A copy, so the marks file the page writes beside its source (change 053) stays out of the repository (change 062).
    copy = tmp_path / 'shop.ttl'
    copy.write_bytes(SHOP.read_bytes())
    session = Session({'shop.ttl': copy}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/vowl.cjs'), url, str(copy), os.environ.get('PRONTOVIEW_VOWL_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    for where in ('server', 'draft'):
        told = seen[where]
        assert told['hierarchy'] == ['Party', 'Order', 'Old product', 'Product', 'Voucher'], where
        assert told['links'] == ['made in', 'name', 'related to', 'sku'], where
        assert told['ends'][0] == 'Product to Country', where
        # The links' VOWL diagram round Order (change 060): every link on the line between the classes it joins, each
        # with its element; a class from elsewhere drawn as external; a data link with no range drawn to a literal.
        assert ['contains', 'vowl-object-property'] in told['vias'] and ['placed by', 'vowl-object-property'] in told['vias'], where
        # Change 062: before Unfold all, only Order's own links are drawn, and a class beyond them shows its + sign.
        assert ['contains', 'vowl-object-property'] in told['foldedVias'] and ['name', 'vowl-datatype-property'] not in told['foldedVias'], where
        assert 'false' in told['signs'], where
        assert ['name', 'vowl-datatype-property'] in told['vias'] and ['sku', 'vowl-datatype-property'] in told['vias'], where
        assert told['elements']['Order'] == 'vowl-class' and told['elements']['Product'] == 'vowl-class', where
        assert told['elements']['Country'] == 'vowl-external' and told['elements']['Literal'] == 'vowl-literal', where
        assert told['elements']['string'] == 'vowl-datatype' and told['elements']['Thing'] == 'vowl-thing', where
        assert not any(label.startswith(('domain', 'range', 'type')) for label, _ in told['vias']), where
        assert told['twin'] == told['picture'], where
        assert 'Order contains Product (object link)' in told['twinText'], where
        assert told['overlaps'] == 0, where
        assert told['sku'] == [['sku', 'vowl-datatype-property']], where
    assert seen['errors'] == []


def test_the_notation_s_colours_meet_aa():
    """The VOWL fills (V-41), each with the text the page writes on it, at WCAG 2.2 AA; a pale ink on them would fail."""
    from test_look import CSS, ratio, tokens
    start = CSS.index(':root { --vowl-class')
    t = tokens(CSS[start:CSS.index('}', start)])
    assert (t['vowl-class'], t['vowl-external'], t['vowl-datatype'], t['vowl-datatype-property']) == ('#aaccff', '#3366cc', '#ffcc33', '#99cc66')
    for ground in ('vowl-class', 'vowl-rdf', 'vowl-datatype', 'vowl-datatype-property', 'vowl-deprecated'):
        assert ratio(t['vowl-ink'], t[ground]) >= 4.5, ground
    assert ratio('#ffffff', t['vowl-external']) >= 4.5
    assert ratio('#9a948c', t['vowl-class']) < 4.5   # the planted defect: a faint ink is caught
