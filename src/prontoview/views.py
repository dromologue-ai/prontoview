"""What the client asks for, a window at a time: search, the tree, the focus rings and a term's detail.

Every answer is plain JSON data. Source text is returned as text and the client never renders it as markup.
"""
from __future__ import annotations

from collections import defaultdict
import math
import unicodedata
import re

import pyoxigraph as ox

from . import builder, concepts, conform, diagram, notation
from .index import COMMON, DCT, GROUPING, Index, OWL, PROV, PROVENANCE, RDF, RDFS, SH, SKOS, TYPE, address, local_name, namespace_of, node_of

GROUP_LIMIT = 10      # a group larger than this opens into sub-groups
DEPTH_LIMIT = 3       # at most this many levels of sub-groups
PAGE = 200            # the most members one answer lists
LAYERS = ('ontology', 'data')


def _layer(layer) -> str | None:
    """The layer a request asks for, or None for both; anything else is refused."""
    if layer in (None, ''):
        return None
    if layer not in LAYERS:
        raise ValueError('Ask for the ontology layer or the data layer')
    return layer


def _term_rows(index: Index, ids):
    ids = list(ids)
    if not ids:
        return {}
    found = {}
    for start in range(0, len(ids), 900):
        chunk = ids[start:start + 900]
        marks = ','.join('?' * len(chunk))
        for row in index.db.execute(f'SELECT id, iri, label, kind, namespace, children, deprecated FROM terms WHERE id IN ({marks})', chunk):
            found[row[0]] = {'iri': row[1], 'label': row[2], 'kind': row[3], 'namespace': row[4], 'children': row[5],
                             'deprecated': bool(row[6])}
    return found


def term_brief(index: Index, iri: str) -> dict | None:
    row = index.db.execute('SELECT id, iri, label, kind, namespace, children, parents, out_degree, in_degree, definition, deprecated, layer '
                           'FROM terms WHERE iri = ?', (iri,)).fetchone()
    if row is None:
        return None
    return {'iri': row[1], 'label': row[2], 'kind': row[3], 'namespace': row[4], 'children': row[5], 'parents': row[6],
            'out_degree': row[7], 'in_degree': row[8], 'definition': row[9], 'deprecated': bool(row[10]), 'layer': row[11]}


def search(index: Index, text: str, limit: int = 20, kind: str | None = None, namespace: str | None = None, layer: str | None = None) -> dict:
    """Type-ahead over labels, synonyms, local names and definitions, ranked by match quality and then by centrality."""
    words = re.findall(r'\w+', text or '', re.UNICODE)
    limit = max(1, min(int(limit), 100))
    if not words:
        return {'query': text, 'results': []}
    query = ' '.join(f'"{w}"*' for w in words)
    filters, args = '', [query]
    if kind:
        filters += ' AND t.kind = ?'; args.append(kind)
    if namespace:
        filters += ' AND t.namespace = ?'; args.append(namespace)
    if _layer(layer):
        filters += ' AND t.layer = ?'; args.append(layer)
    args.append(limit)
    # bm25 weights: label 10, synonyms 5, local name 4, definition 1. Centrality breaks ties.
    rows = index.db.execute(
        'SELECT t.iri, t.label, t.kind, t.namespace, t.children, t.deprecated, t.layer, '
        'bm25(search, 10.0, 5.0, 4.0, 1.0) - (CASE WHEN lower(t.label) = lower(?) THEN 100 WHEN lower(t.label) LIKE lower(?) THEN 20 ELSE 0 END) '
        '- ln(1 + t.in_degree + t.children) * 0.5 AS score '
        f'FROM search JOIN terms t ON t.id = search.rowid WHERE search MATCH ?{filters} ORDER BY score LIMIT ?',
        [text.strip(), text.strip() + '%', *args]).fetchall()
    return {'query': text, 'results': [{'iri': r[0], 'label': r[1], 'kind': r[2], 'namespace': r[3], 'children': r[4],
                                        'deprecated': bool(r[5]), 'layer': r[6]} for r in rows]}


SECTIONS = ('hierarchy', 'vocabulary', 'links')
CONCEPT_KINDS = (SKOS + 'Concept', SKOS + 'ConceptScheme', SKOS + 'Collection')


def _section(section) -> str:
    """The part of the tree a request asks for (changes 056 and 060): the hierarchy of classes, the vocabulary of concepts,
    or the links; 'classes', the name change 056 gave the hierarchy, is the hierarchy. Anything else is refused."""
    if section in (None, '', 'classes'):
        return 'hierarchy'
    if section not in SECTIONS:
        raise ValueError('Ask for the hierarchy, the vocabulary or the links')
    return section


def _vias(index: Index, section: str) -> tuple[str, list[int]]:
    """The condition on tree.via that keeps one section's edges: the vocabulary's and the links' own, and for the
    hierarchy every other, such as rdfs:subClassOf or a hierarchy a vocabulary declaration names."""
    vocabulary = [i for i in (index.term_id(p) for p in diagram.VOCABULARY_VIA) if i is not None]
    links = [i for i in (index.term_id(p) for p in diagram.LINKS_VIA) if i is not None]
    if section == 'vocabulary':
        return (f'via IN ({_marks(vocabulary)})', vocabulary) if vocabulary else ('0', [])
    if section == 'links':
        return (f'via IN ({_marks(links)})', links) if links else ('0', [])
    other = vocabulary + links
    return (f'via NOT IN ({_marks(other)})', other) if other else ('1', [])


def _ends(index: Index, ids: list[int]) -> dict[int, dict]:
    """The classes each link connects: the classes its rdfs:domain names and those its rdfs:range names, with each one's
    VOWL element (change 056)."""
    found = {i: {'domain': [], 'range': []} for i in ids}
    for name, predicate in (('domain', RDFS + 'domain'), ('range', RDFS + 'range')):
        pid = index.term_id(predicate)
        if pid is None or not ids:
            continue
        for s, iri, label in index.db.execute(f'SELECT e.s, t.iri, t.label FROM edges e JOIN terms t ON t.id = e.o WHERE e.p = ? '
                                              f'AND e.s IN ({_marks(ids)}) ORDER BY t.rank', (pid, *ids)):
            found[s][name].append({'iri': iri, 'label': label})
    marks = notation.elements(index, [m['iri'] for ends in found.values() for side in ends.values() for m in side])
    for ends in found.values():
        for side in ends.values():
            for m in side:
                m['element'] = marks.get(m['iri'])
    return found


def _tree_items(index: Index, rows, section: str, with_parents: bool = False) -> list[dict]:
    """Tree entries, each with its VOWL element, its children and other parents in this section only, and for a link
    the classes it connects (change 056)."""
    marks = notation.elements(index, [r[0] for r in rows])
    links = [r for r in rows if marks.get(r[0]) in notation.PROPERTY_ELEMENTS]
    ends = _ends(index, [index.term_id(r[0]) for r in links]) if links else {}
    via, args = _vias(index, section)
    items = []
    for r in rows:
        tid = index.term_id(r[0])
        below = index.db.execute(f'SELECT count(DISTINCT child) FROM tree WHERE parent = ? AND {via}', (tid, *args)).fetchone()[0]
        item = {'iri': r[0], 'label': r[1], 'kind': r[2], 'children': below, 'element': marks.get(r[0])}
        if with_parents:
            item['other_parents'] = index.db.execute(f'SELECT count(DISTINCT parent) FROM tree WHERE child = ? AND {via}',
                                                     (tid, *args)).fetchone()[0] - 1
        if item['element'] in notation.PROPERTY_ELEMENTS:
            item.update(ends.get(tid, {'domain': [], 'range': []}))
        items.append(item)
    return items


