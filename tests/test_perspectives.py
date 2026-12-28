"""Perspectives apart from visualisations, VOWL in full and UML after the OMG Ontology Definition Metamodel (change 060,
spec 005 V-44 to V-49).

A perspective is what is looked at: the concepts (tests/test_concepts.py), the vocabulary, the hierarchy, the links or the
rules. A visualisation is how it is drawn: a VOWL diagram, a UML class diagram, a map or an outline. Every perspective can
be drawn every way. The fixture is a made-up lending library that uses every part of the notation."""
import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

from prontoview import diagram, index, personal, views
from prontoview.server import Session, make_server
from test_page import HERE, node_playwright

FULL = Path(__file__).resolve().parent / 'vowl' / 'full.ttl'
L = 'https://example.org/library#'
OWL = 'http://www.w3.org/2002/07/owl#'
XSD = 'http://www.w3.org/2001/XMLSchema#'


@pytest.fixture
def library(tmp_path):
    return index.open_source(FULL, tmp_path / 'cache')


def graph(ix, perspective, iri=None, limit=80):
    told = diagram.diagram(ix, perspective, iri, limit)
    by_id = {n['id']: n for n in told['nodes']}
    lines = {(by_id[e['from']]['label'], e['kind'], e['label'], by_id[e['to']]['label']) for e in told['edges']}
    return told, by_id, lines


def test_each_perspective_draws_only_its_own_terms(library):
    _, nodes, lines = graph(library, 'vocabulary')
    assert {n['label'] for n in nodes.values()} == {'Areas', 'Holdings', 'People', 'Printed', 'Item', 'Book', 'Member'}
    assert ('Printed', 'broader', None, 'Holdings') in lines and ('Holdings', 'top', None, 'Areas') in lines
    assert ('Item', 'in-concept', None, 'Holdings') in lines
    _, nodes, lines = graph(library, 'hierarchy')
    labels = {n['label'] for n in nodes.values()}
    # No concept and no link in the hierarchy; no hierarchy in the links: the planted defect of mixing them is caught here.
    assert not labels & {'Areas', 'Holdings', 'borrows', 'title'}
    assert not {kind for _, kind, _, _ in lines} - {'subclass', 'disjoint', 'set', 'parent'}
    _, nodes, lines = graph(library, 'links')
    assert not {kind for _, kind, _, _ in lines} - {'property'}
    assert not {n['label'] for n in nodes.values()} & {'Areas', 'Holdings', 'Loan rules'}
    _, nodes, lines = graph(library, 'rules')
    assert ('Loan rules', 'targets', None, 'Loan') in lines and ('Member rules', 'targets', None, 'Member') in lines
    assert {kind for _, kind, _, _ in lines} == {'targets', 'constraint'}
    with pytest.raises(ValueError):
        diagram.diagram(library, 'everything')


def test_the_hierarchy_draws_equivalence_set_operators_and_disjointness(library):
    told, nodes, lines = graph(library, 'hierarchy')
    book = nodes[L + 'Book']
    # Volume is the same class as Book: one node, a double circle that names it, never a second circle.
    assert [q['label'] for q in book['equivalent']] == ['Volume'] and L + 'Volume' not in nodes
    assert ('Book', 'subclass', None, 'Item') in lines
    assert ('Book', 'disjoint', None, 'Journal') in lines or ('Journal', 'disjoint', None, 'Book') in lines
    lendable = nodes[L + 'Lendable']
    assert lendable['operator'] == 'union' and lendable['element'] == 'class'
    assert {to for f, kind, _, to in lines if f == 'Lendable' and kind == 'set'} == {'Book', 'Recording'}
    assert nodes[L + 'ReferenceOnly']['operator'] == 'complement'
    assert ('Reference only', 'set', None, 'Lendable') in lines
    assert told['complete'] is True


