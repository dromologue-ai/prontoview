"""One perspective of a source as a graph, for the VOWL and UML visualisations (change 060).

A perspective is what is looked at; a visualisation is how it is drawn. The five perspectives of an ontology are, in the
order one is read and built:

- concepts: concept schemes and their concepts alone, from broad to narrow: the headings, the areas and the lists of values;
- vocabulary: the same concepts with the classes that fall into each;
- hierarchy: the classes and how one is a kind of another (`rdfs:subClassOf`), with the classes said to be the same
  (`owl:equivalentClass`), the classes made of others by union, intersection or complement, and the classes no thing can
  belong to two of at once (`owl:disjointWith`, `owl:AllDisjointClasses`); a hierarchy a vocabulary declaration names is
  drawn here too;
- links: the classes and the links (properties) between them, each from the class its `rdfs:domain` names to the class its
  `rdfs:range` names, with the link's characteristics, its inverse, and the cardinalities and quantifiers that OWL
  restrictions put on it;
- rules: the SHACL shapes, the classes they target, and each property rule as a line from the class to what it allows,
  with its least and most counts.

Beside them, data is the graph the items themselves make (spec 017 GF-05): each item with the classes it belongs to, and each
relationship between two items as a line named by its property.

The graph is the same for every visualisation. Nodes and edges carry their VOWL 2 element (see notation.py); the page
draws them as VOWL does, as a UML class diagram after the OMG Ontology Definition Metamodel's profile for OWL, or as text.
A perspective small enough is drawn whole; a larger one is drawn round its focus, breadth first, up to `limit` nodes.
The client's copy of these rules is `diagramOf` in client/src/local.ts, so a draft is drawn as a source is.
"""
from __future__ import annotations

import pyoxigraph as ox

from . import concepts, notation
from .index import DCT, OWL, RDF, RDFS, SH, SKOS, Index, local_name, node_of

PERSPECTIVES = ('concepts', 'vocabulary', 'hierarchy', 'links', 'rules')
DRAWN = (*PERSPECTIVES, 'data')
BRANCHES = 60       # the most relationships of one item that are followed each way
LIMIT = 80          # the most nodes one diagram draws
MAX_LIMIT = 300
MOST_NAMED = 12     # the most items one address may name to be marked together (spec 005 V-65)
IN_GROUP = 'https://dromologue.ai/ns/archetypes#inGroup'
CHARACTERISTICS = {OWL + 'FunctionalProperty': 'functional', OWL + 'InverseFunctionalProperty': 'inverse functional',
                   OWL + 'TransitiveProperty': 'transitive', OWL + 'SymmetricProperty': 'symmetric',
                   OWL + 'AsymmetricProperty': 'asymmetric', OWL + 'ReflexiveProperty': 'reflexive',
                   OWL + 'IrreflexiveProperty': 'irreflexive'}
OPERATORS = {OWL + 'unionOf': 'union', OWL + 'intersectionOf': 'intersection', OWL + 'complementOf': 'complement'}
CLASS_TYPES = (OWL + 'Class', RDFS + 'Class')
# The hierarchy edges of the index that belong to each perspective; any other, such as one a vocabulary declaration
# names, belongs to the hierarchy.
VOCABULARY_VIA = (SKOS + 'broader', SKOS + 'narrower', SKOS + 'topConceptOf', SKOS + 'hasTopConcept', SKOS + 'member', IN_GROUP,
                  DCT + 'subject')
LINKS_VIA = (RDFS + 'subPropertyOf',)


def perspective_of(value) -> str:
    """The perspective a request asks for; anything else is refused."""
    if value in (None, ''):
        return 'hierarchy'
    if value not in DRAWN:
        raise ValueError('Ask for the concepts, the vocabulary, the hierarchy, the links, the rules or the data')
    return value


def cardinality(low, high) -> str | None:
    """A UML multiplicity from a least and a most count: 1, 0..1, 1..*, 2..5."""
    if low is None and high is None:
        return None
    if low is not None and high is not None and low == high:
        return str(low)
    return f'{low if low is not None else 0}..{high if high is not None else "*"}'