def _tops(index: Index, section: str, layer: str | None) -> tuple[str, list]:
    """The condition that keeps the tops of one section, with its arguments. The hierarchy: each term that is neither a
    link nor a concept with children and no parent in it, then every class in no hierarchy, so every class is shown. The
    vocabulary: each concept, scheme or collection with no broader term in it. The links: each link with no super-link."""
    via, args = _vias(index, section)
    where, layer_args = ('AND t.layer = ? ', [layer]) if _layer(layer) else ('', [])
    no_parent = f'NOT EXISTS (SELECT 1 FROM tree WHERE child = t.id AND {via})'
    has_child = f'EXISTS (SELECT 1 FROM tree WHERE parent = t.id AND {via})'
    links, classes, concepts = list(notation.PROPERTY_TYPES), list(CLASSES), list(CONCEPT_KINDS)
    if section == 'links':
        return f't.kind IN ({_marks(links)}) AND {no_parent} {where}', [*links, *args, *layer_args]
    if section == 'vocabulary':
        return (f't.kind IN ({_marks(concepts)}) AND {no_parent} {where}', [*concepts, *args, *layer_args])
    return (f'(t.kind IS NULL OR t.kind NOT IN ({_marks(links + concepts)})) AND {no_parent} '
            f'AND (t.kind IN ({_marks(classes)}) OR {has_child}) {where}',
            [*links, *concepts, *args, *classes, *args, *layer_args])


def roots(index: Index, offset: int = 0, limit: int = PAGE, layer: str | None = None, section: str | None = None) -> dict:
    """The tops of one section of the tree (changes 056 and 060), in one layer when asked: the largest first, but links
    in label order."""
    section = _section(section)
    where, args = _tops(index, section, layer)
    order = 't.rank' if section == 'links' else 't.size DESC, t.label'
    total = index.db.execute(f'SELECT count(*) FROM terms t WHERE {where}', args).fetchone()[0]
    rows = index.db.execute(f'SELECT t.iri, t.label, t.kind FROM terms t WHERE {where} '
                            f'ORDER BY {order} LIMIT ? OFFSET ?', (*args, min(limit, PAGE), offset)).fetchall()
    return {'total': total, 'offset': offset, 'section': section, 'items': _tree_items(index, rows, section)}


def children(index: Index, iri: str, offset: int = 0, limit: int = PAGE, section: str | None = None) -> dict:
    """One page of a term's children in one section of the tree, in label order, each with its own child count and its
    other parents. With no section, every child, as the focus view of an item of data reads them."""
    tid = index.term_id(iri)
    if tid is None:
        raise KeyError(iri)
    if section is None:
        via, args, part = '1', [], 'hierarchy'
    else:
        part = _section(section)
        via, args = _vias(index, part)
    total = index.db.execute(f'SELECT count(DISTINCT child) FROM tree WHERE parent = ? AND {via}', (tid, *args)).fetchone()[0]
    rows = index.db.execute(f'SELECT DISTINCT t.iri, t.label, t.kind FROM tree JOIN terms t ON t.id = tree.child '
                            f'WHERE tree.parent = ? AND {via} ORDER BY t.label, t.iri LIMIT ? OFFSET ?',
                            (tid, *args, min(limit, PAGE), offset)).fetchall()
    if section is None:
        found = _tree_items(index, rows, 'hierarchy', with_parents=True)
        for item in found:   # every edge counts, as it did before the sections
            t = index.term_id(item['iri'])
            item['children'] = index.db.execute('SELECT count(DISTINCT child) FROM tree WHERE parent = ?', (t,)).fetchone()[0]
            item['other_parents'] = index.db.execute('SELECT count(DISTINCT parent) FROM tree WHERE child = ?', (t,)).fetchone()[0] - 1
        return {'iri': iri, 'total': total, 'offset': offset, 'items': found}
    return {'iri': iri, 'total': total, 'offset': offset, 'section': part, 'items': _tree_items(index, rows, part, with_parents=True)}


NO_CLASS = '-'   # the class filter that asks for the members with no class


def _of_class(index: Index, direction: str, of_class: str | None) -> tuple[str, list]:
    """The condition that keeps a relation's members of one class (change 042), or those with no class."""
    if of_class is None:
        return '', []
    member = 'o' if direction == 'out' else 's'
    type_id = index.term_id(TYPE)
    if of_class == NO_CLASS:
        return (f' AND {member} NOT IN (SELECT s FROM edges WHERE p = ?)', [type_id]) if type_id is not None else ('', [])
    class_id = index.term_id(of_class)
    if class_id is None or type_id is None:
        raise KeyError(of_class)
    return f' AND {member} IN (SELECT s FROM edges WHERE p = ? AND o = ?)', [type_id, class_id]


def _member_rows(index: Index, tid: int, pid: int, direction: str, start: int, count: int, of_class: str | None = None):
    """Members of one relation group in label order, read straight from the edge index; of one class when asked."""
    column, other, rank = ('s', 'o', 'o_rank') if direction == 'out' else ('o', 's', 's_rank')
    where, args = _of_class(index, direction, of_class)
    return index.db.execute(f'SELECT t.iri, t.label, t.namespace FROM (SELECT DISTINCT {rank} AS r FROM edges WHERE {column} = ? AND p = ?{where} '
                            f'ORDER BY {rank} LIMIT ? OFFSET ?) e JOIN terms t ON t.rank = e.r ORDER BY e.r', (tid, pid, *args, count, start)).fetchall()


def _group_size(index: Index, tid: int, pid: int, direction: str, of_class: str | None = None) -> int:
    column, rank = ('s', 'o_rank') if direction == 'out' else ('o', 's_rank')
    where, args = _of_class(index, direction, of_class)
    return index.db.execute(f'SELECT count(DISTINCT {rank}) FROM edges WHERE {column} = ? AND p = ?{where}', (tid, pid, *args)).fetchone()[0]


def _by_class(index: Index, tid: int, pid: int, direction: str, size: int) -> list[dict] | None:
    """A crowded relation's members grouped by their class first, largest first (change 042): one group per class, and
    one for the members with no class. None when the members are all of one class, so grouping would not help."""
    type_id = index.term_id(TYPE)
    if type_id is None:
        return None
    column, member = ('s', 'o') if direction == 'out' else ('o', 's')
    rows = index.db.execute(f'SELECT k.iri, k.label, count(DISTINCT e.{member}) FROM edges e JOIN edges t ON t.s = e.{member} AND t.p = ? '
                            f'JOIN terms k ON k.id = t.o WHERE e.{column} = ? AND e.p = ? GROUP BY t.o ORDER BY count(DISTINCT e.{member}) DESC, k.rank',
                            (type_id, tid, pid)).fetchall()
    typed = index.db.execute(f'SELECT count(DISTINCT e.{member}) FROM edges e JOIN edges t ON t.s = e.{member} AND t.p = ? '
                             f'WHERE e.{column} = ? AND e.p = ?', (type_id, tid, pid)).fetchone()[0]
    groups = [{'label': r[1], 'class': r[0], 'count': r[2], 'open': r[2] > GROUP_LIMIT} for r in rows]
    if size - typed:
        groups.append({'label': 'No class', 'class': NO_CLASS, 'count': size - typed, 'open': size - typed > GROUP_LIMIT})
    return groups if len(groups) > 1 else None


