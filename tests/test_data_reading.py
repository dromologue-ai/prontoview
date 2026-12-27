"""The data reading: a source opened as data, for someone who is not looking at its ontology (spec 015 D-01 to D-09,
spec 005 V-53 and V-54; change 082).

The fixture (tests/garden.py) is a fictional botanic garden. The table and the page of an item are tested against what
the publisher states; then the page is driven in a real browser at 1,400 by 900 and 390 by 844 by tests/browser/data.cjs,
and the same pages are read from a published site and held to say the same."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest

import garden
from garden import D, G
from prontoview import publish as publishing
from prontoview.cli import main
from prontoview.server import Session, make_server
from test_page import HERE, node_playwright

LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'
OPEN = {'plants': {'ontology': 'garden', 'open': 'data'}}


@pytest.fixture(scope='module')
def plants(tmp_path_factory):
    folder = tmp_path_factory.mktemp('garden')
    return Session(garden.write(folder), folder / 'cache', about=OPEN)


def table(session, of, **more):
    return session.answer('search', {'source': 'plants', 'columns': '1', 'class': G + of, **{k: str(v) for k, v in more.items()}})


def page(session, name, **more):
    return session.answer('term', {'source': 'plants', 'iri': D + name, **({} if 'key' in more else {'page': '1'}), **{k: str(v) for k, v in more.items()}})


def paged(told):
    return told.get('page', told)


def cells(row):
    return [[v.get('label', v.get('value')) for v in c['values']] for c in row['cells']]


def other(tmp_path, data, ontology=''):
    (tmp_path / 'o.ttl').write_text(garden.ontology() + ontology)
    (tmp_path / 'd.ttl').write_text(data)
    return Session({'garden': tmp_path / 'o.ttl', 'plants': tmp_path / 'd.ttl'}, tmp_path / 'cache', about={'plants': {'ontology': 'garden'}})


PREFIXES = f'@prefix g: <{G}> .\n@prefix d: <{D}> .\n@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'


def test_a_table_has_the_columns_its_shapes_order_under_the_names_they_give(plants):
    told = table(plants, 'Plant')
    # Not the order they are written in (height is first), nor the properties' own labels ("in bed").
    assert [c['label'] for c in told['columns']] == ['Bed', 'Planted on', 'Height in cm', 'Species'] and told['ordered']
    first = next(r for r in told['rows'] if r['label'] == 'Plant 1')
    assert cells(first) == [['North border'], ['2024-02-02'], ['7'], ['Iris']]
    assert first['cells'][0]['values'][0]['iri'] == D + 'north'         # a link stays a link
    assert told['total'] == told['of'] == garden.PLANTS + 1


def test_with_no_order_the_columns_are_those_most_items_have_that_tell_them_apart(plants):
    told = table(plants, 'Bed')
    names = [c['label'] for c in told['columns']]
    # "Garden" is the same in every row, so it tells no two beds apart and is left out.
    assert set(names) == {'Aspect', 'Soil', 'area in metres', 'tended by'} and not told['ordered']
    for n in range(len(names)):
        assert len({tuple(cells(r)[n]) for r in told['rows']}) > 1, names[n]


def test_a_column_sorts_by_size_both_ways_with_an_item_that_has_none_last(plants):
    for sort, wanted in ((G + 'height', sorted), ('-' + G + 'height', lambda v: sorted(v, reverse=True))):
        heights = [cells(r)[2] for r in table(plants, 'Plant', sort=sort)['rows']]
        # As words, 105 would come before 14.
        assert [int(h[0]) for h in heights[:-1]] == wanted(int(h[0]) for h in heights[:-1]) and heights[-1] == [], sort


def test_a_linked_value_filters_and_each_choice_says_what_it_would_leave(plants):
    told = table(plants, 'Plant')
    beds = next(f for f in told['filters'] if f['label'] == 'Bed')
    assert [(c['label'], c['count']) for c in beds['choices']] == [('North border', 44), ('Pond edge', 2)]
    kept = table(plants, 'Plant', where=f'{G}inBed {D}pond')
    assert [r['label'] for r in kept['rows']] == ['Plant 23', 'Plant 46'] and (kept['total'], kept['of']) == (2, 47)
    # Both are irises, so species would tell them apart no further and is not offered; bed is, to choose another.
    assert [f['label'] for f in kept['filters']] == ['Bed'] and kept['filters'][0]['chosen'] == D + 'pond'
    assert table(plants, 'Plant', q='plant 23')['total'] == 1


@pytest.mark.parametrize('asked', [{'sort': G + 'nothing'}, {'where': G + 'inBed'}, {'where': f'{G}nothing {D}pond'},
                                   {'where': f'{G}inBed {D}pond {G}inBed {D}north'}, {'sort': "x' OR 1=1"}])
def test_a_sort_or_filter_that_is_not_a_column_is_refused(plants, asked):
    with pytest.raises(ValueError):
        table(plants, 'Plant', **asked)


def test_a_table_is_given_a_page_at_a_time(plants):
    whole = [r['iri'] for r in table(plants, 'Plant')['rows']]
    assert [r['iri'] for at in range(0, 47, 20) for r in table(plants, 'Plant', offset=at, limit=20)['rows']] == whole


def test_an_item_shows_its_facts_then_what_is_linked_to_it_from_both_ends_under_labels(plants):
    told = paged(page(plants, 'north'))
    assert [f['label'] for f in told['facts']] == ['area in metres', 'Aspect', 'Garden', 'Soil']
    # By sh:group, in the groups' order; "in bed" leads here, so it is named by its inverse.
    assert [(s['label'], [(g['label'], g['total'], len(g['items'])) for g in s['gatherings']]) for s in told['linked']] == \
        [('Planting', [('Holds these plants', 44, 44)]), ('Upkeep', [('tended by', 1, 1)])]
    # Stated by the bed alone ("holds") or by the plant alone ("in bed"), a link shows once, at both ends.
    assert [g['label'] for s in paged(page(plants, 'late'))['linked'] for g in s['gatherings']] == ['Bed']
    assert [i['label'] for i in paged(page(plants, 'south'))['linked'][0]['gatherings'][0]['items']] == ['A late arrival']


def test_a_link_with_no_label_or_inverse_reads_as_words_and_never_as_a_property_name(plants):
    names = [g['label'] for s in paged(page(plants, 'ada'))['linked'] for g in s['gatherings']]
    assert names == ['Linked here by \u201ctended by\u201d', 'Linked here by \u201cwatered by\u201d']


def test_a_gathering_too_long_to_show_at_once_gives_the_rest(tmp_path):
    lines = [PREFIXES, 'd:north a g:Bed ; rdfs:label "North" .'] + [f'd:q{n} a g:Plant ; rdfs:label "Q {n}" ; g:inBed d:north .' for n in range(120)]
    s = other(tmp_path, '\n'.join(lines))
    first = paged(page(s, 'north'))['linked'][0]['gatherings'][0]
    rest = page(s, 'north', key=first['key'], offset=len(first['items']))
    rest = rest.get('more', rest)
    assert first['total'] == 120 and len(first['items']) == 50
    assert [i['label'] for i in first['items'] + rest['items']] == [f'Q {n}' for n in range(120)]
    with pytest.raises(KeyError):
        page(s, 'north', key=G + 'nothing', offset=0)


def test_every_class_is_counted_and_one_under_no_facet_is_still_reached(tmp_path):
    # The index's summary keeps the 200 largest classes; counted from it, the smallest here would read as empty.
    lines = [PREFIXES, 'd:one a g:Storm ; rdfs:label "One" .', 'd:odd a g:Oddity ; rdfs:label "Odd" .']
    lines += [f'd:x{n}_{m} a g:X{n} ; rdfs:label "x" .' for n in range(205) for m in range(2)]
    told = other(tmp_path, '\n'.join(lines)).answer('facets', {'source': 'plants'})
    assert next(c['items'] for f in told['facets'] for c in f['classes'] if c['label'] == 'Storm') == 1
    assert G + 'Oddity' in {c['iri'] for c in told['others']} and len(told['others']) == 206


def test_open_is_said_only_where_it_was_asked_for_and_a_bad_value_is_refused(tmp_path, capsys):
    files = garden.write(tmp_path)
    told = {s['name']: s for s in Session(files, tmp_path / 'c', about=OPEN).answer('session', {})['sources']}
    assert told['plants']['open'] == 'data' and 'open' not in told['garden']
    plain = Session(files, tmp_path / 'c', about={'plants': {'ontology': 'garden'}}).answer('session', {})['sources']
    assert all('open' not in s for s in plain)
    for wrong in ('plants=table', 'plants.ttl=table', 'nowhere=data', 'plants.ttl'):
        with pytest.raises(SystemExit):
            main(['serve', str(files['garden']), str(files['plants']), '--open', wrong, '--no-browser'])
        assert capsys.readouterr().err
        with pytest.raises(SystemExit):
            main(['publish', '--source', f'plants={files["plants"]}', '--open', wrong, '--out', str(tmp_path / 'site')])


def published(folder, opens):
    files = garden.write(folder)
    out = folder / ('open' if opens else 'plain')
    publishing.publish(out, [f'{n}={f}' for n, f in files.items()], about=['plants=data'], maps=['plants=garden'], opens=opens)
    return out


def test_a_published_site_says_open_and_with_no_option_is_written_as_before(tmp_path):
    entry = lambda out: next(s for s in json.loads((out / 'sources.json').read_text())['sources'] if s['name'] == 'plants')  # noqa: E731
    with_it, without = entry(published(tmp_path, ['plants=data'])), entry(published(tmp_path, []))
    assert with_it.pop('open') == 'data' and 'open' not in without
    assert set(with_it) == set(without)


@pytest.fixture(scope='module')
def driven(tmp_path_factory):
    if not node_playwright():
        pytest.skip('Playwright is not installed')
    folder = tmp_path_factory.mktemp('driven')
    files = garden.write(folder)
    servers, urls = [], []
    for about in (OPEN, {'plants': {'ontology': 'garden'}}):
        s = Session(files, folder / 'cache', about=about)
        servers.append(make_server(s)); urls.append(f'http://127.0.0.1:{servers[-1].server_port}/?token={s.token}')
    site = published(tmp_path_factory.mktemp('site'), ['plants=data'])

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    servers.append(ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(site))))
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run([shutil.which('node'), str(HERE / 'browser/data.cjs'), *urls, f'http://127.0.0.1:{servers[2].server_port}/',
                              os.environ.get('PRONTOVIEW_DATA_SHOT', '')],
                             capture_output=True, text=True, timeout=240, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        for server in servers:
            server.shutdown(); server.server_close()


SIZES = pytest.mark.parametrize('size', ['wide', 'narrow'])
FACETS = [name for name, _ in garden.FACETS]
MAKING = ('build', 'create', 'new', 'draft', 'map', 'ontolog', 'rules', 'vowl', 'uml', 'open a file')


@SIZES
def test_the_first_screen_names_every_facet_and_offers_nothing_that_makes_an_ontology(driven, size):
    told = driven[size]['first']
    assert told['named'] == FACETS and [p['name'] for p in told['parts']] == FACETS
    assert told['parts'][0]['note'] == 'What grows here.' and told['parts'][0]['classes'] == ['Plant 47', 'Species 2']
    assert told['parts'][2]['questions'] == 12
    making = [o for o in told['offered'] if any(w in o.lower() for w in MAKING)]
    assert making == ['See the ontology'], told['offered']


@SIZES
def test_the_table_shows_sorts_filters_and_keeps_its_place_in_the_address(driven, size):
    told = driven[size]
    assert told['table']['columns'] == ['Name', 'Bed', 'Planted on', 'Height in cm', 'Species'] and told['tableFocus']['text'] == 'Plant'
    assert ['Plant 1', 'North border', '2 Feb 2024', '7', 'Iris'] in told['table']['rows'] and told['table']['markup'] == 0
    up, down = ([int(v) for v in told[way][:-1]] for way in ('up', 'down'))
    assert up == sorted(up) and down == up[::-1] and told['up'][-1] == told['down'][-1] == ''
    assert told['sortFocus']['tag'] == 'BUTTON' and told['sortFocus']['text'].startswith('Height')
    # Filtered while still sorted by height, the tallest first.
    assert [r[0] for r in told['filtered']['rows']] == ['Plant 46', 'Plant 23'] and told['filtered']['status'] == '2 of 47 items'
    assert 'where=' in told['address'] and told['reloaded'] == told['filtered']
    assert len(told['beds']['columns']) >= 4
    for n in range(1, 4):
        assert len({r[n] for r in told['beds']['rows']}) > 1


@SIZES
def test_an_item_linked_to_forty_others_gathers_them_and_each_opens(driven, size):
    told = driven[size]
    assert told['item']['groups'] == ['Planting', 'Upkeep'] and told['item']['last'] == 'raw'
    assert told['item']['gatherings'][0] == {'name': 'Holds these plants', 'tally': '44', 'items': 44}
    assert told['item']['raw'] is False and told['item']['seenAddress'] is False
    assert told['itemFocus']['text'] == 'North border' and told['itemFocus']['inside']
    assert told['opened']['heading'].startswith('Plant ') and 'view=item' in told['opened']['address']
    assert 'Bed' in told['opened']['gatherings']
    assert told['unlabelled'][1] == 'Linked here by \u201cwatered by\u201d'


@SIZES
def test_an_answer_takes_the_lists_place_with_its_heading_in_the_window_and_the_focus(driven, size):
    for answer in (driven[size]['answer'], driven[size]['plainAnswer']):
        assert answer['focus']['text'] == 'Question 9: who waters what?' and answer['focus']['inside'] and answer['lists'] == 0, answer
    assert driven[size]['questions'] == 13 and driven[size]['plainAnswer']['back'] == 'Question 9: who waters what?'


@SIZES
def test_the_ontology_is_one_link_away_and_with_no_option_the_source_opens_as_before(driven, size):
    assert driven[size]['ontology'] == {'data': False, 'pane': True, 'perspectives': 4, 'build': True}
    plain = driven[size]['plain']
    assert (plain['data'], plain['pane'], plain['switch'], plain['build']) == (False, True, False, True) and 'reading' not in plain['hash']


@SIZES
def test_opening_the_start_points_moves_nothing_and_the_first_drawing_is_in_the_window(driven, size):
    for layer, told in driven[size]['layout'].items():
        assert told['panel'] and told['before'] == told['after'], layer
        if size == 'wide':
            assert told['before']['focus']['bottom'] <= told['before']['window'], layer
    if size == 'wide':
        assert abs(driven[size]['layout']['ontology']['before']['layout']['bottom'] - 900) <= 1


@SIZES
def test_no_page_of_the_reading_is_wider_than_the_window(driven, size):
    assert max(driven[size]['wide']) <= 0


def test_a_published_site_reads_as_the_server_does(driven):
    assert driven['errors'] == []
    assert set(driven['served']) == set(driven['published'])
    for name, lines in driven['served'].items():
        assert lines == driven['published'][name], name
