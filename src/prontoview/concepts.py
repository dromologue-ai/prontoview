"""The concepts of a source, on their own (change 094): its headings, the areas beneath them, and its lists of values.

A concept gathers things; a class is a thing whose records are kept one by one. People find their way into an ontology by
its concepts first, so they are the first of the perspectives. Concepts are gathered here by the scheme that holds them.
A scheme is a way in, its concepts **headings and areas**, when things (classes) are placed in it; any other scheme is a
**list of values**, such as the statuses an order can have, and is shown with the links that take their value from it.

The client's copy of these rules is client/src/concepts.ts, so a draft or a published source is read as the server reads it.
"""
from __future__ import annotations

from collections import defaultdict

import pyoxigraph as ox

from .index import CLASS_TYPES, CONTEXT, GROUPING, INCLUDES, OWL, RDF, RDFS, SH, SKOS, SUBJECT, Index, local_name

CONCEPT, SCHEME, COLLECTION = SKOS + 'Concept', SKOS + 'ConceptScheme', SKOS + 'Collection'
KINDS = (CONCEPT, SCHEME, COLLECTION)
# The edges of the index's tree that arrange concepts among themselves; the classes placed in them are not among these.
VIA = (SKOS + 'broader', SKOS + 'narrower', SKOS + 'topConceptOf', SKOS + 'hasTopConcept', SKOS + 'member')
PAGE = 200          # the concepts of one page
SHOWN = 50          # the most things, uses or included terms listed beside one concept
LIST_LIMIT = 5_000  # the most members read from one rule's list of allowed values


def structure(index: Index) -> dict:
    """How the concepts are arranged, read once for each index: each one's parents and children, with a concept that only
    says which scheme it is in (`skos:inScheme`) placed directly in that scheme, and the classes placed in each."""
    kept = index.__dict__.get('_concepts')
    if kept is not None:
        return kept
    db = index.db
    ids = lambda *iris: [t for t in (index.term_id(i) for i in iris) if t is not None]  # noqa: E731
    marks = lambda values: ','.join('?' * len(values))  # noqa: E731
    kinds: dict[int, set[str]] = defaultdict(set)
    type_id = index.term_id(RDF + 'type')
    for kind in KINDS:
        for of in ids(kind) if type_id is not None else ():
            for (s,) in db.execute('SELECT s FROM edges WHERE p = ? AND o = ?', (type_id, of)):
                kinds[s].add(kind)
    parents, children, placed = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    def join(child, parent):
        if child != parent:
            parents[child][parent] = children[parent][child] = None
    via = ids(*VIA)
    if via:
        for parent, child in db.execute(f'SELECT parent, child FROM tree WHERE via IN ({marks(via)})', via):
            join(child, parent)
    schemes = defaultdict(dict)
    for p in ids(SKOS + 'inScheme'):
        for child, scheme in db.execute('SELECT s, o FROM edges WHERE p = ?', (p,)):
            schemes[child][scheme] = None
    for p in ids(SKOS + 'topConceptOf'):
        for child, scheme in db.execute('SELECT s, o FROM edges WHERE p = ?', (p,)):
            schemes[child][scheme] = None
    for p in ids(SKOS + 'hasTopConcept'):
        for scheme, child in db.execute('SELECT s, o FROM edges WHERE p = ?', (p,)):
            schemes[child][scheme] = None
    # A concept with nothing broader, which only says which scheme it is in, stands directly in that scheme.
    broader = set()
    for p in ids(SKOS + 'broader', SKOS + 'narrower'):
        broader.update(r[0] for r in db.execute('SELECT child FROM tree WHERE via = ?', (p,)))
    for child, of in schemes.items():
        if child not in broader:
            for scheme in of:
                join(child, scheme)
    group = ids(*GROUPING)
    if group:
        for parent, child in db.execute(f'SELECT parent, child FROM tree WHERE via IN ({marks(group)})', group):
            placed[parent][child] = None
    kept = {'kinds': dict(kinds), 'parents': dict(parents), 'children': dict(children), 'schemes': dict(schemes), 'placed': dict(placed)}
    index.__dict__['_concepts'] = kept
    return kept


def areas(index: Index) -> int:
    """How many concepts have things placed in them: where any have, the concepts are the way in."""
    told = structure(index)
    return sum(1 for concept in told['placed'] if concept in told['kinds'])


def below(told: dict, tid: int) -> set[int]:
    """A concept and every concept beneath it."""
    seen, queue = {tid}, [tid]
    while queue:
        for child in told['children'].get(queue.pop(), ()):
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return seen