def _ranges(index: Index, tid: int, pid: int, direction: str, start: int, end: int, depth: int, of_class: str | None = None) -> list[dict]:
    """Split a run of members into at most ten groups by label range, each named by its first and last labels."""
    size = end - start
    step = max(GROUP_LIMIT, math.ceil(size / GROUP_LIMIT))
    groups = []
    for first in range(start, end, step):
        last = min(first + step, end) - 1
        first_label = _member_rows(index, tid, pid, direction, first, 1, of_class)[0][1]
        last_label = _member_rows(index, tid, pid, direction, last, 1, of_class)[0][1]
        group = {'label': first_label if first == last else f'{first_label} to {last_label}', 'start': first, 'end': last + 1,
                 'count': last + 1 - first}
        if group['count'] > GROUP_LIMIT:
            group['open'] = True
        groups.append(group)
    return groups


def focus(index: Index, iri: str) -> dict:
    """The focus view: the term at the centre, with parents above, children below, outgoing relations to the right and
    incoming relations to the left. Each relation is one group; a group larger than ten is broken into sub-groups."""
    tid = index.term_id(iri)
    if tid is None:
        raise KeyError(iri)
    centre = term_brief(index, iri)
    parents = index.db.execute('SELECT DISTINCT t.iri, t.label, t.kind FROM tree JOIN terms t ON t.id = tree.parent '
                               'WHERE tree.child = ? ORDER BY t.label LIMIT 50', (tid,)).fetchall()
    tree_predicates = {r[0] for r in index.db.execute('SELECT DISTINCT via FROM tree WHERE parent = ? OR child = ?', (tid, tid))}
    rings = {'out': [], 'in': []}
    for direction, column in (('out', 's'), ('in', 'o')):
        counts = index.db.execute(f'SELECT p, count(*) FROM edges WHERE {column} = ? GROUP BY p ORDER BY count(*) DESC', (tid,)).fetchall()
        predicates = _term_rows(index, [p for p, _ in counts])
        for pid, _ in counts:
            size = _group_size(index, tid, pid, direction)
            group = {'predicate': predicates[pid]['iri'], 'label': predicates[pid]['label'], 'count': size,
                     'hierarchy': pid in tree_predicates}
            if size <= GROUP_LIMIT:
                group['members'] = [{'iri': m[0], 'label': m[1]} for m in _member_rows(index, tid, pid, direction, 0, size)]
            else:
                by_class = _by_class(index, tid, pid, direction, size)
                if by_class:
                    group['classes'] = by_class
                else:
                    group['groups'] = _ranges(index, tid, pid, direction, 0, size, 0)
            rings[direction].append(group)
    literals = []
    for quad in index.store.quads_for_pattern(node_of(iri), None, None, None):
        if isinstance(quad.object, ox.Literal):
            literals.append({'predicate': quad.predicate.value, 'label': local_name(quad.predicate.value),
                             'value': quad.object.value, 'language': quad.object.language,
                             'datatype': quad.object.datatype.value if quad.object.datatype else None})
            if len(literals) >= 200:
                break
    marks = notation.elements(index, [iri, *(p[0] for p in parents)])
    centre['element'] = marks[iri]
    shown = {'focus': centre, 'parents': [{'iri': p[0], 'label': p[1], 'kind': p[2], 'element': marks.get(p[0])} for p in parents],
             'children': children(index, iri, 0, GROUP_LIMIT) if centre['children'] else {'total': 0, 'items': []},
             'out': rings['out'], 'in': rings['in'], 'literals': literals}
    if centre['element'] in notation.PROPERTY_ELEMENTS:
        shown['ends'] = _ends(index, [tid])[tid]
    else:
        shown['links'] = focus_links(index, iri)
    return shown


FOCUS_LINKS = 40   # the most links the picture of a class draws


def focus_links(index: Index, iri: str) -> dict:
    """The links of a term drawn in its picture the VOWL way (change 056): each link out of it and into it, with the class
    at its other end, and each with its VOWL element. A link with no class at the other end has none there."""
    every = _all_links(index, [iri])[iri]
    items = every[:FOCUS_LINKS]
    marks = notation.elements(index, [x for link in items for x in (link['iri'], (link['other'] or {}).get('iri'))])
    for link in items:
        link['element'] = marks.get(link['iri'])
        if link['other']:
            link['other']['element'] = marks.get(link['other']['iri'])
    return {'total': len(every), 'items': items}


def groups(index: Index, iri: str, predicate: str, direction: str, start: int = 0, end: int | None = None, depth: int = 0,
           of_class: str | None = None) -> dict:
    """The sub-groups of one relation group's range, or its members when the range is small enough to show.
    At the third level a range lists its members a page at a time instead of opening further. With a class, only the
    members of that class (or, with NO_CLASS, those with none), as the class groups of a crowded relation open."""
    tid, pid = index.term_id(iri), index.term_id(predicate)
    if tid is None or pid is None or direction not in ('in', 'out'):
        raise KeyError(iri)
    of_class = of_class or None
    size = _group_size(index, tid, pid, direction, of_class)
    end = size if end is None else max(0, min(int(end), size))
    start = max(0, min(int(start), end))
    if end - start <= GROUP_LIMIT or depth >= DEPTH_LIMIT:
        rows = _member_rows(index, tid, pid, direction, start, min(end - start, PAGE), of_class)
        return {'members': [{'iri': m[0], 'label': m[1]} for m in rows], 'count': end - start, 'more': max(0, end - start - PAGE)}
    return {"groups": _ranges(index, tid, pid, direction, start, end, depth, of_class), "count": end - start}


NODE_SHAPE, PROPERTY_SHAPE = SH + 'NodeShape', SH + 'PropertyShape'
RULE_LIMIT = 4_000    # the most statements one answer gives about a term's rules
SHAPE_LIMIT = 500     # the most shapes the overview lists


def _part(node) -> dict:
    if isinstance(node, ox.NamedNode):
        return {'iri': node.value}
    if isinstance(node, ox.Literal):
        return {'value': node.value, 'language': node.language, 'datatype': node.datatype.value if node.datatype else None}
    return {'blank': str(node)}


def rule_statements(stores, shapes: list[str], limit: int = RULE_LIMIT) -> list[dict]:
    """Every statement about each shape and about the nodes its rules are made of: its blank nodes, its lists and the
    named property shapes it points to with sh:property. Other shapes it names (sh:node, sh:class) are left as names.
    The page reads these statements and says each rule in plain words, as it does for a draft of the person's own."""
    out, seen = [], set()
    queue = [ox.NamedNode(s) for s in shapes]
    while queue and len(out) < limit:
        node = queue.pop(0)
        if str(node) in seen:
            continue
        seen.add(str(node))
        for store in stores:
            for quad in store.quads_for_pattern(node, None, None, None):
                out.append({'s': _part(quad.subject), 'p': quad.predicate.value, 'o': _part(quad.object)})
                if isinstance(quad.object, ox.BlankNode) or (quad.predicate.value == SH + 'property' and isinstance(quad.object, ox.NamedNode)):
                    queue.append(quad.object)
                if len(out) >= limit:
                    break
    return out


def rules(index: Index, iri: str, types: list[str], shape_store=None) -> dict:
    """The rules that bear on a term: the term itself when it is a shape; otherwise every shape that targets it (when it
    is a class) or one of its types. Named terms the rules mention come with their labels."""
    stores = [index.store] + ([shape_store] if shape_store is not None else [])
    own = [q for q in index.store.quads_for_pattern(node_of(iri), ox.NamedNode(TYPE), None, None)
           if q.object.value in (NODE_SHAPE, PROPERTY_SHAPE)]
    if own or any(True for _ in index.store.quads_for_pattern(node_of(iri), ox.NamedNode(SH + 'property'), None, None)):
        shapes = [iri]
    else:
        ids = [t for t in (index.term_id(x) for x in [iri, *types]) if t is not None]
        marks = ','.join('?' * len(ids))
        shapes = sorted({r[0] for r in index.db.execute(
            f'SELECT t.iri FROM shapes JOIN terms t ON t.id = shapes.shape WHERE shapes.target IN ({marks})', ids)}) if ids else []
    statements = rule_statements(stores, shapes)
    named = {part['iri'] for st in statements for part in (st['s'], st['o']) if 'iri' in part}
    named |= {st['p'] for st in statements}
    labels = {}
    for chunk in [sorted(named)[i:i + 900] for i in range(0, len(named), 900)]:
        marks = ','.join('?' * len(chunk))
        labels.update(dict(index.db.execute(f'SELECT iri, label FROM terms WHERE iri IN ({marks}) AND has_label = 1', chunk)))
    return {'shapes': shapes, 'statements': statements, 'labels': labels, 'complete': len(statements) < RULE_LIMIT}


