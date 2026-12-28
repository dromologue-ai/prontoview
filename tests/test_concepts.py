"""The Concepts perspective (change 094, spec 005 V-61 to V-64): a source's headings, areas and lists of values on their own.

The fixture is a made-up community garden written as the ontology skills write one. It holds the shapes that are easy to
get wrong: values that only say which scheme they are in, an area under a heading of another ontology, an area under two
others, a ring of concepts with no top, and a bounded context."""
import json
from pathlib import Path
import subprocess
import threading
import time
import os

import pytest

from prontoview import builder, concepts, diagram, index, personal, views
from prontoview.server import Session, make_server
from test_page import HERE, node_playwright

GARDEN = Path(__file__).resolve().parent / 'concepts' / 'garden.ttl'
FULL = Path(__file__).resolve().parent / 'vowl' / 'full.ttl'
G = 'https://example.org/garden#'
CONCEPTS = {'Garden areas', 'Growing', 'Beds', 'People', 'Tools', 'Rota', 'Planting statuses', 'Sown', 'Harvested', 'Round', 'About', 'Operations'}


@pytest.fixture
def garden(tmp_path):
    return index.open_source(GARDEN, tmp_path / 'cache')


def drawn(ix, iri=None, limit=80):
    told = diagram.diagram(ix, 'concepts', iri, limit)
    name = {n['id']: n['label'] for n in told['nodes']}
    return told, set(name.values()), {(name[e['from']], e['kind'], name[e['to']]) for e in told['edges']}


def only_concepts(told):
    """What the perspective promises: concepts, schemes and collections, and no line but those between them."""
    return all(n['element'] in ('concept', 'scheme') for n in told['nodes']) and not \
        {e['kind'] for e in told['edges']} - {'broader', 'top', 'member', 'related', 'in-scheme'}


def test_the_perspectives_are_in_the_order_an_ontology_is_built():
    assert diagram.PERSPECTIVES == ('concepts', 'vocabulary', 'hierarchy', 'links', 'rules')
    assert personal.clean_layout({'perspective': 'concepts'}) == {'perspective': 'concepts'}


def test_the_concepts_are_drawn_alone_and_none_floats_loose(garden):
    told, labels, lines = drawn(garden)
    assert labels == CONCEPTS and told['complete'] and only_concepts(told)
    # A value that only says which scheme it is in is joined to that scheme; one with a broader concept is not joined twice.
    assert ('Sown', 'in-scheme', 'Planting statuses') in lines and ('Tools', 'in-scheme', 'Garden areas') in lines
    assert ('Beds', 'broader', 'Growing') in lines and not any(k == 'in-scheme' and f == 'Beds' for f, k, _ in lines)
    assert ('People', 'top', 'Garden areas') in lines and ('People', 'in-scheme', 'Garden areas') not in lines
    # Planted: a drawing with the classes let in, as the vocabulary has them, is not one of concepts alone.
    assert not only_concepts(diagram.diagram(garden, 'vocabulary'))


def test_a_class_is_found_by_the_concept_it_falls_into(garden):
    assert drawn(garden, G + 'Plot')[0]['focus'] == G + 'beds'
    assert drawn(garden, G + 'RaisedPlot')[0]['focus'] == G + 'beds'       # through its superclass
    assert drawn(garden, G + 'sown')[0]['focus'] == G + 'sown'
    told, labels, _ = drawn(garden, G + 'Crop')                            # in no concept: the concepts are drawn all the same
    assert told['focus'] is None and labels == CONCEPTS
    with pytest.raises(KeyError):
        diagram.diagram(garden, 'concepts', G + 'Nothing')


def test_the_listing_gives_the_areas_first_and_each_list_of_values_with_what_takes_it(garden):
    told = concepts.listing(garden)
    assert [(s['label'], s['areas'], s['total']) for s in told['schemes']] == [('Garden areas', True, 5), ('Planting statuses', False, 2), (None, False, 2)]
    lines = [(i['scheme'], i['depth'], i['label']) for i in told['items']]
    assert lines == [(0, 0, 'Growing'), (0, 1, 'Beds'), (0, 1, 'Rota'), (0, 0, 'People'), (0, 0, 'Tools'), (1, 0, 'Harvested'), (1, 0, 'Sown'),
                     (2, 0, 'About'), (2, 1, 'Round')]                      # each once, the ring included
    by = {i['label']: i for i in told['items']}
    assert by['Growing']['synonyms'] == ['Cultivation'] and by['Growing']['definition'] == 'What is planted, and where.'
    assert [b['label'] for b in by['Growing']['broader']] == ['Operations'] and [b['label'] for b in by['Rota']['broader']] == ['People']
    assert [t['label'] for t in by['Growing']['things']['items']] == ['Planting'] and by['Growing']['within'] == 2
    assert by['Tools']['within'] == 0
    said = lambda uses: [(u['link']['label'], u['from']['label'], u['count']) for u in uses]  # noqa: E731
    assert said(by['Sown']['uses']) == [('status', 'Planting', 2)] and said(by['Harvested']['uses']) == [('status', 'Planting', 0)]
    assert said(told['schemes'][1]['uses']) == [('status', 'Planting', 0)] and by['Growing']['uses'] == []
    assert [m['label'] for m in told['unplaced']['items']] == ['Crop']       # Raised plot is placed through Plot
    assert views.overview(garden)['areas'] == 3


