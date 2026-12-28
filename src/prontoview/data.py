"""The data reading: data structured by an ontology, for someone who is not looking at the ontology (change 082).

Two answers, each built from what the publisher states in SHACL, SKOS, OWL and RDFS, so ProntoView names no subject of its
own:

- table(): the items of one class with columns (spec 015 D-04, D-05). The columns are the properties the class's shapes
  order (sh:order), named by sh:name; where no order is stated, the properties most of its items have. A column is sorted
  on, and the items are kept by the things a column links them to.
- page(): one item (D-06, D-07): its own facts, then what is linked to it in both directions, gathered by property or by
  sh:group, each gathering named by the shape, by the property or by the property's inverse.

client/src/tabular.ts gives the same two answers for a published source or a draft, and a test holds the two alike.
A column or gathering is named by a key: a property's address, with ^ before it when it is read from the other end.
"""
from __future__ import annotations

import math

import pyoxigraph as ox

from . import conform
from .index import _WORDS, LABELS, OWL, RDF, RDFS, SH, SKOS, TYPE, address, local_name, node_of, natural_key

SAMPLE = 1_000        # the items looked at, in label order, to choose columns when no order is stated
COLUMNS = 6           # the most columns chosen when no order is stated
CELL = 5              # the most values shown in one cell
VALUES = 20           # the most values of one fact shown on an item's page
LINKED = 50           # the items of one gathering given at a time
CHOICES = 200         # the most things one column can be filtered by
PAGE = 200
KEPT = 16             # how many sorted orders are kept with an index
XSD = 'http://www.w3.org/2001/XMLSchema#'
NUMERIC = frozenset(XSD + n for n in (
    'integer', 'decimal', 'double', 'float', 'int', 'long', 'short', 'byte', 'nonNegativeInteger', 'positiveInteger',
    'negativeInteger', 'nonPositiveInteger', 'unsignedInt', 'unsignedLong', 'unsignedShort', 'unsignedByte'))
CONCEPTS = (SKOS + 'Concept', SKOS + 'ConceptScheme', SKOS + 'Collection')
# Pairs SKOS itself defines as inverses, and the links that read the same from both ends.
INVERSES = ((SKOS + 'broader', SKOS + 'narrower'), (SKOS + 'hasTopConcept', SKOS + 'topConceptOf'))
SYMMETRIC = (SKOS + 'related',)
# Statements that say how a thing is modelled or drawn, not what it is linked to; pictures and documents have their own block.
NOT_LINKS = (TYPE, RDFS + 'subClassOf', 'http://xmlns.com/foaf/0.1/depiction', 'http://xmlns.com/foaf/0.1/img',
             'https://schema.org/image', 'http://schema.org/image', 'http://xmlns.com/foaf/0.1/page', 'https://schema.org/subjectOf',
             'http://schema.org/subjectOf', 'http://www.w3.org/ns/dcat#downloadURL')


def _once(index, name: str, key, make, most: int = KEPT):
    """Work out something about a class once and keep it with the index, which never changes; the oldest is let go."""
    kept = index.__dict__.setdefault(name, {})
    found = kept.get(key)
    if found is None:
        found = make()
        while len(kept) >= most:
            kept.pop(next(iter(kept)), None)
        kept[key] = found
    return found


def _term(index, iri: str):
    return index.db.execute('SELECT id, label, has_label, kind, out_degree, layer, definition FROM terms WHERE iri = ?', (iri,)).fetchone()


def _label(index, iri: str) -> str:
    row = _term(index, iri)
    return row[1] if row else local_name(iri)


def _words(index, iri: str) -> str:
    """A property's label, or the words of its name when it has none: "memberOf" reads "member of"."""
    row = _term(index, iri)
    if row and row[2]:
        return row[1]
    return ' '.join(w.lower() for w in _WORDS.findall(local_name(iri))) or local_name(iri)


def _split(key: str) -> tuple[str, bool]:
    return (key[1:], True) if key.startswith('^') else (key, False)


def shaped(index, shape_store, classes) -> dict[str, dict]:
    """What the property shapes of these classes, and of the classes above them, say of each property: its name, its
    description, its order and its group. The first shape to say each is kept, a thing's own classes before those above."""
    rules = conform.rules_for(index, shape_store)
    own, found = sorted(set(classes)), {}
    seen = []
    for c in own + sorted(rules.above(own) - set(own)):
        for shape in rules.by_class.get(c, ()):
            if shape in seen:
                continue
            seen.append(shape)
            for prop in sorted(shape['properties'], key=lambda p: (p['order'] is None, p['order'] or 0, p['name'] or '', p['path'] or '')):
                if prop['path'] is None:
                    continue
                said = found.setdefault(('^' if prop['inverse'] else '') + prop['path'],
                                        {'label': None, 'description': None, 'order': None, 'group': None})
                for part, value in (('label', prop['name']), ('description', prop['description']), ('order', prop['order']), ('group', prop['group'])):
                    if said[part] is None:
                        said[part] = value
    return found