def shape_list(index: Index, limit: int = SHAPE_LIMIT) -> dict:
    """The shapes a source declares, in label order, each with the classes it targets: the Rules view's index."""
    type_id, node_id = index.term_id(TYPE), index.term_id(NODE_SHAPE)
    if type_id is None or node_id is None:
        return {'total': 0, 'items': []}
    total = index.db.execute('SELECT count(DISTINCT s) FROM edges WHERE p = ? AND o = ?', (type_id, node_id)).fetchone()[0]
    rows = index.db.execute('SELECT DISTINCT t.id, t.iri, t.label FROM edges e JOIN terms t ON t.id = e.s WHERE e.p = ? AND e.o = ? '
                            'ORDER BY t.rank LIMIT ?', (type_id, node_id, limit)).fetchall()
    targets = defaultdict(list)
    ids = [r[0] for r in rows]
    for start in range(0, len(ids), 900):
        chunk = ids[start:start + 900]
        marks = ','.join('?' * len(chunk))
        for shape, target_iri, target_label in index.db.execute(
                f'SELECT shapes.shape, t.iri, t.label FROM shapes JOIN terms t ON t.id = shapes.target WHERE shapes.shape IN ({marks}) '
                'ORDER BY t.rank', chunk):
            targets[shape].append({'iri': target_iri, 'label': target_label})
    return {'total': total, 'items': [{'iri': r[1], 'label': r[2], 'targets': targets[r[0]]} for r in rows]}


def _listed(index: Index, head) -> list[dict]:
    """The members of an RDF list, each as an address with its label or as a value; none when it is not a list."""
    out, seen, first, rest = [], set(), ox.NamedNode(RDF + 'first'), ox.NamedNode(RDF + 'rest')
    while isinstance(head, ox.BlankNode) and head not in seen and len(out) < 100:
        seen.add(head)
        member = next((q.object for q in index.store.quads_for_pattern(head, first, None, None)), None)
        if member is None:
            break
        if isinstance(member, ox.Literal):
            out.append(_part(member))
        else:
            row = index.db.execute('SELECT label FROM terms WHERE iri = ?', (address(member),)).fetchone()
            out.append({'iri': address(member), 'label': row[0] if row else local_name(address(member))})
        head = next((q.object for q in index.store.quads_for_pattern(head, rest, None, None)), None)
    return out


def detail(index: Index, iri: str, vocabulary=None, shape_store=None) -> dict:
    """The detail panel: labels, definition, every statement about the term, its shapes and its provenance."""
    brief = term_brief(index, iri)
    if brief is None:
        raise KeyError(iri)
    tid = index.term_id(iri)
    statements, provenance = [], []
    declared = set(index.info.get('roles', {}).get('provenance', []))
    for quad in index.store.quads_for_pattern(node_of(iri), None, None, None):
        predicate, obj = quad.predicate.value, quad.object
        entry = {'predicate': predicate, 'predicate_label': local_name(predicate)}
        if isinstance(obj, ox.Literal):
            entry.update(value=obj.value, language=obj.language, datatype=obj.datatype.value if obj.datatype else None)
        elif isinstance(obj, ox.NamedNode):
            entry.update(iri=obj.value)
        elif index.term_id(str(obj)) is not None:
            entry.update(iri=str(obj))              # a thing with no name that is a term of its own
        else:
            entry.update(blank=str(obj))
            listed = _listed(index, obj)
            if listed:
                entry['list'] = listed
        if not isinstance(quad.graph_name, ox.DefaultGraph):
            entry['graph'] = address(quad.graph_name)
        statements.append(entry)
        if predicate.startswith(PROVENANCE[0]) or predicate in PROVENANCE or predicate in declared:
            provenance.append(entry)
    named = _term_rows(index, [index.term_id(s['iri']) for s in statements if 'iri' in s])
    by_iri = {v['iri']: v['label'] for v in named.values()}
    for s in statements:
        if 'iri' in s:
            s['label'] = by_iri.get(s['iri'], local_name(s['iri']))
    statements.sort(key=lambda s: (s['predicate'] != TYPE, s['predicate'], s.get('value') or s.get('label') or ''))
    kinds = [s['iri'] for s in statements if s['predicate'] == TYPE and 'iri' in s]
    type_ids = [index.term_id(k) for k in kinds]
    shape_rows = []
    for type_id in (t for t in type_ids if t is not None):
        shape_rows += [r[0] for r in index.db.execute('SELECT t.iri FROM shapes JOIN terms t ON t.id = shapes.shape WHERE shapes.target = ?', (type_id,))]
    result = dict(brief, statements=statements, types=kinds, shapes=sorted(set(shape_rows)), provenance=provenance,
                  rules=rules(index, iri, kinds, shape_store))
    archetype = builder.archetype_of(index.store, iri)
    if archetype:
        result['archetype'] = archetype
    if brief['layer'] == 'data':
        result['conformance'] = conform.check(index, iri, shape_store)
        named_types = _term_rows(index, [t for t in type_ids if t is not None])
        result['classes'] = [{'iri': v['iri'], 'label': v['label']} for v in named_types.values()]
    if vocabulary is not None and namespace_of(iri) != vocabulary.namespace and any(k.startswith(vocabulary.namespace) for k in kinds):
        result['authored_record'] = True
    place = taxonomy_place(index, iri)
    if place['concepts'] or place['classes']['total']:
        result['taxonomy'] = place
    return result


def type_counts(index: Index, limit: int | None = None) -> list[dict]:
    """How many terms carry each type, the commonest first."""
    type_id = index.term_id(TYPE)
    if type_id is None:
        return []
    rows = index.db.execute('SELECT k.iri, k.label, count(DISTINCT e.s) FROM edges e JOIN terms k ON k.id = e.o WHERE e.p = ? '
                            'GROUP BY e.o ORDER BY count(DISTINCT e.s) DESC, k.iri' + (' LIMIT ?' if limit else ''),
                            (type_id, limit) if limit else (type_id,)).fetchall()
    return [{'iri': r[0], 'label': r[1], 'count': r[2]} for r in rows]


def overview(index: Index) -> dict:
    info = index.info
    kinds = type_counts(index, 30)
    layers = info.get('layers') or {'ontology': info['subjects'], 'data': 0}
    return {'triples': info['triples'], 'terms': info['terms'], 'subjects': info['subjects'], 'files': info['files'],
            'namespaces': info['namespaces'], 'kinds': kinds, 'roots': roots(index, 0, 20), 'header': about(index)['header'],
            'shapes': shape_list(index), 'layers': layers, 'ontology_files': info.get('ontology_files', []),
            'data': mapping(index) if layers['data'] else None, 'areas': concepts.areas(index)}


# Vocabularies every ontology may use without defining them: they are not missing from the person's ontology.