def test_the_links_carry_their_inverse_characteristics_and_cardinalities(library):
    told, nodes, _ = graph(library, 'links')
    edges = {(e['label'], nodes[e['to']]['label']): e for e in told['edges']}
    # borrows and borrowed by are one line with two labels; the restriction on Member gives borrows at most 5.
    borrowed = edges[('borrowed by', 'Member')]
    assert borrowed['inverse'] == {'iri': L + 'borrows', 'label': 'borrows', 'cardinality': '0..5'}
    assert ('borrows', 'Item') not in edges
    of_item = edges[('of item', 'Item')]
    assert of_item['characteristics'] == ['functional'] and of_item['cardinality'] == '1'
    assert edges[('of item', 'Lendable')]['quantifier'] == 'some'
    # A cardinality that names no class belongs to the line to the range alone, in whatever order the restrictions are read.
    assert 'cardinality' not in edges[('of item', 'Lendable')]
    # Thing, a literal and each datatype are drawn again for every link that ends at them, as VOWL draws them.
    mentions = edges[('mentions', 'Thing')]
    assert nodes[mentions['from']]['element'] == nodes[mentions['to']]['element'] == 'thing'
    assert mentions['from'] != mentions['to']
    title = edges[('title', 'string')]
    assert nodes[title['to']]['copy'] is True and nodes[title['to']]['element'] == 'datatype'
    assert title['element'] == 'datatype-property'


def test_the_rules_draw_each_constraint_with_its_counts(library):
    told, nodes, _ = graph(library, 'rules')
    constraints = {(nodes[e['from']]['label'], e['label'], nodes[e['to']]['label']): e['cardinality']
                   for e in told['edges'] if e['kind'] == 'constraint'}
    assert constraints == {('Loan', 'due', 'date'): '1', ('Loan', 'of item', 'Item'): '1..*', ('Member', 'borrows', 'Item'): '0..5'}


def test_a_focus_draws_round_it_and_a_limit_cuts_the_rest(library):
    told = diagram.diagram(library, 'links', L + 'borrows')
    assert told['focus'] == L + 'borrows'
    assert any(e.get('focus') or (e.get('inverse') or {}).get('iri') == L + 'borrows' for e in told['edges'])
    small = diagram.diagram(library, 'hierarchy', L + 'Item', limit=5)
    assert len(small['nodes']) <= 5 and small['complete'] is False
    assert small['nodes'][0]['iri'] == L + 'Item' and small['nodes'][0]['focus'] is True
    with pytest.raises(KeyError):
        diagram.diagram(library, 'links', L + 'Nothing')


def test_outlines_and_maps_follow_the_perspective(library):
    tops = lambda section: [i['label'] for i in views.roots(library, 0, 50, section=section)['items']]  # noqa: E731
    assert tops('vocabulary') == ['Areas']
    assert 'Holdings' not in tops('hierarchy') and 'Item' in tops('hierarchy')
    assert set(tops('links')) == {'borrowed by', 'borrows', 'due', 'mentions', 'of item', 'title'}
    with pytest.raises(ValueError):
        views.roots(library, 0, 50, section='everything')
    by = lambda perspective: {i['label']: i for i in views.map_view(library, None, 100, perspective=perspective)['items']}  # noqa: E731
    assert 'Areas' in by('vocabulary') and 'Areas' not in by('hierarchy')
    links = by('links')
    assert links['Loan']['size'] == 2 and links['Item']['size'] == 2
    assert by('rules') == {'Loan': {**by('rules')['Loan'], 'size': 2}, 'Member': {**by('rules')['Member'], 'size': 1}}


def test_the_personal_file_keeps_the_perspective():
    assert personal.clean_layout({'view': 'uml', 'perspective': 'links'}) == {'view': 'uml', 'perspective': 'links'}
    assert personal.clean_layout({'view': 'outline'}) == {'view': 'outline'}
    with pytest.raises(personal.PersonalError):
        personal.clean_layout({'perspective': 'everything'})