def _in_order(shapes: dict, name):
    return sorted(shapes, key=lambda k: (shapes[k]['order'] is None, shapes[k]['order'] or 0, name(k).lower(), k))


def _heading(index, shapes: dict, key: str) -> str:
    """What a column or gathering is called: the shape's name; else the property's label; and read from the other end, its
    inverse's label, or, where no inverse is declared, words that say which link leads here."""
    said = shapes.get(key)
    if said and said['label']:
        return said['label']
    path, inverse = _split(key)
    if not inverse:
        for other in _inverse_of(index).get(path, ()):
            if shapes.get('^' + other, {}).get('label'):
                return shapes['^' + other]['label']
        return _words(index, path)
    for other in _inverse_of(index).get(path, ()):
        return _words(index, other)
    return f'Linked here by \u201c{_words(index, path)}\u201d'


def _inverse_of(index) -> dict[str, list[str]]:
    """Each property's inverses, itself when it is symmetric, read once and kept with the index."""
    kept = getattr(index, '_inverses', None)
    if kept is None:
        pairs = set()
        for q in index.store.quads_for_pattern(None, ox.NamedNode(OWL + 'inverseOf'), None, None):
            if isinstance(q.subject, ox.NamedNode) and isinstance(q.object, ox.NamedNode):
                pairs |= {(q.subject.value, q.object.value), (q.object.value, q.subject.value)}
        for a, b in INVERSES:
            pairs |= {(a, b), (b, a)}
        for q in index.store.quads_for_pattern(None, ox.NamedNode(TYPE), ox.NamedNode(OWL + 'SymmetricProperty'), None):
            if isinstance(q.subject, ox.NamedNode):
                pairs.add((q.subject.value, q.subject.value))
        pairs |= {(p, p) for p in SYMMETRIC}
        kept = {}
        for a, b in sorted(pairs):
            kept.setdefault(a, []).append(b)
        index._inverses = kept
    return kept


def _unshown(index, node) -> bool:
    """A node with no name that is not an item of the data either, such as part of a rule: a table has no words for it."""
    return isinstance(node, ox.BlankNode) and not _term(index, str(node))


def _value(index, node) -> dict:
    if isinstance(node, ox.NamedNode) or not isinstance(node, ox.Literal) and _term(index, str(node)):
        iri = address(node)
        row = _term(index, iri)
        out = {'iri': iri, 'label': row[1] if row else local_name(iri)}
        if not row or not row[4]:
            out['bare'] = True      # the source says nothing about it: an address and no more
        return out
    if isinstance(node, ox.Literal):
        out = {'value': node.value}
        if node.language:
            out['language'] = node.language
        elif node.datatype and node.datatype.value != XSD + 'string':
            out['datatype'] = node.datatype.value
        return out
    return {'unnamed': True}


def _key(node, label) -> tuple:
    """How a value sorts: numbers by size before words in their natural order."""
    if isinstance(node, ox.Literal):
        if node.datatype and node.datatype.value in NUMERIC:
            try:
                number = float(node.value)
                if math.isfinite(number):
                    return (0, number, '')
            except ValueError:
                pass
        return (1, 0.0, natural_key(node.value))
    return (1, 0.0, natural_key(label(node)))


def _nodes(index, iri: str, key: str) -> list:
    """The values of one property of one item, each once, in the order they sort."""
    path, inverse = _split(key)
    here, p = node_of(iri), ox.NamedNode(path)
    found = {q.subject for q in index.store.quads_for_pattern(None, p, here, None)} if inverse else \
        {q.object for q in index.store.quads_for_pattern(here, p, None, None)}
    name = lambda n: '' if isinstance(n, ox.Literal) else _label(index, address(n))  # noqa: E731
    return sorted(found, key=lambda n: (isinstance(n, ox.BlankNode), _key(n, name), str(n)))


# --- the table of a class -------------------------------------------------------------------------------------------