def test_the_listing_pages_and_finds_by_any_name(garden):
    whole = concepts.listing(garden)['items']
    parts = [concepts.listing(garden, offset, 2)['items'] for offset in range(0, 10, 2)]
    assert [i['iri'] for part in parts for i in part] == [i['iri'] for i in whole]
    found = concepts.listing(garden, q='cultiv')
    assert [i['label'] for i in found['items']] == ['Growing'] and found['total'] == 1 and len(found['schemes']) == 1
    assert concepts.listing(garden, q='nothing like it')['items'] == []


def test_a_bounded_context_is_part_of_the_ontology_and_is_listed(garden):
    context, = concepts.listing(garden)['contexts']
    assert context['label'] == 'Allotments' and [s['label'] for s in context['serves']] == ['Growing']
    assert [t['label'] for t in context['includes']] == ['Planting', 'Plot']
    data = {i['label'] for i in views.table(garden, layer='data')['rows']}
    assert data == {'Beans in plot 1', 'Peas in plot 2'}                    # planted before: the context was listed as a record


def test_the_map_sizes_each_scheme_by_its_concepts(garden):
    told = views.map_view(garden, None, 100, perspective='concepts')
    sizes = {i['label']: (i['size'], i['children']) for i in told['items']}
    assert sizes == {'Garden areas': (4, 2), 'Operations': (4, 1), 'Planting statuses': (3, 2)}
    level = views.map_view(garden, G + 'growing', 100, perspective='concepts')
    assert [i['label'] for i in level['items']] == ['Beds', 'Rota'] and level['centre']['label'] == 'Growing'


def test_the_colours_the_skills_write_are_read(garden):
    colour = lambda name: (builder.archetype_of(garden.store, G + name) or {}).get('colour')  # noqa: E731
    assert [colour(n) for n in ('Planting', 'Gardener', 'Crop', 'Plot', 'RaisedPlot')] == ['pink', 'yellow', 'blue', 'green', None]


def test_a_source_with_no_concepts_says_so(tmp_path):
    path = tmp_path / 'plain.ttl'
    path.write_text('@prefix owl: <http://www.w3.org/2002/07/owl#> . <https://example.org/a> a owl:Class .')
    ix = index.open_source(path, tmp_path / 'cache')
    assert concepts.listing(ix)['declared'] is False and concepts.listing(ix)['items'] == []
    assert diagram.diagram(ix, 'concepts', 'https://example.org/a')['nodes'] == [] and views.overview(ix)['areas'] == 0


def test_the_page_opens_on_the_concepts_and_shows_them_every_way_from_the_server_and_a_draft(pinned, tmp_path):
    if not node_playwright():
        pytest.skip('Playwright is not installed')
    copy = tmp_path / 'garden.ttl'
    copy.write_bytes(GARDEN.read_bytes())
    session = Session({'garden.ttl': copy}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/concepts.cjs'), url, str(copy)], capture_output=True, text=True, timeout=180,
                             env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    assert seen['first']['button'].endswith('Concepts · VOWL diagram') and 'perspective=concepts' in seen['first']['address']
    assert seen['order'] == ['Concepts', 'Vocabulary', 'Hierarchy', 'Links', 'Rules']
    assert len(set(seen['says'])) == 5 and all(seen['says'])
    told = seen['server']
    # Everything drawn is in the text twin, and the concepts are drawn open, which the button says.
    assert {t.split(',')[0] for t in told['twin']} == CONCEPTS and 'Sown in scheme Planting statuses' in told['lines']
    assert told['unfold'] == ['Fold all', 'true']
    assert [m for m in ('Garden areas', 'Operations', 'Planting statuses') if any(t.startswith(m) for t in told['map'])] == ['Garden areas', 'Operations', 'Planting statuses']
    assert told['headings'] == ['Headings and areas', 'Lists of values', 'Things in no area', 'Contexts']
    areas, statuses, none = told['outline']
    assert areas[0] == 'Garden areas' and areas[1][0] == 0 and areas[1][2:4] == ['What is planted, and where.', 'Cultivation']
    assert areas[2][:2] == [1, 'Beds, under Growing'] and areas[5][-1] == 'Nothing here yet'
    assert statuses[2] == [0, 'Sown', 'In the ground and not yet up.', '', 'status of Planting (2)']
    assert told['taken'] == ['Allowed as status of Planting'] and told['unplaced'] == ['Crop'] and told['found'] == ['Growing also under Operations']
    assert told['contexts'] == [['Allotments', "Where the garden's words apply.", 'Growing', 'Planting, Plot']]
    # The draft, read in the browser alone, says exactly what the server says.
    assert seen['draft'] == told and seen['askedOfDraft'] == []
    assert seen['old'].endswith('Hierarchy · VOWL diagram') and '(green)' in seen['archetype']
    assert ['Growing', 'What is planted, and where.', 'Cultivation'] in seen['meanings']


def test_a_large_scheme_is_listed_within_a_second(tmp_path):
    """Ten thousand concepts, five levels deep: the first page is measured, not guessed."""
    lines = ['@prefix : <https://example.org/large#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> . :s a skos:ConceptScheme .']
    lines += [f':c{n} a skos:Concept ; skos:prefLabel "Concept {n}" ; skos:inScheme :s {f"; skos:broader :c{n // 10}" if n >= 10 else ""} .' for n in range(1, 10_001)]
    path = tmp_path / 'large.ttl'
    path.write_text('\n'.join(lines))
    ix = index.open_source(path, tmp_path / 'cache')
    started = time.perf_counter()
    told = concepts.listing(ix)
    took = time.perf_counter() - started
    assert told['total'] == 10_000 and len(told['items']) == concepts.PAGE
    assert took < 1, f'{took:.2f} s'
