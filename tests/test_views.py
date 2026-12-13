"""The index and the views: search, the tree, the focus rings with their groups, and the detail panel (design: making
very large ontologies easy). A small generated ontology with one wide relation shows the grouping rule."""
from pathlib import Path

import pytest

from prontoview import index, views

CAT = 'https://example.org/riverside#'
SHELF = 'https://example.org/ns/shelf#'


def test_search_finds_by_label_prefix_and_ranks_the_exact_label_first(example):
    found = views.search(example, 'hist')['results']
    assert found[0]['iri'] == CAT + 'section-history'
    assert views.search(example, 'History')['results'][0]['label'] == 'History'
    assert views.search(example, '')['results'] == []
    assert views.search(example, '"); DROP TABLE terms; --')['results'] == []


def test_the_tree_starts_at_the_sections_and_opens_a_page_at_a_time(example):
    """The hierarchy the declaration's roles name (change 036): sections hold books, and books have chapters."""
    tops = views.roots(example)
    assert {item['iri'] for item in tops['items']} >= {CAT + 'section-fiction', CAT + 'section-history', CAT + 'section-science'}
    opened = views.children(example, CAT + 'section-history')
    assert [item['iri'] for item in opened['items']] == [CAT + 'history-01', CAT + 'history-02'] or opened['total'] == 2


def test_the_focus_view_groups_relations_and_reads_literals_as_text(example):
    shown = views.focus(example, CAT + 'history-01')
    assert shown['focus']['label'] == 'Bridges of the Northern Canal'
    assert [p['iri'] for p in shown['parents']] == [CAT + 'section-history']
    out = {group['predicate']: group for group in shown['out']}
    assert out[SHELF + 'hasChapter']['members'][0]['iri'] == CAT + 'history-01-chapter-1'
    assert any(literal['predicate'] == SHELF + 'catalogueNote' for literal in shown['literals'])


def test_the_detail_panel_shows_shapes_and_provenance(example):
    shown = views.detail(example, CAT + 'history-01')
    assert SHELF + 'BookShape' in shown['shapes']
    assert [p['predicate'] for p in shown['provenance']] == [SHELF + 'catalogueNote']
    assert shown['definition'] == 'How a canal and its forty bridges were built and kept.'
    with pytest.raises(KeyError):
        views.detail(example, CAT + 'no-such-term')


@pytest.fixture(scope='module')
def wide(tmp_path_factory):
    """One hub with 2,500 members of one relation, in two namespaces, to show the grouping rule."""
    folder = tmp_path_factory.mktemp('wide')
    lines = ['<http://a.example/hub> <http://www.w3.org/2000/01/rdf-schema#label> "Hub" .']
    for n in range(2500):
        ns = 'http://a.example/' if n % 5 else 'http://b.example/'
        lines.append(f'<http://a.example/hub> <http://a.example/has> <{ns}m{n:04d}> .')
        lines.append(f'<{ns}m{n:04d}> <http://www.w3.org/2000/01/rdf-schema#label> "Member {n:04d}" .')
    path = folder / 'wide.nt'
    path.write_text('\n'.join(lines) + '\n')
    return index.open_source(path, folder / 'cache')


def test_a_group_larger_than_ten_opens_into_at_most_ten_ranges_and_never_more_than_three_levels(wide):
    shown = views.focus(wide, 'http://a.example/hub')
    group = shown['out'][0]
    assert group['count'] == 2500 and 'members' not in group
    assert len(group['groups']) <= views.GROUP_LIMIT
    assert group['groups'][0]['label'] == 'Member 0000 to Member 0249'
    assert sum(g['count'] for g in group['groups']) == 2500
    first = group['groups'][0]
    level2 = views.groups(wide, 'http://a.example/hub', 'http://a.example/has', 'out', first['start'], first['end'], 1)
    assert len(level2['groups']) <= views.GROUP_LIMIT and level2['groups'][0]['count'] == 25
    inner = level2['groups'][0]
    level3 = views.groups(wide, 'http://a.example/hub', 'http://a.example/has', 'out', inner['start'], inner['end'], 2)
    assert 'groups' in level3 and all(g['count'] <= 10 for g in level3['groups'])
    deepest = views.groups(wide, 'http://a.example/hub', 'http://a.example/has', 'out', 0, 2500, views.DEPTH_LIMIT)
    assert 'members' in deepest and len(deepest['members']) == views.PAGE and deepest['more'] == 2500 - views.PAGE


def test_members_are_in_natural_order(tmp_path):
    lines = [f'<http://x.example/hub> <http://x.example/has> <http://x.example/t{n}> .\n'
             f'<http://x.example/t{n}> <http://www.w3.org/2000/01/rdf-schema#label> "Test {n}" .' for n in (10, 2, 1)]
    path = tmp_path / 'order.nt'
    path.write_text('\n'.join(lines) + '\n')
    opened = index.open_source(path, tmp_path / 'cache')
    group = views.focus(opened, 'http://x.example/hub')['out'][0]
    assert [m['label'] for m in group['members']] == ['Test 1', 'Test 2', 'Test 10']


def test_an_unchanged_source_reuses_its_index_and_a_changed_one_is_rebuilt(tmp_path):
    path = tmp_path / 'one.ttl'
    path.write_text('<http://x.example/a> <http://www.w3.org/2000/01/rdf-schema#label> "A" .\n')
    first = index.open_source(path, tmp_path / 'cache')
    again = index.open_source(path, tmp_path / 'cache')
    assert first.folder == again.folder
    path.write_text('<http://x.example/a> <http://www.w3.org/2000/01/rdf-schema#label> "B" .\n')
    changed = index.open_source(path, tmp_path / 'cache')
    assert changed.folder != first.folder and views.term_brief(changed, 'http://x.example/a')['label'] == 'B'


def test_a_source_that_does_not_parse_leaves_no_index(tmp_path):
    path = tmp_path / 'bad.ttl'
    path.write_text('this is not turtle\n')
    with pytest.raises(SyntaxError):
        index.open_source(path, tmp_path / 'cache')
    assert not any((tmp_path / 'cache').glob('*/ready.json'))


def test_the_map_sizes_each_cluster_by_what_lies_under_it_and_counts_what_lies_outside(example, wide):
    top = views.map_view(example)
    history = next(item for item in top['items'] if item['iri'] == CAT + 'section-history')
    # The section, its two books and each book's chapter.
    assert history['size'] == 5
    inside = views.map_view(example, CAT + 'section-history')
    assert {item['iri'] for item in inside['items']} == {CAT + 'history-01', CAT + 'history-02'}
    assert views.map_view(wide)['outside'][0]['count'] >= 1


def test_a_hierarchy_cycle_does_not_hang_the_index(tmp_path):
    sub = 'http://www.w3.org/2000/01/rdf-schema#subClassOf'
    path = tmp_path / 'cycle.nt'
    path.write_text(f'<http://x.example/a> <{sub}> <http://x.example/b> .\n<http://x.example/b> <{sub}> <http://x.example/a> .\n'
                    f'<http://x.example/c> <{sub}> <http://x.example/a> .\n')
    opened = index.open_source(path, tmp_path / 'cache')
    assert views.term_brief(opened, 'http://x.example/c')['label'] == 'c'