class _Builder:
    def __init__(self, index: Index, perspective: str, limit: int):
        self.index, self.store, self.perspective, self.limit = index, index.store, perspective, limit
        self.nodes: dict[str, dict] = {}
        self.edges: dict[str, dict] = {}
        self.alias: dict[str, str] = {}     # a class merged into its equivalent's node
        self.queue: list[str] = []
        self.seen: set[str] = set()
        self.more = False

    # Reading the store.
    def objects(self, s, p):
        node = s if not isinstance(s, str) else ox.NamedNode(s)
        return [q.object for q in self.store.quads_for_pattern(node, ox.NamedNode(p), None, None)]

    def subjects(self, p, o):
        node = o if not isinstance(o, str) else ox.NamedNode(o)
        return [q.subject for q in self.store.quads_for_pattern(None, ox.NamedNode(p), node, None)]

    def types(self, node) -> set[str]:
        return {o.value for o in self.objects(node, RDF + 'type') if isinstance(o, ox.NamedNode)}

    def items(self, head) -> list:
        """The members of an RDF list."""
        found, seen = [], set()
        while isinstance(head, (ox.BlankNode, ox.NamedNode)) and head != ox.NamedNode(RDF + 'nil') and str(head) not in seen and len(found) < 50:
            seen.add(str(head))
            first = self.objects(head, RDF + 'first')
            if first:
                found.append(first[0])
            rest = self.objects(head, RDF + 'rest')
            head = rest[0] if rest else None
        return found

    def number(self, node, *predicates):
        for p in predicates:
            for o in self.objects(node, p):
                if isinstance(o, ox.Literal):
                    try:
                        return int(o.value)
                    except ValueError:
                        continue
        return None

    # Building the graph.
    def key(self, term) -> str:
        key = term.value if isinstance(term, ox.NamedNode) else f'_:{term.value}'
        return self.alias.get(key, key)

    def node(self, term, enqueue: bool = True, **extra) -> str:
        key = self.key(term)
        if key not in self.nodes:
            self.nodes[key] = {'id': key, 'iri': term.value if isinstance(term, ox.NamedNode) else None, 'label': None,
                               'element': None, **extra}
            if enqueue and key not in self.seen:
                self.queue.append(key)
        return key

    def copy(self, iri: str, owner: str) -> str:
        """VOWL draws Thing, Literal and each datatype once for every link that leads to it, so no line crosses the picture."""
        key = f'{iri}~{owner}'
        self.nodes.setdefault(key, {'id': key, 'iri': iri, 'label': None, 'element': None, 'copy': True})
        return key

    def edge(self, kind: str, source: str, target: str, iri: str | None = None, **extra) -> dict:
        key = f'{kind} {source} {target} {iri or ""}'
        if kind == 'disjoint':
            key = f'{kind} {" ".join(sorted((source, target)))}'
        if key not in self.edges:
            self.edges[key] = {'id': f'e{len(self.edges)}', 'kind': kind, 'from': source, 'to': target, 'iri': iri, 'label': None,
                               'element': None, **extra}
        return self.edges[key]

    def full(self) -> bool:
        return len(self.nodes) >= self.limit

    def place(self, iris: list[str]):
        """Draw these terms whatever else there is room for, so each one an address names is in the drawing (V-65)."""
        for iri in iris:
            if self.perspective == 'links' and notation.PROPERTY_TYPES & self.types(ox.NamedNode(iri)):
                self.link(ox.NamedNode(iri))
            else:
                self.node(node_of(iri), **({'iri': iri} if self.perspective == 'data' else {}))

    def run(self, seeds: list[str]):
        for seed in seeds:
            if self.full():
                self.more = True
                break
            if self.alias.get(seed, seed) in self.seen:
                continue
            if self.perspective == 'links' and notation.PROPERTY_TYPES & self.types(ox.NamedNode(seed)):
                # A link is not a node: it is drawn as a line between the classes at its ends.
                self.seen.add(seed)
                self.link(ox.NamedNode(seed))
            else:
                self.node(node_of(seed), **({'iri': seed} if self.perspective == 'data' else {}))
            while self.queue:
                if self.full():
                    self.more = True
                    break
                key = self.queue.pop(0)
                if key in self.seen:
                    continue
                self.seen.add(key)
                term = ox.NamedNode(key) if not key.startswith('_:') else ox.BlankNode(key[2:])
                getattr(self, f'expand_{self.perspective}')(term, key)
        if self.queue:
            self.more = True

    def operator(self, term, key: str, owner: str | None = None) -> bool:
        """A class made of others by union, intersection or complement: the node says which, and joins its members."""
        for predicate, name in OPERATORS.items():
            for head in self.objects(term, predicate):
                members = [head] if name == 'complement' else self.items(head)
                self.nodes[key]['operator'] = name
                for member in members:
                    target = self.node(member)
                    self.edge('set', key, target, operator=name)
                return True
        return False

    def expand_hierarchy(self, term, key: str):
        if isinstance(term, ox.BlankNode):
            self.operator(term, key)
            return
        for parent in self.objects(term, RDFS + 'subClassOf'):
            if isinstance(parent, ox.NamedNode):
                self.edge('subclass', key, self.node(parent))
            elif any(self.objects(parent, p) for p in OPERATORS):
                self.edge('subclass', key, self.node(parent))
        for child in self.subjects(RDFS + 'subClassOf', term):
            if isinstance(child, ox.NamedNode):
                self.edge('subclass', self.node(child), key)
        same = [o for o in self.objects(term, OWL + 'equivalentClass')] + self.subjects(OWL + 'equivalentClass', term)
        for other in same:
            if isinstance(other, ox.NamedNode) and other.value != key:
                if other.value not in self.nodes and other.value not in self.seen:
                    self.alias[other.value] = key
                    self.seen.add(other.value)
                    self.nodes[key].setdefault('equivalent', []).append({'iri': other.value, 'label': None})
                    # The merged class's own parents and children are the node's too.
                    self.expand_hierarchy(other, key)
            elif isinstance(other, ox.BlankNode):
                self.operator(other, key)
        self.operator(term, key)
        for other in self.objects(term, OWL + 'disjointWith') + self.subjects(OWL + 'disjointWith', term):
            if isinstance(other, ox.NamedNode):
                self.edge('disjoint', key, self.node(other))
        for group in self.subjects(OWL + 'members', term):
            if OWL + 'AllDisjointClasses' in self.types(group):
                for other in self.items(self.objects(group, OWL + 'members')[0])[:10]:
                    if isinstance(other, ox.NamedNode) and other.value != key:
                        self.edge('disjoint', key, self.node(other))
        # A hierarchy a vocabulary declaration names, read from the index.
        tid = self.index.term_id(key)
        if tid is not None:
            skip = [i for i in (self.index.term_id(p) for p in (RDFS + 'subClassOf', *VOCABULARY_VIA, *LINKS_VIA)) if i is not None]
            marks = ','.join('?' * len(skip)) or 'NULL'
            for parent, via in self.index.db.execute(f'SELECT p.iri, v.iri FROM tree JOIN terms p ON p.id = tree.parent JOIN terms v ON v.id = tree.via '
                                                     f'WHERE tree.child = ? AND tree.via NOT IN ({marks}) LIMIT 50', (tid, *skip)):
                self.edge('parent', key, self.node(ox.NamedNode(parent)), via)
            for child, via in self.index.db.execute(f'SELECT c.iri, v.iri FROM tree JOIN terms c ON c.id = tree.child JOIN terms v ON v.id = tree.via '
                                                    f'WHERE tree.parent = ? AND tree.via NOT IN ({marks}) LIMIT 50', (tid, *skip)):
                self.edge('parent', self.node(ox.NamedNode(child)), key, via)

    def link_end(self, ends: list, datatype_link: bool, owner: str) -> list[str]:
        """The nodes at one end of a link: each named class, a set of classes, or Thing or Literal where none is named."""
        found = []
        for end in ends:
            if isinstance(end, ox.NamedNode):
                if notation.element(end.value, frozenset(), True) in ('datatype', 'literal', 'thing'):
                    found.append(self.copy(end.value, owner))
                else:
                    found.append(self.node(end))
            elif isinstance(end, ox.BlankNode) and any(self.objects(end, p) for p in OPERATORS):
                found.append(self.node(end))
        if not found:
            found.append(self.copy(RDFS + 'Literal' if datatype_link else OWL + 'Thing', owner))
        return found

    def link(self, prop: ox.NamedNode, from_key: str | None = None, to_key: str | None = None, **extra) -> list[dict]:
        types = self.types(prop)
        datatype_link = OWL + 'DatatypeProperty' in types
        sources = [from_key] if from_key else self.link_end(self.objects(prop, RDFS + 'domain'), False, f'{prop.value} domain')
        targets = [to_key] if to_key else self.link_end(self.objects(prop, RDFS + 'range'), datatype_link, prop.value)
        characteristics = [CHARACTERISTICS[t] for t in sorted(types) if t in CHARACTERISTICS]
        inverse = next((o for o in self.objects(prop, OWL + 'inverseOf') + self.subjects(OWL + 'inverseOf', prop) if isinstance(o, ox.NamedNode)), None)
        made = []
        for s in sources:
            for t in targets:
                # A link and its inverse are one line with a label for each way, as VOWL draws them.
                if inverse is not None:
                    twin = next((e for e in self.edges.values() if e['kind'] == 'property' and e['iri'] == inverse.value
                                 and e['from'] == t and e['to'] == s), None)
                    if twin is not None:
                        twin.setdefault('inverse', {'iri': prop.value, 'label': None})
                        made.append(twin)
                        continue
                e = self.edge('property', s, t, prop.value)
                if characteristics:
                    e['characteristics'] = characteristics
                for name, value in extra.items():
                    if value is not None:
                        e[name] = value
                made.append(e)
        return made

    def expand_links(self, term, key: str):
        if isinstance(term, ox.BlankNode):
            self.operator(term, key)
            return
        if notation.PROPERTY_TYPES & self.types(term):
            self.link(term)
            return
        for prop in self.subjects(RDFS + 'domain', term):
            if isinstance(prop, ox.NamedNode):
                self.link(prop, from_key=key)
        for prop in self.subjects(RDFS + 'range', term):
            if isinstance(prop, ox.NamedNode):
                self.link(prop, to_key=key)
        # OWL restrictions on the class: a link from it, with how many and for some or for all.
        for restriction in self.objects(term, RDFS + 'subClassOf') + self.objects(term, OWL + 'equivalentClass'):
            if not isinstance(restriction, ox.BlankNode):
                continue
            on = self.objects(restriction, OWL + 'onProperty')
            if not on or not isinstance(on[0], ox.NamedNode):
                continue
            prop = on[0]
            quantifier, filler = None, None
            for p, q in ((OWL + 'someValuesFrom', 'some'), (OWL + 'allValuesFrom', 'all')):
                found = self.objects(restriction, p)
                if found:
                    quantifier, filler = q, found[0]
            filler = filler or next(iter(self.objects(restriction, OWL + 'onClass') + self.objects(restriction, OWL + 'onDataRange')), None)
            exact = self.number(restriction, OWL + 'cardinality', OWL + 'qualifiedCardinality')
            low = exact if exact is not None else self.number(restriction, OWL + 'minCardinality', OWL + 'minQualifiedCardinality')
            high = exact if exact is not None else self.number(restriction, OWL + 'maxCardinality', OWL + 'maxQualifiedCardinality')
            target = None
            if filler is not None:
                target = self.link_end([filler], False, f'{prop.value} {key}')[0]
                ends = {target}
            else:
                # A restriction that names no class is on the line to the link's range, whatever order it is read in.
                ends = set(self.link_end(self.objects(prop, RDFS + 'range'), OWL + 'DatatypeProperty' in self.types(prop), prop.value))
            existing = [e for e in self.edges.values() if e['kind'] == 'property' and (e['to'] if e['iri'] == prop.value else e['from']) in ends
                        and ((e['iri'] == prop.value and e['from'] == key) or ((e.get('inverse') or {}).get('iri') == prop.value and e['to'] == key))]
            for e in existing or self.link(prop, from_key=key, to_key=target):
                # The restriction is on the link one way; where the line carries it as the inverse, it is said there.
                said = e if e['iri'] == prop.value else e['inverse']
                if quantifier:
                    said['quantifier'] = quantifier
                if low is not None or high is not None:
                    said['cardinality'] = cardinality(low, high)

    def expand_concepts(self, term, key: str):
        """The concepts among themselves: what is broader, narrower, related or a member, and the scheme each is in. A
        concept that only says which scheme it is in, with nothing broader, is joined to that scheme."""
        if isinstance(term, ox.BlankNode):
            return
        self.arrange(term, key)
        above = lambda c: self.objects(c, SKOS + 'broader') + self.subjects(SKOS + 'narrower', c)  # noqa: E731
        tops = lambda c: self.objects(c, SKOS + 'topConceptOf') + self.subjects(SKOS + 'hasTopConcept', c)  # noqa: E731
        for scheme in self.objects(term, SKOS + 'inScheme'):
            if isinstance(scheme, ox.NamedNode) and not above(term) and scheme not in tops(term):
                self.edge('in-scheme', key, self.node(scheme))
        for concept in self.subjects(SKOS + 'inScheme', term):
            if isinstance(concept, ox.NamedNode) and not above(concept) and term not in tops(concept):
                self.edge('in-scheme', self.node(concept), key)

    def expand_vocabulary(self, term, key: str):
        if isinstance(term, ox.BlankNode):
            return
        self.arrange(term, key)
        classy = bool(set(CLASS_TYPES) & self.types(term))
        for concept in self.objects(term, IN_GROUP) + (self.objects(term, DCT + 'subject') if classy else []):
            if isinstance(concept, ox.NamedNode):
                self.edge('in-concept', key, self.node(concept))
        for cls in self.subjects(IN_GROUP, term) + [s for s in self.subjects(DCT + 'subject', term) if set(CLASS_TYPES) & self.types(s)]:
            if isinstance(cls, ox.NamedNode):
                self.edge('in-concept', self.node(cls), key)

    def arrange(self, term, key: str):
        for parent in self.objects(term, SKOS + 'broader') + self.subjects(SKOS + 'narrower', term):
            self.edge('broader', key, self.node(parent))
        for child in self.subjects(SKOS + 'broader', term) + self.objects(term, SKOS + 'narrower'):
            self.edge('broader', self.node(child), key)
        for scheme in self.objects(term, SKOS + 'topConceptOf') + self.subjects(SKOS + 'hasTopConcept', term):
            self.edge('top', key, self.node(scheme))
        for top in self.subjects(SKOS + 'topConceptOf', term) + self.objects(term, SKOS + 'hasTopConcept'):
            self.edge('top', self.node(top), key)
        for member in self.objects(term, SKOS + 'member'):
            self.edge('member', self.node(member), key)
        for other in self.objects(term, SKOS + 'related'):
            if isinstance(other, ox.NamedNode):
                self.edge('related', key, self.node(other))

    def expand_rules(self, term, key: str):
        if isinstance(term, ox.BlankNode):
            return
        types = self.types(term)
        classy = bool(set(CLASS_TYPES) & types)
        if SH + 'NodeShape' in types and not classy:
            # A shape: the classes it targets, whose rules are drawn from them; one that targets no class keeps its own.
            targets = [t for t in self.objects(term, SH + 'targetClass') if isinstance(t, ox.NamedNode)]
            for target in targets:
                self.edge('targets', key, self.node(target))
            if not targets:
                self.constraints(term, key)
            return
        for shape in self.subjects(SH + 'targetClass', term):
            shape_key = self.node(shape, enqueue=False, shape=True)
            self.seen.add(shape_key)
            self.edge('targets', shape_key, key)
            self.constraints(shape, key)
        if SH + 'NodeShape' in types:
            self.constraints(term, key)

    def expand_data(self, term, key: str):
        """An item, with every relationship out of it and those that lead to it from other items. Only items are opened
        further, so a concept or a class that many items name does not draw them all in."""
        db = self.index.db
        row = db.execute('SELECT id, layer FROM terms WHERE iri = ?', (key,)).fetchone()
        if row is None or row[1] != 'data':
            return
        for mine, theirs, inward in (('s', 'o', False), ('o', 's', True)):
            found = db.execute(f'SELECT DISTINCT p.iri, t.iri, t.layer FROM edges e JOIN terms p ON p.id = e.p JOIN terms t ON t.id = e.{theirs} '
                               f'WHERE e.{mine} = ? ORDER BY t.rank, p.iri', (row[0],))
            taken = 0
            for predicate, other, layer in found:
                if predicate == RDF + 'type' or inward and layer != 'data':
                    continue
                if taken >= BRANCHES or other not in self.nodes and self.full():
                    self.more = True
                    break
                taken += 1
                end = self.node(node_of(other), iri=other)
                self.edge('property', *((end, key) if inward else (key, end)), predicate)

    def constraints(self, shape, owner: str):
        for ps in self.objects(shape, SH + 'property'):
            paths = self.objects(ps, SH + 'path')
            path = paths[0] if paths and isinstance(paths[0], ox.NamedNode) else None
            low = self.number(ps, SH + 'minCount')
            high = self.number(ps, SH + 'maxCount')
            target = None
            for k in self.objects(ps, SH + 'class'):
                if isinstance(k, ox.NamedNode):
                    target = self.node(k)
            for d in self.objects(ps, SH + 'datatype'):
                if isinstance(d, ox.NamedNode):
                    target = self.copy(d.value, f'{owner} {path.value if path else ps}')
            for n in self.objects(ps, SH + 'node'):
                if isinstance(n, ox.NamedNode):
                    target = self.node(n)
            if target is None:
                target = self.copy(OWL + 'Thing', f'{owner} {path.value if path else ps}')
            self.edge('constraint', owner, target, path.value if path else None, cardinality=cardinality(low, high))

    def seeds(self) -> list[str]:
        """Where a diagram with no focus starts: the terms of the perspective, largest first, so a small source is drawn whole."""
        db = self.index.db
        if self.perspective == 'data':
            return [r[0] for r in db.execute("SELECT iri FROM terms WHERE layer = 'data' AND out_degree > 0 "
                                             'ORDER BY in_degree + out_degree DESC, rank LIMIT 500')]
        if self.perspective in ('concepts', 'vocabulary'):
            kinds = (SKOS + 'ConceptScheme', SKOS + 'Concept', SKOS + 'Collection')
        elif self.perspective == 'rules':
            kinds = (SH + 'NodeShape',)
        elif self.perspective == 'links':
            rows = db.execute(f"SELECT DISTINCT t.iri FROM edges e JOIN terms t ON t.id = e.o JOIN terms p ON p.id = e.p "
                              f"WHERE p.iri IN (?, ?) ORDER BY t.in_degree DESC, t.rank LIMIT 500", (RDFS + 'domain', RDFS + 'range')).fetchall()
            found = [r[0] for r in rows if notation.element(r[0], frozenset(), True) not in ('datatype', 'literal', 'thing')]
            # Then every link, so one that names no class it connects is drawn between Thing and Thing, as VOWL draws it.
            kinds = tuple(notation.PROPERTY_TYPES)
            marks = ','.join('?' * len(kinds))
            return found + [r[0] for r in db.execute(f"SELECT iri FROM terms WHERE kind IN ({marks}) AND layer = 'ontology' "
                                                     f"ORDER BY rank LIMIT 500", kinds)]
        else:
            kinds = CLASS_TYPES
        marks = ','.join('?' * len(kinds))
        return [r[0] for r in db.execute(f"SELECT iri FROM terms WHERE kind IN ({marks}) AND layer = 'ontology' "
                                         f"ORDER BY children DESC, in_degree + out_degree DESC, rank LIMIT 500", kinds)]

    def finish(self, focus: str | None, marked: dict[str, list[str]] | None = None) -> dict:
        iris = {n['iri'] for n in self.nodes.values() if n['iri']} | {e['iri'] for e in self.edges.values() if e['iri']}
        iris |= {q['iri'] for n in self.nodes.values() for q in n.get('equivalent', [])}
        iris |= {e['inverse']['iri'] for e in self.edges.values() if e.get('inverse')}
        labels = {}
        found = list(iris)
        for start in range(0, len(found), 900):
            chunk = found[start:start + 900]
            for iri, label in self.index.db.execute(f'SELECT iri, label FROM terms WHERE iri IN ({",".join("?" * len(chunk))})', chunk):
                labels[iri] = label
        name = lambda iri: labels.get(iri) or local_name(iri)  # noqa: E731
        marks = notation.elements(self.index, list(iris))
        for n in self.nodes.values():
            if n['iri']:
                n['label'] = name(n['iri'])
                n['element'] = marks.get(n['iri'])
                # A concept of another ontology, named here and not described, is a concept still.
                if self.perspective == 'concepts' and n['element'] in (None, 'external'):
                    n['element'] = 'concept'
            if self.perspective == 'data':
                row = self.index.db.execute("SELECT id FROM terms WHERE iri = ? AND layer = 'data'", (n['iri'],)).fetchone()
                if row:
                    n['element'] = 'item'
                    n['classes'] = [{'iri': iri, 'label': label} for iri, label in self.index.db.execute(
                        'SELECT DISTINCT t.iri, t.label FROM edges e JOIN terms t ON t.id = e.o JOIN terms p ON p.id = e.p '
                        'WHERE e.s = ? AND p.iri = ? ORDER BY t.rank', (row[0], RDF + 'type'))]
            if n.get('operator') and not n['iri']:
                n['element'] = n['operator']
                n['label'] = {'union': 'Union', 'intersection': 'Intersection', 'complement': 'Complement'}[n['operator']]
            if n.get('shape') and not n['iri']:
                n['element'], n['label'] = 'shape', 'Shape'
            for q in n.get('equivalent', []):
                q['label'] = name(q['iri'])
            if focus and n['iri'] == focus:
                n['focus'] = True
            if marked and n['iri'] in marked and not n.get('copy'):
                n['named'] = marked[n['iri']]
        for e in self.edges.values():
            if e['iri']:
                e['label'] = name(e['iri'])
                e['element'] = marks.get(e['iri'])
            if e.get('inverse'):
                e['inverse']['label'] = name(e['inverse']['iri'])
            if focus and e['iri'] == focus:
                e['focus'] = True
            carried = [i for i in (e['iri'], (e.get('inverse') or {}).get('iri')) if marked and i in marked]
            if carried:
                e['named'] = [asked for i in carried for asked in marked[i]]
        nodes = sorted(self.nodes.values(), key=lambda n: (not n.get('focus'), (n['label'] or '').lower(), n['id']))
        return {'perspective': self.perspective, 'focus': focus, 'nodes': nodes, 'edges': list(self.edges.values()),
                'complete': not self.more, 'limit': self.limit}