def _columns(index, shape_store, of_class: str, items: list) -> tuple[list[dict], bool]:
    """The columns of a class's table, and whether its shapes order them."""
    kept = index.__dict__.setdefault('_data_columns', {})
    if of_class in kept:
        return kept[of_class]
    shapes = shaped(index, shape_store, [of_class])
    name = lambda k: _heading(index, shapes, k)  # noqa: E731
    skip = (TYPE, *LABELS)
    keys = [k for k in _in_order(shapes, name) if shapes[k]['order'] is not None and k not in skip]
    ordered = bool(keys)
    if not ordered:
        # The properties most items have, those that are the same in every row left out: they tell no two items apart.
        sample = items[:SAMPLE]
        having, values = {}, {}
        for _, iri, *_ in sample:
            own = {}
            for q in index.store.quads_for_pattern(node_of(iri), None, None, None):
                p = q.predicate.value
                if p not in skip and not p.startswith((SH, OWL)) and not _unshown(index, q.object):
                    own.setdefault(p, set()).add(str(q.object))
            for p, said in own.items():
                having[p] = having.get(p, 0) + 1
                values.setdefault(p, set()).add('\n'.join(sorted(said)))
        n = len(sample)
        telling = [p for p in having if n == 1 or having[p] < n or len(values[p]) > 1]
        telling.sort(key=lambda p: (-having[p], name(p).lower(), p))
        most = [p for p in telling if having[p] * 2 > n]
        keys = (most if len(most) >= 3 else telling[:3])[:COLUMNS]
    columns = [{'key': k, 'label': name(k), 'description': shapes.get(k, {}).get('description')} for k in keys]
    kept[of_class] = columns, ordered
    return kept[of_class]


def _links(index, class_id: int, type_id: int, key: str) -> dict[int, set[int]]:
    """For one column, each thing its items link to and the items that do."""
    path, inverse = _split(key)
    pid = index.term_id(path)
    if pid is None:
        return {}
    mine, theirs = ('o', 's') if inverse else ('s', 'o')
    found: dict[int, set[int]] = {}
    for item, other in index.db.execute(f'SELECT e.{mine}, e.{theirs} FROM edges k JOIN edges e ON e.{mine} = k.s AND e.p = ? '
                                        'WHERE k.p = ? AND k.o = ?', (pid, type_id, class_id)):
        found.setdefault(other, set()).add(item)
    return found


def _sorted(index, of_class: str, items: list, key: str) -> dict[int, tuple]:
    """Each item's lowest and highest value in one column. A crowded class is read in one pass over the property."""
    return _once(index, '_data_orders', (of_class, key), lambda: _ends(index, items, key))


def _ends(index, items: list, key: str) -> dict[int, tuple]:
    path, inverse = _split(key)
    ids = {iri: tid for tid, iri, *_ in items}
    names: dict[str, str] = {}

    def name(node):
        if isinstance(node, ox.NamedNode) and node.value not in names:
            names[node.value] = _label(index, node.value)
        return names.get(getattr(node, 'value', ''), '')
    p = ox.NamedNode(path)
    if len(ids) > 500:
        quads = index.store.quads_for_pattern(None, p, None, None)
    elif inverse:
        quads = (q for iri in ids for q in index.store.quads_for_pattern(None, p, node_of(iri), None))
    else:
        quads = (q for iri in ids for q in index.store.quads_for_pattern(node_of(iri), p, None, None))
    ends: dict[int, tuple] = {}
    for q in quads:
        here, value = (q.object, q.subject) if inverse else (q.subject, q.object)
        tid = ids.get(address(here))
        if tid is None or _unshown(index, value):
            continue
        at = _key(value, name)
        low, high = ends.get(tid, (at, at))
        ends[tid] = min(low, at), max(high, at)
    return ends