def mapping(index: Index, limit: int = 200) -> dict:
    """How the data lies on the ontology: each class the data's items belong to, with how many items and whether the
    ontology defines the class; and the properties the data uses that the ontology does not define. A class or property
    is defined when the ontology layer holds statements about it. Read from what the index worked out when it was built."""
    info = index.info
    rows = _term_rows(index, [c for c, _ in info.get('data_classes', [])] + list(info.get('data_properties', [])))
    out = dict(index.db.execute(f"SELECT id, out_degree FROM terms WHERE id IN ({','.join('?' * len(rows))})", list(rows)).fetchall()) if rows else {}
    classes = [{'iri': rows[c]['iri'], 'label': rows[c]['label'], 'count': n,
                'defined': bool(out.get(c)) or any(rows[c]['iri'].startswith(x) for x in COMMON)}
               for c, n in info.get('data_classes', [])[:limit] if c in rows]
    undefined = sorted(({'iri': rows[p]['iri'], 'label': rows[p]['label']} for p in info.get('data_properties', []) if p in rows and not out.get(p)),
                       key=lambda r: r['iri'])
    return {'items': info.get('layers', {}).get('data', 0), 'classes': classes, 'untyped': info.get('untyped', 0),
            'undefined_classes': [c for c in classes if not c['defined']], 'undefined_properties': undefined[:limit]}


MAP_LIMIT = 50_000


def map_view(index: Index, iri: str | None = None, limit: int = 2_000, layer: str | None = None, perspective: str | None = None) -> dict:
    """One level of the map of one perspective (change 060). The hierarchy and the vocabulary: the clusters inside a term
    (or the tops of the perspective), each sized by how many terms lie under it; terms outside any hierarchy are counted
    by namespace, so nothing is left out. The links: each class a link starts from, sized by how many links start there.
    The concepts: the schemes, or the concepts under one, sized by the concepts beneath (see concepts.py).
    The rules: each class the shapes target, sized by how many property rules it has. With no perspective, every
    hierarchy edge counts, as for the data layer."""
    limit = max(1, min(int(limit), MAP_LIMIT))
    if perspective == 'concepts':
        return concepts.map_level(index, iri, limit)
    if perspective in ('links', 'rules'):
        return _flat_map(index, perspective, limit)
    section = 'hierarchy' if perspective is None else _section(diagram.perspective_of(perspective))
    via, args = _vias(index, section) if perspective is not None else ('1', [])
    if iri:
        tid = index.term_id(iri)
        if tid is None:
            raise KeyError(iri)
        rows = index.db.execute(f'SELECT DISTINCT t.iri, t.label, t.size, t.kind, t.id FROM tree JOIN terms t ON t.id = tree.child '
                                f'WHERE tree.parent = ? AND {via} ORDER BY t.size DESC, t.rank LIMIT ?', (tid, *args, limit)).fetchall()
        total = index.db.execute(f'SELECT count(DISTINCT child) FROM tree WHERE parent = ? AND {via}', (tid, *args)).fetchone()[0]
        outside = []
        centre = term_brief(index, iri)
    elif perspective is None:
        where, largs = ('AND layer = ?', [layer]) if _layer(layer) else ('', [])
        rows = index.db.execute(f'SELECT iri, label, size, kind, id FROM terms WHERE children > 0 AND parents = 0 {where} '
                                'ORDER BY size DESC, rank LIMIT ?', (*largs, limit)).fetchall()
        total = index.db.execute(f'SELECT count(*) FROM terms WHERE children > 0 AND parents = 0 {where}', largs).fetchone()[0]
        outside = [{'namespace': r[0], 'count': r[1]} for r in index.db.execute(
            f'SELECT namespace, count(*) FROM terms WHERE children = 0 AND parents = 0 AND out_degree > 0 {where} GROUP BY namespace '
            'ORDER BY count(*) DESC LIMIT 20', largs)]
        centre = None
    else:
        where, targs = _tops(index, section, layer)
        has_child = f'EXISTS (SELECT 1 FROM tree WHERE parent = t.id AND {via})'
        rows = index.db.execute(f'SELECT t.iri, t.label, t.size, t.kind, t.id FROM terms t WHERE {where} AND {has_child} '
                                'ORDER BY t.size DESC, t.rank LIMIT ?', (*targs, *args, limit)).fetchall()
        total = index.db.execute(f'SELECT count(*) FROM terms t WHERE {where} AND {has_child}', (*targs, *args)).fetchone()[0]
        lone = index.db.execute(f'SELECT count(*) FROM terms t WHERE {where} AND NOT {has_child}', (*targs, *args)).fetchone()[0]
        outside = [{'namespace': 'in no hierarchy' if section == 'hierarchy' else 'in no broader term', 'count': lone}] if lone else []
        centre = None
    items = []
    for r in rows:
        below = index.db.execute(f'SELECT count(DISTINCT child) FROM tree WHERE parent = ? AND {via}', (r[4], *args)).fetchone()[0]
        # A perspective's tile is sized by the distinct terms under it in that perspective alone; with none, by the whole tree.
        size = r[2] if perspective is None else 1 + index.db.execute(
            f'WITH RECURSIVE below(id) AS (SELECT child FROM tree WHERE parent = ? AND {via} '
            f'UNION SELECT tree.child FROM tree JOIN below ON tree.parent = below.id WHERE {via}) SELECT count(*) FROM below WHERE id != ?',
            (r[4], *args, *args, r[4])).fetchone()[0]
        items.append({'iri': r[0], 'label': r[1], 'size': size, 'children': below, 'kind': r[3]})
    return {'centre': centre, 'total': total, 'shown': len(rows), 'outside': outside, 'perspective': perspective, 'items': items}


def _flat_map(index: Index, perspective: str, limit: int) -> dict:
    """The links or the rules as one level of tiles, one for each class, sized by its links or its property rules."""
    if perspective == 'links':
        domain = index.term_id(RDFS + 'domain')
        rows = index.db.execute('SELECT t.iri, t.label, count(DISTINCT e.s), t.kind FROM edges e JOIN terms t ON t.id = e.o '
                                'WHERE e.p = ? GROUP BY e.o ORDER BY count(DISTINCT e.s) DESC, t.rank', (domain if domain is not None else -1,)).fetchall()
        attach = _ids(index, RDFS + 'domain')
        links = list(notation.PROPERTY_TYPES)
        loose = index.db.execute(f"SELECT count(*) FROM terms WHERE layer = 'ontology' AND kind IN ({_marks(links)})"
                                 + (f' AND NOT EXISTS (SELECT 1 FROM edges e WHERE e.s = terms.id AND e.p IN ({_marks(attach)}))' if attach else ''),
                                 (*links, *attach)).fetchone()[0]
        outside = [{'namespace': 'links from no named class', 'count': loose}] if loose else []
    else:
        # Property rules are blank nodes, which the index does not hold, so they are counted in the store.
        counts: dict[str, int] = {}
        for quad in index.store.quads_for_pattern(None, ox.NamedNode(SH + 'targetClass'), None, None):
            if isinstance(quad.object, ox.NamedNode):
                rules = sum(1 for _ in index.store.quads_for_pattern(quad.subject, ox.NamedNode(SH + 'property'), None, None))
                counts[quad.object.value] = counts.get(quad.object.value, 0) + rules
        briefs = {iri: term_brief(index, iri) for iri in counts}
        rows = sorted(((iri, (briefs[iri] or {}).get('label') or local_name(iri), n, (briefs[iri] or {}).get('kind')) for iri, n in counts.items()),
                      key=lambda r: (-r[2], r[1].lower()))
        outside = []
    shown = rows[:limit]
    return {'centre': None, 'total': len(rows), 'shown': len(shown), 'outside': outside, 'perspective': perspective,
            'items': [{'iri': r[0], 'label': r[1], 'size': max(1, r[2]), 'children': 0, 'kind': r[3]} for r in shown]}