def test_every_perspective_is_drawn_every_way_from_the_server_and_a_draft(pinned, tmp_path):
    if not node_playwright():
        pytest.skip('Playwright is not installed')
    # A copy, so the marks file the page writes beside the source stays out of the repository.
    copy = tmp_path / 'full.ttl'
    copy.write_bytes(FULL.read_bytes())
    session = Session({'full.ttl': copy}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/perspectives.cjs'), url, str(copy), os.environ.get('PRONTOVIEW_PERSPECTIVES_SHOT', '')],
                             capture_output=True, text=True, timeout=300, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    # Change 062: folding and zoom. The fixture's one parent starts open, on the way to the focus; folding it draws fewer
    # terms, the twin saying how many are folded away, and showing them again draws the same terms as at the start.
    fold = seen['fold']
    start, all_ = fold['start'], fold['all']
    assert fold.get('parent') == ['https://example.org/library#Item', 'true'], fold
    assert start['twin'] == start['nodes'] and start['twinFolds'] == len(start['folds']), fold
    assert fold['closed']['nodes'] < start['nodes'] and fold['closed']['folded'], fold
    assert fold['closed']['twin'] == fold['closed']['nodes'], fold
    assert fold['opened']['nodes'] == start['nodes'] and not fold['opened']['folded'], fold
    assert all(f[1] == 'true' for f in all_['folds']) and all_['nodes'] >= start['nodes'], fold
    # Each press of + narrows the view by half again, centred on the term chosen; − widens it by the same.
    zoom = fold['zoom']
    assert abs(zoom['ratio'] - 2.25) < 0.01 and abs(zoom['out'] - 1.5) < 0.01, zoom
    assert abs(zoom['centre'][0] - zoom['at'][0]) < 1 and abs(zoom['centre'][1] - zoom['at'][1]) < 1, zoom
    for where in ('server', 'draft'):
        told = seen[where]
        for key, drawn in told['drawn'].items():
            perspective, visual = key.split(' ')
            assert drawn['shown'], (where, key)
            if visual in ('picture', 'uml'):
                # Nothing overlaps, and every term, line and attribute is in the text twin.
                assert drawn['overlaps'] == 0, (where, key)
                assert drawn['twin'] == drawn['nodes'] + drawn['edges'] + drawn['attributes'], (where, key)
                assert drawn['nodes'] > 0, (where, key)
        vowl = told['drawn']['hierarchy picture']
        assert vowl['double'] == 1 and 'vowl-union' in vowl['elements'] and 'vowl-complement' in vowl['elements']
        assert 'url(#dg-arrow-open)' in vowl['markers'] and 'Disjoint with' in vowl['labels']
        links = told['drawn']['links picture']
        assert 'url(#dg-arrow)' in links['markers'] and 'borrows 0..5' in links['labels']
        assert links['elements'].count('vowl-thing') == 2 and 'vowl-datatype' in links['elements']
        uml = told['drawn']['links uml']
        assert '\u00abowlClass\u00bb' in uml['texts'] and 'title : string' in uml['texts'] and '+borrowed by' in uml['labels']
        assert 'url(#dg-open)' in uml['markers']
        assert 'url(#dg-triangle)' in told['drawn']['hierarchy uml']['markers']
        assert '\u00abnodeShape\u00bb' in told['drawn']['rules uml']['texts']
        said = told['outline'].pop('concepts')
        assert all(word in said for word in ('Headings and areas', 'Holdings', 'Printed', 'Item'))
        assert told['outline'] == {'hierarchy': 'Item', 'links': 'borrowed by', 'vocabulary': True, 'rules': True}
        assert 'view=outline&perspective=rules' in told['address']
        assert told['keyboard'] == 'Book'
    # The draft is drawn as the source is.
    for key in seen['server']['drawn']:
        s, d = seen['server']['drawn'][key], seen['draft']['drawn'][key]
        assert (s.get('nodes'), s.get('edges'), s.get('labels')) == (d.get('nodes'), d.get('edges'), d.get('labels')), key


DEEP = Path(__file__).resolve().parent / 'vowl' / 'deep.ttl'


def test_a_tree_opens_folded_below_the_focus_and_unfolds_by_its_signs(pinned, tmp_path):
    """Change 062: a parent off the way to the focus starts folded under its + sign, in VOWL and in UML; + shows its
    children, drawn below it. The planted defect of drawing every term at the start shows as Oak, Ash and Rose in sight."""
    if not node_playwright():
        pytest.skip('Playwright is not installed')
    copy = tmp_path / 'deep.ttl'
    copy.write_bytes(DEEP.read_bytes())
    session = Session({'deep.ttl': copy}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/fold.cjs'), url], capture_output=True, text=True, timeout=180,
                             env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    for view in ('picture', 'uml'):
        told = seen[view]
        # Change 063: the first view starts on the source's own Plant, not on PROV's Entity above it (the planted defect of
        # starting on the first top shows as Entity in focus), and the zoom buttons are on the picture.
        assert told['focus'] == 'Plant' and told['zoom'], told
        assert told['start'] == ['Entity', 'Flower', 'Plant', 'Tree'], told
        assert told['signs'] == {'Fold away the 1 term under Entity': '\u2212', 'Fold away the 2 terms under Plant': '\u2212',
                                 'Show the 2 terms under Tree': '+', 'Show the 1 term under Flower': '+'}, told
        assert '3 more terms are folded away' in told['folded'], told
        assert told['tree'] == ['Ash', 'Entity', 'Flower', 'Oak', 'Plant', 'Tree'], told
        assert told['both'] == ['Ash', 'Entity', 'Flower', 'Oak', 'Plant', 'Rose', 'Tree'] and told['below'], told