def table(index, shape_store, of_class: str, text: str = '', offset: int = 0, limit: int = 100, sort: str = '', where: str = '') -> dict:
    """The items of one class a page at a time, with its columns. `sort` is a column's key, or "label", with - before it
    for the other way round; `where` is pairs of a column's key and the address it must link to, all set apart by spaces."""
    from .views import _words_query
    limit, offset = max(1, min(int(limit), PAGE)), max(0, int(offset))
    row, type_id = _term(index, of_class), index.term_id(TYPE)
    if row is None:
        raise KeyError(of_class)
    class_id = row[0]
    items = _once(index, '_data_items', of_class, lambda: index.db.execute("SELECT DISTINCT t.id, t.iri, t.label, t.deprecated, t.rank FROM edges e JOIN terms t ON t.id = e.s "
                             "WHERE e.p = ? AND e.o = ? AND t.layer = 'data' ORDER BY t.rank", (type_id, class_id)).fetchall(), 4)
    columns, ordered = _columns(index, shape_store, of_class, items)
    keys = [c['key'] for c in columns]
    kept = items
    query = _words_query(text)
    if query:
        found = {r[0] for r in index.db.execute('SELECT rowid FROM search WHERE search MATCH ?', (query,))}
        kept = [r for r in items if r[0] in found]
    pairs = where.split()
    if len(pairs) % 2 or any(k not in keys for k in pairs[::2]) or len(set(pairs[::2])) * 2 != len(pairs):
        raise ValueError('Filter by pairs of a column and the thing it links to, each column once')
    chosen = dict(zip(pairs[::2], pairs[1::2]))
    links = {k: _once(index, '_data_links', (of_class, k), lambda k=k: _links(index, class_id, type_id, k)) for k in keys}
    held = {k: links[k].get(index.term_id(v) or -1, set()) for k, v in chosen.items()}
    shown = [r for r in kept if all(r[0] in only for only in held.values())]
    backwards, by = sort.startswith('-'), sort.removeprefix('-')
    if by == 'label':
        shown = shown[::-1] if backwards else shown
    elif by:
        if by not in keys:
            raise ValueError('Sort by one of the columns of the table')
        ends = _sorted(index, of_class, items, by)
        having = [r for r in shown if r[0] in ends]
        having.sort(key=lambda r: ends[r[0]][1 if backwards else 0], reverse=backwards)
        shown = having + [r for r in shown if r[0] not in ends]     # an item with no value comes last either way
    rows = []
    for tid, iri, label, deprecated, _ in shown[offset:offset + limit]:
        cells = []
        for k in keys:
            values = _nodes(index, iri, k)
            cells.append({'values': [_value(index, v) for v in values[:CELL]], 'more': max(0, len(values) - CELL)})
        rows.append({'iri': iri, 'label': label, 'deprecated': bool(deprecated), 'cells': cells})
    def offers():
        filters = []
        for column in columns:
            k = column['key']
            if not links[k]:
                continue
            # What each choice would leave, given the words and the other columns' choices.
            left = {r[0] for r in kept if all(r[0] in only for other, only in held.items() if other != k)}
            counts = {other: len(ids & left) for other, ids in links[k].items()}
            wanted = index.term_id(chosen[k]) if k in chosen else None
            offered = [o for o in counts if counts[o] or o == wanted]
            if len(offered) < 2 and k not in chosen:
                continue
            terms = {}
            for at in range(0, len(offered), 500):
                part = offered[at:at + 500]
                terms.update({r[0]: r[1:] for r in index.db.execute(
                    f'SELECT id, iri, label, rank FROM terms WHERE id IN ({", ".join("?" * len(part))})', part)})
            first = sorted(offered, key=lambda o: (o != wanted, -counts[o], terms[o][2]))[:CHOICES]
            filters.append({'key': k, 'label': column['label'], 'chosen': chosen.get(k), 'more': len(offered) - len(first),
                            'choices': [{'iri': terms[o][0], 'label': terms[o][1], 'count': counts[o]}
                                        for o in sorted(first, key=lambda o: terms[o][2])]})
        return filters
    filters = [] if offset else offers() if query or chosen else _once(index, '_data_filters', of_class, offers)
    return {'class': {'iri': of_class, 'label': row[1], 'definition': row[6]}, 'total': len(shown), 'of': len(items), 'offset': offset,
            'columns': columns, 'ordered': ordered, 'sort': sort, 'rows': rows, 'filters': filters}


# --- the page of an item --------------------------------------------------------------------------------------------

def _gathering(index, tid: int, parts: list[tuple[int, bool]], offset: int, limit: int) -> tuple[int, list[dict]]:
    """The things at the other end of one or more links, each once, in label order."""
    ends = ' UNION '.join('SELECT s AS other FROM edges WHERE o = ? AND p = ?' if inverse else 'SELECT o AS other FROM edges WHERE s = ? AND p = ?'
                          for _, inverse in parts)
    args = [x for pid, _ in parts for x in (tid, pid)]
    reach = f'FROM ({ends}) JOIN terms t ON t.id = other LEFT JOIN terms k ON k.iri = t.kind WHERE ' + _reached(parts)
    total = index.db.execute(f'SELECT count(*) {reach}', args).fetchone()[0]
    rows = index.db.execute(f'SELECT t.iri, t.label, t.out_degree, k.label {reach} ORDER BY t.rank LIMIT ? OFFSET ?', [*args, limit, offset]).fetchall()
    return total, [{'iri': r[0], 'label': r[1], 'kind': r[3], **({} if r[2] else {'bare': True})} for r in rows]