CONCEPT = 'http://www.w3.org/2004/02/skos/core#Concept'
SKOS_BROADER, SKOS_NARROWER = 'http://www.w3.org/2004/02/skos/core#broader', 'http://www.w3.org/2004/02/skos/core#narrower'
SCHEME = 'http://www.w3.org/2004/02/skos/core#ConceptScheme'
DATASET = 'http://rdfs.org/ns/void#Dataset'
CLASSES = ('http://www.w3.org/2002/07/owl#Class', 'http://www.w3.org/2000/01/rdf-schema#Class')
ONTOLOGY = 'http://www.w3.org/2002/07/owl#Ontology'


def dataset(index: Index):
    """The one dataset a graph says it is, as (label, whether it has one, description, address); None where it says none or several."""
    told = index.db.execute('SELECT label, has_label, definition, iri FROM terms WHERE kind = ? AND substr(iri, 1, 2) <> ? LIMIT 2', (DATASET, '_:')).fetchall()
    return told[0] if len(told) == 1 else None


def about(index: Index) -> dict:
    """What a source is, read from the source itself: its title and description from its header (the owl:Ontology or
    skos:ConceptScheme it declares) and its kind. A source of SKOS concepts or a concept scheme that declares no class is
    a vocabulary, shown first as a table of terms; anything else is an ontology, shown first as a picture. A host or
    the command line may say otherwise for a source (Session's `about`). A vocabulary with at least two broader or
    narrower links, covering at least half its concepts, is a taxonomy."""
    counts = dict(index.db.execute('SELECT kind, count(*) FROM terms WHERE kind IN (?, ?, ?, ?, ?) GROUP BY kind',
                                   (CONCEPT, SCHEME, ONTOLOGY, *CLASSES)).fetchall())
    classes = sum(counts.get(c, 0) for c in CLASSES)
    concepts = counts.get(CONCEPT, 0)
    vocabulary = classes == 0 and (concepts > 0 or counts.get(SCHEME, 0) > 0)
    # A vocabulary whose terms are mostly arranged from broad to narrow is a taxonomy, shown first as the picture of its tree.
    skos = [t for t in (index.term_id(SKOS_BROADER), index.term_id(SKOS_NARROWER)) if t is not None]
    links = index.db.execute(f'SELECT count(*) FROM tree WHERE via IN ({",".join("?" * len(skos))})', skos).fetchone()[0] if skos and vocabulary else 0
    header = index.db.execute('SELECT label, has_label, definition, iri FROM terms WHERE kind IN (?, ?) ORDER BY kind = ? DESC, rank LIMIT 1',
                              (ONTOLOGY, SCHEME, ONTOLOGY)).fetchone()
    layers = index.info.get('layers') or {}
    kind = ('taxonomy' if links >= 2 and links * 2 >= concepts else 'vocabulary') if vocabulary else 'ontology'
    own = index.db.execute("SELECT count(*) FROM terms WHERE layer = 'ontology' AND out_degree > 0 AND kind IS NOT ? AND kind IS NOT ?",
                           (ONTOLOGY, SCHEME)).fetchone()[0] if layers.get('data') else 1
    if layers.get('data') and (index.info.get('ontology_files') or not own):
        kind = 'data'   # items that instantiate an ontology, mapped onto it or with no ontology of their own
        # A graph that describes itself as one dataset is named by that (spec 017 GF-13), and not by the header of the ontology it is read against.
        if header is None or index.info.get('ontology_files'):
            header = dataset(index) or header
    return {'kind': kind,
            'title': header[0] if header and header[1] else None, 'description': header[2] if header else None,
            'header': header[3] if header else None}


def _words_query(text: str) -> str:
    """What a person types as a full-text query: every word, each matched from its start."""
    return ' '.join(f'"{w}"*' for w in re.findall(r'\w+', text or '', re.UNICODE))


def table(index: Index, text: str = '', offset: int = 0, limit: int = 50, layer: str | None = None, of_class: str | None = None) -> dict:
    """Every named term a page at a time, in label order, with its definition and synonyms: the vocabulary table. With
    words, only the terms they match, still in label order. Terms that only appear as values are left out. In one layer
    when asked, and only the items of one class (directly) when one is named: the data table."""
    limit, offset = max(1, min(int(limit), PAGE)), max(0, int(offset))
    query = _words_query(text)
    where, args = 'WHERE t.out_degree > 0 AND t.kind IS NOT ? AND t.kind IS NOT ?', [ONTOLOGY, SCHEME]
    if _layer(layer):
        where += ' AND t.layer = ?'; args.append(layer)
    if of_class:
        # The concepts or the classes of an ontology (change 052): owl:Class and rdfs:Class are both classes, and a
        # source with none of a kind has none to list rather than an unknown class.
        kinds = CLASSES if of_class in CLASSES else (of_class,)
        type_id, class_ids = index.term_id(TYPE), _ids(index, *kinds)
        if not class_ids and of_class not in (*CLASSES, CONCEPT):
            raise KeyError(of_class)
        where += f' AND t.id IN (SELECT s FROM edges WHERE p = ? AND o IN ({_marks(class_ids) or "NULL"}))'
        args += [type_id if type_id is not None else -1, *class_ids]
    source = 'terms t'
    if query:
        source = 'search JOIN terms t ON t.id = search.rowid'
        where += ' AND search MATCH ?'
        args.append(query)
    total = index.db.execute(f'SELECT count(*) FROM {source} {where}', args).fetchone()[0]
    rows = index.db.execute(f'SELECT t.iri, t.label, t.kind, t.definition, t.synonyms, t.deprecated, t.layer, k.label FROM {source} '
                            f'LEFT JOIN terms k ON k.iri = t.kind {where} '
                            'ORDER BY t.rank LIMIT ? OFFSET ?', [*args, limit, offset]).fetchall()
    return {'query': text, 'total': total, 'offset': offset,
            'rows': [{'iri': r[0], 'label': r[1], 'kind': r[2], 'definition': r[3],
                      'synonyms': [s for s in (r[4] or '').split('\n') if s], 'deprecated': bool(r[5]), 'layer': r[6],
                      'kind_label': r[7]} for r in rows]}


# The taxonomy (change 049): every source is shown as a taxonomy of its terms, its concepts and its classes. A source that
# declares SKOS concepts is read as it says: its concept schemes, their concepts from broad to narrow, and the classes
# that fall into each concept, by the builder kit's arc:inGroup or by dcterms:subject (Skill-O 1.1), directly or through
# a superclass. A source that declares
# no concept has a taxonomy inferred for it: its distinct classes and concepts, one for each set of labels that read the
# same, each placed under the broader term of its first use. A link (a property) is never a term of the taxonomy
# (change 051): it is shown with the classes it connects, out of the class its rdfs:domain names and into the class its
# rdfs:range names, so a class "BookingLine" and a link "booking line" stay apart. A link that names no class it connects
# is listed on its own, so the person can see it has nothing to belong to.
TAXONOMY_PAGE = 200
MEMBERS_SHOWN = 50
SUBCLASS = RDFS + 'subClassOf'
NOT_TERMS = (ONTOLOGY, SCHEME, NODE_SHAPE, PROPERTY_SHAPE, OWL + 'Restriction')
# Which use of a term names it in the inferred taxonomy: a class before a concept, a concept before a property.
USE_ORDER = (*CLASSES, CONCEPT)
LINKS = (OWL + 'ObjectProperty', OWL + 'DatatypeProperty', RDF + 'Property')
NOT_TERMS = NOT_TERMS + LINKS + (OWL + 'AnnotationProperty',)
LINKS_SHOWN = 20