def nearest(index: Index, iri: str) -> str | None:
    """The concept a term is found under: itself for a concept; for a class, the first concept it falls into, directly or
    through a superclass; none for anything else."""
    told, start = structure(index), index.term_id(iri)
    if start in told['kinds'] or start in told['parents'] or start in told['children']:
        return iri
    group = [t for t in (index.term_id(i) for i in GROUPING) if t is not None]
    if start is None or not group:
        return None
    sub, seen, level = index.term_id(RDFS + 'subClassOf'), {start}, [start]
    while level:
        found = [r for tid in level for r in index.db.execute(
            f'SELECT t.rank, t.iri FROM tree JOIN terms t ON t.id = tree.parent WHERE tree.child = ? AND tree.via IN ({",".join("?" * len(group))})',
            (tid, *group))]
        if found:
            return min(found)[1]
        above = [p for tid in level for (p,) in index.db.execute('SELECT parent FROM tree WHERE child = ? AND via = ?', (tid, sub if sub is not None else -1))]
        level = [p for p in dict.fromkeys(above) if p not in seen]
        seen.update(level)
    return None


def map_level(index: Index, iri: str | None, limit: int) -> dict:
    """One level of the map of the concepts: the schemes, or the concepts directly under a term, each sized by how many
    concepts lie under it. The answer has the shape of views.map_view's."""
    told = structure(index)
    every = set(told['kinds']) | set(told['parents']) | set(told['children'])
    if iri:
        tid = index.term_id(iri)
        if tid is None:
            raise KeyError(iri)
        level, lone = list(told['children'].get(tid, ())), 0
    else:
        tops = [t for t in every if not told['parents'].get(t)]
        level = [t for t in tops if told['children'].get(t)]
        lone = len(tops) - len(level)
    rows = _terms(index, level)
    items = [{'iri': rows[t]['iri'], 'label': rows[t]['label'], 'size': len(below(told, t)), 'children': len(told['children'].get(t, ())),
              'kind': rows[t]['kind']} for t in level]
    order = {rows[t]['iri']: rows[t]['rank'] for t in level}
    items.sort(key=lambda i: (-i['size'], order[i['iri']]))
    centre = None
    if iri:
        from .views import term_brief
        centre = term_brief(index, iri)
    return {'centre': centre, 'total': len(items), 'shown': min(len(items), limit), 'perspective': 'concepts',
            'outside': [{'namespace': 'in no scheme', 'count': lone}] if lone else [], 'items': items[:limit]}


def _terms(index: Index, ids) -> dict[int, dict]:
    found, ids = {}, list(ids)
    for start in range(0, len(ids), 900):
        chunk = ids[start:start + 900]
        for tid, iri, label, kind, definition, synonyms, rank, out in index.db.execute(
                f'SELECT id, iri, label, kind, definition, synonyms, rank, out_degree FROM terms WHERE id IN ({",".join("?" * len(chunk))})', chunk):
            found[tid] = {'iri': iri, 'label': label, 'kind': kind, 'definition': definition, 'rank': rank, 'out': out,
                          'synonyms': [x for x in (synonyms or '').split('\n') if x]}
    return found


def _allowed(index: Index) -> dict[str, set[tuple[str, str]]]:
    """The links whose rules name each concept as an allowed value (`sh:in`, `sh:hasValue`), with the class each rule is
    about: a list of values is read by what takes its value from it, even before there are any records."""
    kept = index.__dict__.get('_concepts_allowed')
    if kept is not None:
        return kept
    store, node = index.store, ox.NamedNode
    objects = lambda s, p: [q.object for q in store.quads_for_pattern(s, node(p), None, None)]  # noqa: E731
    found: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for predicate in (SH + 'in', SH + 'hasValue'):
        for quad in store.quads_for_pattern(None, node(predicate), None, None):
            path = next((o for o in objects(quad.subject, SH + 'path') if isinstance(o, ox.NamedNode)), None)
            if path is None:
                continue
            values, head, seen = [quad.object], quad.object, set()
            if predicate == SH + 'in':
                values = []
                while isinstance(head, (ox.BlankNode, ox.NamedNode)) and str(head) not in seen and len(seen) < LIST_LIMIT:
                    seen.add(str(head))
                    values += objects(head, RDF + 'first')[:1]
                    head = next(iter(objects(head, RDF + 'rest')), None)
            owners = set()
            for shape in store.quads_for_pattern(None, node(SH + 'property'), quad.subject, None):
                owners |= {t.value for t in objects(shape.subject, SH + 'targetClass') if isinstance(t, ox.NamedNode)}
                if isinstance(shape.subject, ox.NamedNode) and {t.value for t in objects(shape.subject, RDF + 'type') if isinstance(t, ox.NamedNode)} & set(CLASS_TYPES):
                    owners.add(shape.subject.value)
            for value in values:
                if isinstance(value, ox.NamedNode):
                    found[value.value] |= {(path.value, owner) for owner in owners or {''}}
    index.__dict__['_concepts_allowed'] = found
    return found