def _reached(parts) -> str:
    """A link out of an item is shown wherever it leads. What links to it is shown when it is data or a concept: a header,
    a shape or a question that names an item is part of the ontology's own workings."""
    if any(not inverse for _, inverse in parts):
        return '1'
    return f"(t.layer = 'data' OR t.kind IN ({', '.join(repr(c) for c in CONCEPTS)}))"


def page(index, shape_store, iri: str, key: str = '', offset: int = 0) -> dict:
    """One item's page: its own facts, then the gatherings of what is linked to it. With a key, more of one gathering."""
    row = _term(index, iri)
    if row is None:
        raise KeyError(iri)
    tid, label, definition = row[0], row[1], row[6]
    here = node_of(iri)
    statements = list(index.store.quads_for_pattern(here, None, None, None))
    classes = sorted({q.object.value for q in statements if q.predicate.value == TYPE and isinstance(q.object, ox.NamedNode)})
    shapes = shaped(index, shape_store, classes)
    name = lambda k: _heading(index, shapes, k)  # noqa: E731
    inverses = _inverse_of(index)

    # Every link, gathered under one key from both ends: "has member" out of a team and "member of" into it are one.
    gathered: dict[str, list[tuple[int, bool]]] = {}
    ids = lambda sql: [(r[0], r[1]) for r in index.db.execute(sql, (tid,))]  # noqa: E731
    for pid, p in ids('SELECT DISTINCT e.p, t.iri FROM edges e JOIN terms t ON t.id = e.p WHERE e.s = ?'):
        if p not in NOT_LINKS and not p.startswith(SH):
            gathered.setdefault(p, []).append((pid, False))
    for pid, p in ids('SELECT DISTINCT e.p, t.iri FROM edges e JOIN terms t ON t.id = e.p WHERE e.o = ?'):
        if p not in NOT_LINKS and not p.startswith(SH):
            other = inverses.get(p)
            gathered.setdefault(other[0] if other else '^' + p, []).append((pid, True))
    if key:
        if key not in gathered:
            raise KeyError(key)
        total, found = _gathering(index, tid, gathered[key], max(0, int(offset)), PAGE)
        return {'key': key, 'total': total, 'offset': max(0, int(offset)), 'items': found}

    def said(k):
        """What the shapes say of a gathering, whichever end they describe it from."""
        if k in shapes:
            return shapes[k]
        path, inverse = _split(k)
        for other in () if inverse else inverses.get(path, ()):
            if '^' + other in shapes:
                return shapes['^' + other]
        return {}
    place = lambda k: (said(k).get('order') is None, said(k).get('order') or 0, name(k).lower(), k)  # noqa: E731

    facts: dict[str, set] = {}
    for q in statements:
        p, value = q.predicate.value, q.object
        if isinstance(value, ox.NamedNode) or p == TYPE or p.startswith(SH) or isinstance(value, ox.BlankNode) and _term(index, str(value)):
            continue
        if isinstance(value, ox.Literal) and ((p in LABELS and value.value == label) or value.value == definition):
            continue
        facts.setdefault(p, set()).add(value)
    own = []
    for p in sorted(facts, key=place):
        values = _nodes(index, iri, p)
        values = [v for v in values if v in facts[p]]
        own.append({'key': p, 'label': name(p), 'description': said(p).get('description'),
                    'values': [_value(index, v) for v in values[:VALUES]], 'more': max(0, len(values) - VALUES)})

    sections: dict[str, dict] = {}
    for k in sorted(gathered, key=place):
        total, found = _gathering(index, tid, gathered[k], 0, LINKED)
        if not total:
            continue
        group = said(k).get('group')
        section = sections.setdefault(group['key'] if group else '', {'label': group['label'] if group else None,
                                                                      'order': group['order'] if group else None, 'gatherings': []})
        section['gatherings'].append({'key': k, 'label': name(k), 'description': said(k).get('description'), 'total': total, 'items': found})
    last = sections.pop('', None)
    linked = sorted(sections.values(), key=lambda s: (s['order'] is None, s['order'] or 0, s['label'].lower()))
    linked = [{'label': s['label'], 'gatherings': s['gatherings']} for s in linked + ([last] if last else [])]
    return {'iri': iri, 'label': label, 'definition': definition, 'classes': [{'iri': c, 'label': _label(index, c)} for c in classes],
            'facts': own, 'linked': linked}