def diagram(index: Index, perspective: str | None = None, iri: str | None = None, limit: int = LIMIT, named: list[str] | None = None) -> dict:
    """One perspective as a graph of nodes and edges, round `iri` when given, else from the perspective's largest terms.
    Each term in `named` is drawn too, however far from the focus, and its node or line says which of them it stands for."""
    perspective = perspective_of(perspective)
    limit = max(5, min(int(limit), MAX_LIMIT))
    if iri and index.term_id(iri) is None:
        raise KeyError(iri)
    named = list(dict.fromkeys(named or []))
    if len(named) > MOST_NAMED:
        raise ValueError(f'Name at most {MOST_NAMED} items to mark together')
    marked: dict[str, list[str]] = {}
    for each in named:
        if index.term_id(each) is None:
            raise KeyError(each)
        at = concepts.nearest(index, each) if perspective == 'concepts' else each
        if at:
            marked.setdefault(at, []).append(each)
    if iri and perspective == 'concepts':
        # A class is found by the concept it falls into; a term in no concept leaves the concepts drawn from their schemes.
        iri = concepts.nearest(index, iri)
    built = _Builder(index, perspective, limit)
    seeds = [iri] if iri else []
    if iri and perspective == 'links' and notation.PROPERTY_TYPES & built.types(ox.NamedNode(iri)):
        # A link in focus: drawn first, then the classes at its ends are opened from the queue.
        built.link(ox.NamedNode(iri))
        seeds = []
    if marked:
        built.place([*seeds, *marked])
    built.run(seeds + built.seeds())
    return built.finish(iri, marked)