def _uses(index: Index, tid: int, iri: str) -> dict[tuple[str, str], int]:
    """What names one concept: each link that leads to it, with the class it starts from and how many items do so. The
    links that arrange concepts and place classes are not uses, nor is a rule that only allows the value: that counts 0."""
    uses = {pair: 0 for pair in _allowed(index).get(iri, ())}
    for predicate, kind, count in index.db.execute(
            'SELECT p.iri, s.kind, count(DISTINCT e.s) FROM edges e JOIN terms p ON p.id = e.p JOIN terms s ON s.id = e.s '
            'WHERE e.o = ? GROUP BY e.p, s.kind', (tid,)):
        if predicate not in GROUPING and not predicate.startswith((SKOS, OWL, RDFS, RDF, SH)) and kind != CONTEXT:
            uses[(predicate, kind or '')] = count
    return _named_only(uses)


def _named_only(pairs):
    """The links without a class to start from are left out where the same link is given with one."""
    named = {link for link, owner in pairs if owner}
    kept = [pair for pair in pairs if pair[1] or pair[0] not in named]
    return {pair: pairs[pair] for pair in kept} if isinstance(pairs, dict) else sorted(kept)


def listing(index: Index, offset: int = 0, limit: int = PAGE, q: str = '') -> dict:
    """The concepts a page at a time, gathered by scheme: first the schemes that things are placed in, then the lists of
    values. Each concept follows the one it is under, `depth` steps in, with its meaning, its other names, what is broader
    than it outside its own place, the things in it and what uses it. Words keep only the concepts whose names hold them."""
    from .views import _words
    limit, offset = max(1, min(int(limit), PAGE)), max(0, int(offset))
    told, words = structure(index), _words(q)
    children, placed = told['children'], told['placed']
    concepts = [t for t, kinds in told['kinds'].items() if kinds & {CONCEPT, COLLECTION}]
    schemes = {t for t, kinds in told['kinds'].items() if SCHEME in kinds} | {s for of in told['schemes'].values() for s in of}
    rows = _terms(index, {*concepts, *schemes, *(p for t in concepts for p in told['parents'].get(t, ()))})
    ranked = lambda ids: sorted((i for i in ids if i in rows), key=lambda i: rows[i]['rank'])  # noqa: E731
    known = set(concepts)

    # Each concept stands in one scheme's group: its own first scheme, or that of the concept above it, or none.
    def home(tid, seen=()):
        own = ranked(told['schemes'].get(tid, ()))
        if own:
            return own[0]
        for up in ranked(told['parents'].get(tid, ())):
            if up in schemes:
                return up
            if up not in seen and up in known:
                found = home(up, (*seen, tid))
                if found is not None:
                    return found
        return None
    groups: dict[int | None, list[int]] = defaultdict(list)
    for tid in ranked(concepts):
        groups[home(tid)].append(tid)
    for scheme in schemes:
        groups.setdefault(scheme, [])
    has_things = {g: any(placed.get(t) for t in members) for g, members in groups.items()}
    allowed = _allowed(index)
    order, heads = [], []
    for g in sorted(groups, key=lambda g: (not has_things[g], g is None, rows[g]['rank'] if g is not None else 0)):
        members, seen, line = set(groups[g]), set(), []
        # From the top down, each concept after the one above it; a ring of concepts with no top is entered at its first.
        starts = [t for t in groups[g] if not any(p in members for p in told['parents'].get(t, ()))]
        for start in (*starts, *groups[g]):
            stack = [(start, 0, None)]
            while stack:
                tid, depth, over = stack.pop()
                if tid in seen:
                    continue
                seen.add(tid)
                line.append((tid, depth, over))
                stack += [(c, depth + 1, tid) for c in reversed(ranked(children.get(tid, ()))) if c in members and c not in seen]
        if words:
            line = [(t, 0, None) for t, _, _ in line
                    if all(w in ' '.join((rows[t]['label'], *rows[t]['synonyms'])).casefold() for w in words)]
            if not line:
                continue
        taken = _named_only({pair for t in groups[g] for pair in allowed.get(rows[t]['iri'], ())})
        heads.append({'iri': rows[g]['iri'] if g is not None else None, 'label': rows[g]['label'] if g is not None else None,
                      'definition': rows[g]['definition'] if g is not None else None, 'areas': has_things[g], 'total': len(line), '_taken': taken})
        order += [(len(heads) - 1, *entry) for entry in line]
    page = order[offset:offset + limit]
    items, named = [], {}
    for group, tid, depth, over in page:
        row = rows[tid]
        inside = {c for t in below(told, tid) for c in placed.get(t, ())}
        items.append({'iri': row['iri'], 'label': row['label'], 'definition': row['definition'], 'synonyms': row['synonyms'],
                      'scheme': group, 'depth': depth,
                      'broader': [{'iri': rows[p]['iri'], 'label': rows[p]['label']} for p in ranked(told['parents'].get(tid, ()))
                                  if p != over and p not in schemes][:SHOWN],
                      'things': list(placed.get(tid, ())), 'within': len(inside), 'uses': _uses(index, tid, row['iri'])})
        named.update(dict.fromkeys(items[-1]['things']))
    things = _terms(index, named)
    member = lambda t: {'iri': things[t]['iri'], 'label': things[t]['label']}  # noqa: E731
    pairs = {pair for i in items for pair in i['uses']} | {pair for h in heads for pair in h['_taken']}
    labels = _labels(index, {iri for pair in pairs for iri in pair if iri})
    said = lambda pair, count=0: {'link': {'iri': pair[0], 'label': labels[pair[0]]},  # noqa: E731
                                  'from': {'iri': pair[1], 'label': labels[pair[1]]} if pair[1] else None, 'count': count}
    by_words = lambda use: (-use['count'], use['link']['label'].casefold(), ((use['from'] or {}).get('label') or '').casefold(), use['link']['iri'])  # noqa: E731
    for i in items:
        inside = sorted((t for t in i['things'] if t in things), key=lambda t: things[t]['rank'])
        i['things'] = {'total': len(inside), 'items': [member(t) for t in inside[:SHOWN]]}
        i['uses'] = sorted((said(pair, count) for pair, count in i['uses'].items()), key=by_words)[:SHOWN]
    for h in heads:
        h['uses'] = sorted((said(pair) for pair in h.pop('_taken')), key=by_words)[:SHOWN]
    return {'declared': bool(concepts), 'offset': offset, 'q': q or '', 'total': len(order), 'schemes': heads, 'items': items,
            'counts': {'schemes': len(schemes), 'concepts': len(concepts)}, 'contexts': contexts(index),
            'unplaced': unplaced(index) if any(has_things.values()) else {'total': 0, 'items': []}}