def link_order(link: dict) -> tuple:
    """Links out of a class before links into it, then by the link's label and the other class's, ignoring case."""
    return (link['direction'] != 'out', link['label'].lower(), ((link['other'] or {}).get('label') or '').lower())


def links_of(index: Index, iris: list[str]) -> dict[str, list[dict]]:
    """The first links each term connects, as _all_links finds them."""
    return {i: v[:LINKS_SHOWN] for i, v in _all_links(index, iris).items()}


def _all_links(index: Index, iris: list[str]) -> dict[str, list[dict]]:
    """The links each term connects: out of it, where a link's rdfs:domain names it, to the class its rdfs:range names;
    and into it, where a link's rdfs:range names it, from the class its rdfs:domain names."""
    out: dict[str, list[dict]] = {i: [] for i in iris}
    domain, range_ = index.term_id(RDFS + 'domain'), index.term_id(RDFS + 'range')
    ids = {t: i for i, t in ((i, index.term_id(i)) for i in iris) if t is not None}
    if not ids or (domain is None and range_ is None):
        return out
    for here, there, direction in ((domain, range_, 'out'), (range_, domain, 'in')):
        if here is None:
            continue
        rows = index.db.execute(
            f'SELECT a.o, p.iri, p.label, o.iri, o.label FROM edges a JOIN terms p ON p.id = a.s '
            f'LEFT JOIN edges b ON b.s = a.s AND b.p = ? LEFT JOIN terms o ON o.id = b.o '
            f'WHERE a.p = ? AND a.o IN ({_marks(ids)})', (there if there is not None else -1, here, *ids)).fetchall()
        for tid, piri, plabel, oiri, olabel in rows:
            out[ids[tid]].append({'iri': piri, 'label': plabel, 'direction': direction,
                                  'other': {'iri': oiri, 'label': olabel} if oiri else None})
    return {i: sorted(v, key=link_order) for i, v in out.items()}


def _with_links(index: Index, members: list[dict]) -> list[dict]:
    found = links_of(index, [m['iri'] for m in members])
    meant = dict(index.db.execute(f'SELECT iri, definition FROM terms WHERE iri IN ({_marks(members)})', [m['iri'] for m in members]).fetchall())
    return [{**m, 'definition': meant.get(m['iri']), 'links': found.get(m['iri'], [])} for m in members]


def loose_links(index: Index, limit: int = MEMBERS_SHOWN) -> dict:
    """The links of the ontology layer that name no class they connect: neither an rdfs:domain nor an rdfs:range."""
    attach = _ids(index, RDFS + 'domain', RDFS + 'range')
    where = (f"layer = 'ontology' AND out_degree > 0 AND kind IN ({_marks(LINKS)})"
             + (f' AND NOT EXISTS (SELECT 1 FROM edges e WHERE e.s = terms.id AND e.p IN ({_marks(attach)}))' if attach else ''))
    args = (*LINKS, *attach)
    total = index.db.execute(f'SELECT count(*) FROM terms WHERE {where}', args).fetchone()[0]
    items = [{'iri': r[0], 'label': r[1]} for r in index.db.execute(
        f'SELECT iri, label FROM terms WHERE {where} ORDER BY rank LIMIT ?', (*args, limit))]
    return {'total': total, 'items': items}


def _ids(index: Index, *iris: str) -> list[int]:
    return [t for t in (index.term_id(i) for i in iris) if t is not None]


def _marks(values) -> str:
    return ','.join('?' * len(values))


def _of_type(index: Index, types: tuple[str, ...]) -> str | None:
    """A sub-query for the named terms of the given types, or None when the source uses none of them."""
    type_id, wanted = index.term_id(TYPE), _ids(index, *types)
    if type_id is None or not wanted:
        return None
    return (f'SELECT DISTINCT e.s FROM edges e JOIN terms x ON x.id = e.s WHERE e.p = {int(type_id)} '
            f'AND e.o IN ({",".join(str(int(w)) for w in wanted)}) AND x.out_degree > 0')


def _grouped(index: Index, start: str = '') -> tuple[str, list]:
    """A recursive query for the classes that fall into a concept, directly or through a superclass; from one concept
    when `start` names it. Empty when the source names no grouping."""
    group, sub = _ids(index, *GROUPING), index.term_id(SUBCLASS)
    if not group:
        return '', []
    first, args = (f'SELECT child FROM tree WHERE via IN ({_marks(group)})', group) if not start else \
        (f'SELECT child FROM tree WHERE via IN ({_marks(group)}) AND parent = ?', [*group, index.term_id(start)])
    return (f'WITH RECURSIVE grouped(id) AS ({first} UNION SELECT tree.child FROM tree JOIN grouped ON tree.parent = grouped.id '
            'WHERE tree.via = ?) ', args + [sub if sub is not None else -1])


def taxonomy_place(index: Index, iri: str) -> dict:
    """Where one term sits in the taxonomy: the concepts it falls into, each with the class that names it when that is a
    superclass, and, for a concept, the classes that fall into it."""
    tid, group, sub = index.term_id(iri), _ids(index, *GROUPING), index.term_id(SUBCLASS)
    if tid is None:
        raise KeyError(iri)
    place = {'concepts': [], 'classes': {'total': 0, 'items': []}}
    if not group:
        return place
    rows = index.db.execute(
        'WITH RECURSIVE up(id) AS (SELECT ? UNION SELECT tree.parent FROM tree JOIN up ON tree.child = up.id WHERE tree.via = ?) '
        'SELECT DISTINCT c.iri, c.label, m.iri, m.label FROM tree JOIN up ON tree.child = up.id JOIN terms c ON c.id = tree.parent '
        f'JOIN terms m ON m.id = tree.child WHERE tree.via IN ({_marks(group)}) ORDER BY c.rank LIMIT ?',
        (tid, sub if sub is not None else -1, *group, MEMBERS_SHOWN)).fetchall()
    place['concepts'] = [{'iri': r[0], 'label': r[1], 'through': None if r[2] == iri else {'iri': r[2], 'label': r[3]}} for r in rows]
    query, args = _grouped(index, iri)
    place['classes']['total'] = index.db.execute(query + 'SELECT count(*) FROM grouped', args).fetchone()[0]
    place['classes']['items'] = [{'iri': r[0], 'label': r[1]} for r in index.db.execute(
        f'SELECT DISTINCT t.iri, t.label, t.rank FROM tree JOIN terms t ON t.id = tree.child WHERE tree.via IN ({_marks(group)}) '
        'AND tree.parent = ? ORDER BY t.rank LIMIT ?', (*group, tid, MEMBERS_SHOWN))]
    return place


def initial(text: str) -> str:
    """The letter a label is filed under in the taxonomy's index: its first letter without accents, in capitals, or #."""
    first = unicodedata.normalize('NFKD', (text or '').strip())[:1].upper()[:1]
    return first if first.isalpha() else '#'


def _words(text: str) -> list[str]:
    return re.findall(r'\w+', (text or '').casefold())


def _kept(label: str, letter: str | None, words: list[str]) -> bool:
    folded = (label or '').casefold()
    return (not letter or initial(label) == letter) and all(w in folded for w in words)


def _letters(labels) -> list[dict]:
    counted: dict[str, int] = defaultdict(int)
    for label in labels:
        counted[initial(label)] += 1
    return [{'letter': k, 'count': counted[k]} for k in sorted(counted, key=lambda k: (k == '#', k))]