def unplaced(index: Index) -> dict:
    """The classes the ontology describes that fall into no concept, themselves or through a superclass: every thing has an
    area, so these are what is left to place."""
    db, type_id, sub = index.db, index.term_id(RDF + 'type'), index.term_id(RDFS + 'subClassOf')
    done, queue = set(), [c for inside in structure(index)['placed'].values() for c in inside]
    while queue:
        tid = queue.pop()
        if tid not in done:
            done.add(tid)
            queue += [c for (c,) in db.execute('SELECT child FROM tree WHERE parent = ? AND via = ?', (tid, sub if sub is not None else -1))]
    kinds = [t for t in (index.term_id(c) for c in CLASS_TYPES) if t is not None]
    classes = {s for k in kinds for (s,) in db.execute('SELECT s FROM edges WHERE p = ? AND o = ?', (type_id, k))}
    rows = _terms(index, classes - done)
    left = sorted((r for r in rows.values() if not r['iri'].startswith((RDF, RDFS, OWL, SKOS, SH))), key=lambda r: r['rank'])
    return {'total': len(left), 'items': [{'iri': r['iri'], 'label': r['label']} for r in left[:SHOWN]]}


def contexts(index: Index) -> list[dict]:
    """The bounded contexts a source declares (Skill-O's `so:Context`): each with what it means, the concepts it serves
    (`dcterms:subject`) and the terms that apply in it (`so:includes`)."""
    kind, type_id = index.term_id(CONTEXT), index.term_id(RDF + 'type')
    if kind is None or type_id is None:
        return []
    found = []
    for tid, iri, label, definition in index.db.execute('SELECT t.id, t.iri, t.label, t.definition FROM edges e JOIN terms t ON t.id = e.s '
                                                       'WHERE e.p = ? AND e.o = ? ORDER BY t.rank LIMIT 200', (type_id, kind)).fetchall():
        def named(predicate):
            p = index.term_id(predicate)
            return [] if p is None else [{'iri': r[0], 'label': r[1]} for r in index.db.execute(
                'SELECT t.iri, t.label FROM edges e JOIN terms t ON t.id = e.o WHERE e.s = ? AND e.p = ? ORDER BY t.rank LIMIT 200', (tid, p))]
        found.append({'iri': iri, 'label': label, 'definition': definition, 'serves': named(SUBJECT), 'includes': named(INCLUDES)})
    return found


def _labels(index: Index, iris) -> dict[str, str]:
    found, iris = {}, list(iris)
    for start in range(0, len(iris), 900):
        chunk = iris[start:start + 900]
        found.update(index.db.execute(f'SELECT iri, label FROM terms WHERE iri IN ({",".join("?" * len(chunk))})', chunk).fetchall())
    return {iri: found.get(iri) or local_name(iri) for iri in iris}