def taxonomy(index: Index, offset: int = 0, limit: int = TAXONOMY_PAGE, letter: str | None = None, q: str = '') -> dict:
    """The taxonomy of a source, a page at a time: what it declares when it declares concepts, and otherwise the
    taxonomy inferred from its distinct terms. Classes that fall into no concept are listed either way. A large taxonomy
    is browsed by letter (change 052): `letters` counts the concepts or terms filed under each initial, and a letter, or
    words, keep only the concepts, terms and lone classes whose labels begin with it or hold them all."""
    limit, offset = max(1, min(int(limit), TAXONOMY_PAGE)), max(0, int(offset))
    letter = (letter or '').strip().upper()[:1] or None
    words = _words(q)
    db = index.db
    concepts_q, classes_q, schemes_q = _of_type(index, (CONCEPT,)), _of_type(index, CLASSES), _of_type(index, (SCHEME,))
    count = lambda q: db.execute(f'SELECT count(*) FROM ({q})').fetchone()[0] if q else 0
    grouped_q, grouped_args = _grouped(index)
    counts = {'schemes': count(schemes_q), 'concepts': count(concepts_q), 'classes': count(classes_q), 'grouped': 0}
    ungrouped = {'total': 0, 'items': []}
    if classes_q:
        if grouped_q:
            counts['grouped'] = db.execute(grouped_q + f'SELECT count(*) FROM grouped WHERE id IN ({classes_q})', grouped_args).fetchone()[0]
        sub = index.term_id(SUBCLASS)
        # The topmost classes in no concept: their subclasses follow them in the hierarchy.
        lone = (f'SELECT c.s FROM ({classes_q}) c WHERE c.s NOT IN (SELECT id FROM grouped) '
                f'AND NOT EXISTS (SELECT 1 FROM tree WHERE tree.child = c.s AND tree.via = ? AND tree.parent IN ({classes_q}) '
                'AND tree.parent NOT IN (SELECT id FROM grouped))')
        prefix, args = (grouped_q, grouped_args) if grouped_q else ('WITH grouped(id) AS (SELECT NULL WHERE 0) ', [])
        args = args + [sub if sub is not None else -1]
        if letter or words:
            found = [{'iri': r[0], 'label': r[1]} for r in db.execute(
                prefix + f'SELECT t.iri, t.label FROM terms t WHERE t.id IN ({lone}) ORDER BY t.rank', args) if _kept(r[1], letter, words)]
            ungrouped['total'], page = len(found), found[offset:offset + limit]
        else:
            ungrouped['total'] = db.execute(prefix + f'SELECT count(*) FROM ({lone})', args).fetchone()[0]
            page = [{'iri': r[0], 'label': r[1]} for r in db.execute(
                prefix + f'SELECT t.iri, t.label FROM terms t WHERE t.id IN ({lone}) ORDER BY t.rank LIMIT ? OFFSET ?', args + [limit, offset])]
        ungrouped['items'] = _with_links(index, page)
    counts['ungrouped'] = counts['classes'] - counts['grouped']
    result = {'declared': counts['concepts'] > 0, 'counts': counts, 'offset': offset, 'ungrouped': ungrouped,
              'loose_links': loose_links(index)}
    result.update(letter=letter, q=q or '')
    if result['declared']:
        result['concepts'] = _concept_page(index, concepts_q, offset, limit, letter, words, result)
    else:
        result['terms'] = inferred_terms(index, offset, limit, letter, words, result)
    return result


def _concept_page(index: Index, concepts_q: str, offset: int, limit: int, letter: str | None = None, words=(),
                  told: dict | None = None) -> dict:
    db = index.db
    every = db.execute(f'SELECT id, iri, label, definition, synonyms FROM terms WHERE id IN ({concepts_q}) ORDER BY rank').fetchall()
    if told is not None:
        told['letters'] = _letters(r[2] for r in every)
    kept = [r for r in every if _kept(r[2], letter, words)]
    total, rows = len(kept), kept[offset:offset + limit]
    schemes = _ids(index, SKOS + 'inScheme', SKOS + 'topConceptOf')
    broader = _ids(index, SKOS + 'broader', SKOS + 'narrower')
    items = []
    for tid, iri, label, definition, synonyms in rows:
        in_scheme = db.execute(f'SELECT DISTINCT t.iri, t.label FROM edges e JOIN terms t ON t.id = e.o WHERE e.s = ? AND e.p IN ({_marks(schemes)}) '
                               'ORDER BY t.rank LIMIT 5', (tid, *schemes)).fetchall() if schemes else []
        above = db.execute(f'SELECT DISTINCT t.iri, t.label FROM tree JOIN terms t ON t.id = tree.parent WHERE tree.child = ? '
                           f'AND tree.via IN ({_marks(broader)}) ORDER BY t.rank LIMIT 5', (tid, *broader)).fetchall() if broader else []
        place = taxonomy_place(index, iri)
        items.append({'iri': iri, 'label': label, 'definition': definition,
                      'synonyms': [x for x in (synonyms or '').split('\n') if x],
                      'schemes': [{'iri': r[0], 'label': r[1]} for r in in_scheme],
                      'broader': [{'iri': r[0], 'label': r[1]} for r in above],
                      'classes': {**place['classes'], 'items': _with_links(index, place['classes']['items'])}})
    return {'total': total, 'offset': offset, 'items': items}


def inferred_terms(index: Index, offset: int = 0, limit: int = TAXONOMY_PAGE, letter: str | None = None, words=(),
                   told: dict | None = None) -> dict:
    """The distinct terms of a source's ontology layer, in label order: one for each set of labels that read the same,
    named by its first use (a class before a concept), with that use's definition, synonyms and links, and the broader
    term it sits under. A link is never a term: it is listed with the terms it connects. These are what a person
    describes and gives synonyms to when a source has no taxonomy."""
    db = index.db
    excluded = list(NOT_TERMS)
    where = f"layer = 'ontology' AND out_degree > 0 AND (kind IS NULL OR kind NOT IN ({_marks(excluded)}))"
    every = [r[0] for r in db.execute(f'SELECT term_key FROM terms WHERE {where} GROUP BY term_key ORDER BY min(rank)', excluded)]
    if told is not None:
        told['letters'] = _letters(every)
    kept = [k for k in every if _kept(k, letter, words)]
    total, keys = len(kept), kept[offset:offset + limit]
    order = {k: i for i, k in enumerate(USE_ORDER)}
    items = []
    for key in keys:
        uses = db.execute(f'SELECT t.id, t.iri, t.label, t.kind, k.label, t.definition, t.synonyms FROM terms t LEFT JOIN terms k ON k.iri = t.kind '
                          f'WHERE t.layer = \'ontology\' AND t.term_key = ? AND t.out_degree > 0 AND (t.kind IS NULL OR t.kind NOT IN ({_marks(excluded)})) '
                          'ORDER BY t.rank LIMIT ?', (key, *excluded, MEMBERS_SHOWN)).fetchall()
        uses.sort(key=lambda u: order.get(u[3], len(order)))
        main = uses[0]
        up = db.execute('SELECT t.iri, t.label FROM tree JOIN terms t ON t.id = tree.parent WHERE tree.child = ? ORDER BY t.rank LIMIT 1',
                        (main[0],)).fetchone()
        items.append({'key': key, 'iri': main[1], 'label': main[2], 'definition': main[5],
                      'synonyms': [x for x in (main[6] or '').split('\n') if x],
                      'broader': {'iri': up[0], 'label': up[1]} if up else None,
                      'uses': [{'iri': u[1], 'label': u[2], 'kind': u[3], 'kind_label': u[4] or (local_name(u[3]) if u[3] else None)} for u in uses]})
    return {'total': total, 'offset': offset, 'items': _with_links(index, items)}
