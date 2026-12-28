"""Whether the data meets the ontology's rules: a check of each item against the SHACL shapes that apply to it.

This is the core of SHACL, not all of it (design: conformance). A shape applies to an item when it targets one of the
item's classes, or a class above one of them, with sh:targetClass, or when the shape is itself such a class. The rules
checked are those a person can make in the page and the common ones besides: how many values (sh:minCount,
sh:maxCount), what each value is (sh:class, sh:datatype, sh:nodeKind), which values (sh:in, sh:hasValue), how text
looks (sh:pattern, sh:minLength, sh:maxLength), numeric bounds (sh:minInclusive, sh:maxInclusive, sh:minExclusive,
sh:maxExclusive), comparisons with another property's values (sh:lessThan, sh:lessThanOrEquals, sh:equals,
sh:disjoint), other shapes a value must meet (sh:node, sh:and, sh:or, sh:not, sh:xone), and a closed shape
(sh:closed, with sh:ignoredProperties). A path is a property or its inverse (sh:inversePath). Each problem carries
its shape's severity: a violation means the item does not meet the rules; a warning or a note is said but does not.
Any other rule is named as not checked, never passed over in silence. The page checks a draft in the browser with the same rules in the same words
(client/src/conform.ts), and a test holds the two to the same answers.
"""
from __future__ import annotations

from collections import defaultdict
import re

import pyoxigraph as ox

from .index import RDF, RDFS, SH, TYPE, local_name, node_of

XSD = 'http://www.w3.org/2001/XMLSchema#'
LANG_STRING = RDF + 'langString'
CHECKED = ('minCount', 'maxCount', 'class', 'datatype', 'nodeKind', 'in', 'hasValue', 'pattern', 'minLength', 'maxLength',
           'minInclusive', 'maxInclusive', 'minExclusive', 'maxExclusive', 'lessThan', 'lessThanOrEquals', 'equals',
           'disjoint', 'node', 'and', 'or', 'not', 'xone', 'closed')
LISTS = ('in', 'and', 'or', 'xone')      # rules whose value is a list
MANY = ('node', 'not')                   # rules a shape may state more than once, each kept
SEVERITIES = {SH + 'Violation': 'Violation', SH + 'Warning': 'Warning', SH + 'Info': 'Info'}
DEPTH = 8                                # the deepest a shape may refer to other shapes
# Statements about a shape that are not rules: what it is, what it targets, how it is named and ordered.
NOT_RULES = {TYPE, SH + 'targetClass', SH + 'property', SH + 'path', SH + 'name', SH + 'description', SH + 'message',
             SH + 'severity', SH + 'order', SH + 'group', SH + 'deactivated', SH + 'flags', RDFS + 'label', RDFS + 'comment',
             SH + 'targetNode', SH + 'targetSubjectsOf', SH + 'targetObjectsOf', SH + 'defaultValue',
             SH + 'ignoredProperties'}
NUMERIC = {XSD + t for t in ('integer', 'decimal', 'double', 'float', 'int', 'long', 'short', 'byte', 'nonNegativeInteger',
                             'positiveInteger', 'negativeInteger', 'nonPositiveInteger', 'unsignedInt', 'unsignedLong')}
# Each kind of rule an item can fail, in words, for the summary's count of the commonest problems.
FAILED = {'minCount': 'missing or too few values', 'maxCount': 'too many values', 'class': 'links to the wrong kind of thing',
          'datatype': 'the wrong kind of value', 'nodeKind': 'the wrong kind of value', 'in': 'a value that is not allowed',
          'hasValue': 'lacks a value it must have', 'pattern': 'text of the wrong form', 'minLength': 'text too short',
          'maxLength': 'text too long', 'minInclusive': 'a number out of range', 'maxInclusive': 'a number out of range',
          'minExclusive': 'a number out of range', 'maxExclusive': 'a number out of range',
          'lessThan': 'a value not below another', 'lessThanOrEquals': 'a value above another',
          'equals': 'values that differ from another property', 'disjoint': 'values shared with another property',
          'node': 'a value that does not meet another rule', 'and': 'a value that does not meet all of its rules',
          'or': 'a value that meets none of the choices', 'not': 'a value that meets a rule it must not',
          'xone': 'a value that does not meet exactly one choice', 'closed': 'a property the rules do not allow'}
ITEM_LIMIT = 5_000    # the most items one summary checks
FAIL_LIMIT = 200      # the most failing items one summary lists


def _key(node) -> str:
    return node.value if isinstance(node, ox.NamedNode) else str(node)


def _text(node) -> str:
    return node.value if isinstance(node, (ox.NamedNode, ox.Literal)) else str(node)


class Rules:
    """Every shape in the stores, read once: what it targets and its rules, each a path and its constraints."""

    def __init__(self, stores):
        self.stores = list(stores)
        self.supers: dict[str, set[str]] = defaultdict(set)
        for store in self.stores:
            for q in store.quads_for_pattern(None, ox.NamedNode(RDFS + 'subClassOf'), None, None):
                if isinstance(q.subject, ox.NamedNode) and isinstance(q.object, ox.NamedNode):
                    self.supers[q.subject.value].add(q.object.value)
        self.by_class: dict[str, list[dict]] = defaultdict(list)
        self._read: dict[str, dict] = {}
        shapes = set()
        for store in self.stores:
            for q in store.quads_for_pattern(None, ox.NamedNode(SH + 'targetClass'), None, None):
                if isinstance(q.subject, ox.NamedNode) and isinstance(q.object, ox.NamedNode):
                    shapes.add((q.subject.value, q.object.value))
            for kind in (SH + 'NodeShape',):
                for q in store.quads_for_pattern(None, ox.NamedNode(TYPE), ox.NamedNode(kind), None):
                    if isinstance(q.subject, ox.NamedNode) and self._is_class(q.subject):
                        shapes.add((q.subject.value, q.subject.value))
        self.shapes: dict[str, dict] = {}
        for shape, target in sorted(shapes):
            if shape not in self.shapes:
                self.shapes[shape] = self._shape(ox.NamedNode(shape))
            if not self.shapes[shape]['deactivated']:
                self.by_class[target].append(self.shapes[shape])

    def _objects(self, node, predicate: str) -> list:
        found = []
        for store in self.stores:
            found += [q.object for q in store.quads_for_pattern(node, ox.NamedNode(predicate), None, None)]
        return found

    def _one(self, node, predicate: str):
        found = self._objects(node, predicate)
        return found[0] if found else None

    def _is_class(self, node) -> bool:
        return any(o.value in (RDFS + 'Class', 'http://www.w3.org/2002/07/owl#Class') for o in self._objects(node, TYPE)
                   if isinstance(o, ox.NamedNode))

    def _list(self, head) -> list:
        items, seen = [], set()
        while head is not None and not (isinstance(head, ox.NamedNode) and head.value == RDF + 'nil') and _key(head) not in seen:
            seen.add(_key(head))
            first = self._one(head, RDF + 'first')
            if first is not None:
                items.append(first)
            head = self._one(head, RDF + 'rest')
        return items

    def _constraints(self, node) -> tuple[dict, list[str]]:
        found, other = {}, []
        for store in self.stores:
            for q in store.quads_for_pattern(node, None, None, None):
                p = q.predicate.value
                if p == SH + 'flags':
                    found['flags'] = _text(q.object)
                if p in NOT_RULES:
                    continue
                name = p[len(SH):] if p.startswith(SH) else local_name(p)
                if p.startswith(SH) and name in CHECKED:
                    if name in LISTS:
                        found[name] = self._list(q.object)
                    elif name in MANY:
                        found.setdefault(name, []).append(q.object)
                    else:
                        found[name] = q.object
                elif p.startswith(SH) and name not in other:
                    other.append(name)
        return found, other

    def _severity(self, node) -> str:
        sev = self._one(node, SH + 'severity')
        return SEVERITIES.get(sev.value, 'Violation') if isinstance(sev, ox.NamedNode) else 'Violation'

    def _property(self, prop) -> dict:
        path = self._one(prop, SH + 'path')
        inverse = False
        if path is not None and not isinstance(path, ox.NamedNode):
            inner = self._one(path, SH + 'inversePath')
            path, inverse = (inner, True) if isinstance(inner, ox.NamedNode) else (None, False)
        constraints, unknown = self._constraints(prop)
        message = self._one(prop, SH + 'message')
        if path is None:
            unknown = ['path'] + unknown
        name, description, order = self._one(prop, SH + 'name'), self._one(prop, SH + 'description'), self._one(prop, SH + 'order')
        return {'node': _key(prop), 'path': path.value if path is not None else None, 'inverse': inverse,
                'constraints': constraints, 'unchecked': unknown, 'severity': self._severity(prop),
                'message': message.value if isinstance(message, ox.Literal) else None,
                # How a form names and orders the field this shape describes (spec 002 I-01); not rules.
                'name': name.value if isinstance(name, ox.Literal) else None,
                'description': description.value if isinstance(description, ox.Literal) else None,
                'order': _number(order), 'group': self._group(prop)}

    def _group(self, prop) -> dict | None:
        """The group a property shape names (sh:group), with its label and order; not a rule (spec 015 D-07)."""
        group = self._one(prop, SH + 'group')
        if group is None:
            return None
        label, order = self._one(group, RDFS + 'label'), self._one(group, SH + 'order')
        return {'key': _key(group), 'label': label.value if isinstance(label, ox.Literal) else local_name(_key(group)), 'order': _number(order)}

    def _any(self, node) -> dict:
        """Any shape, named or nested, read once: a property shape when it has a path, else a node shape."""
        key = _key(node)
        if key not in self._read:
            self._read[key] = ({'property': self._property(node)} if self._one(node, SH + 'path') is not None
                               else {'shape': self._shape(node)})
        return self._read[key]

    def _shape(self, node) -> dict:
        own, other = self._constraints(node)
        deactivated = self._one(node, SH + 'deactivated')
        properties = [self._property(prop) for prop in self._objects(node, SH + 'property')]
        message = self._one(node, SH + 'message')
        ignored = self._list(self._one(node, SH + 'ignoredProperties'))
        return {'iri': _key(node), 'own': own, 'unchecked': other, 'properties': properties,
                'severity': self._severity(node), 'ignored': [i.value for i in ignored if isinstance(i, ox.NamedNode)],
                'deactivated': isinstance(deactivated, ox.Literal) and deactivated.value in ('true', '1'),
                'message': message.value if isinstance(message, ox.Literal) else None}

    def above(self, classes) -> set[str]:
        out, queue = set(), list(classes)
        while queue:
            c = queue.pop()
            if c not in out:
                out.add(c)
                queue += self.supers.get(c, ())
        return out

    def types(self, node) -> set[str]:
        return {o.value for o in self._objects(node, TYPE) if isinstance(o, ox.NamedNode)}

    def check(self, iri: str, labels=lambda iri: local_name(iri)) -> dict:
        """The rules that apply to one item, and each one it does not meet, in plain words, with its severity."""
        focus = node_of(iri)
        classes = self.above(self.types(focus))
        shapes = []
        for c in sorted(classes):
            for shape in self.by_class.get(c, ()):
                if shape not in shapes:
                    shapes.append(shape)
        problems, unchecked, rules = [], set(), 0
        for shape in shapes:
            unchecked |= set(shape['unchecked'])
            if shape['own']:
                rules += 1
                for what in self._fails(shape['own'], [focus], focus, labels, 0, shape):
                    problems.append({'shape': shape['iri'], 'path': None, 'constraint': what[0], 'severity': shape['severity'],
                                     'message': shape['message'] or what[1]})
            for prop in shape['properties']:
                unchecked |= set(prop['unchecked'])
                if prop['path'] is None:
                    continue
                rules += 1
                values = self._values(focus, prop)
                for what in self._fails(prop['constraints'], values, focus, labels, 0):
                    name = labels(prop['path'])
                    problems.append({'shape': shape['iri'], 'path': prop['path'], 'constraint': what[0], 'severity': prop['severity'],
                                     'message': prop['message'] or f'{name}: {what[1]}'})
        violations = [p for p in problems if p['severity'] == 'Violation']
        return {'iri': iri, 'shapes': [s['iri'] for s in shapes], 'rules': rules, 'conforms': not violations,
                'problems': problems, 'warnings': len(problems) - len(violations), 'unchecked': sorted(unchecked)}

    def _values(self, focus, prop: dict) -> list:
        if prop['inverse']:
            return [q.subject for s in self.stores for q in s.quads_for_pattern(None, ox.NamedNode(prop['path']), focus, None)]
        return self._objects(focus, prop['path'])

    def _meets(self, node, focus, depth: int) -> bool:
        """Whether a focus meets a shape, named or nested, whatever the shape's severity."""
        if depth > DEPTH:
            return True
        read = self._any(node)
        quiet = lambda iri: local_name(iri)  # noqa: E731 - words are not needed to decide
        if 'property' in read:
            prop = read['property']
            return prop['path'] is None or not self._fails(prop['constraints'], self._values(focus, prop), focus, quiet, depth + 1)
        shape = read['shape']
        if self._fails(shape['own'], [focus], focus, quiet, depth + 1, shape):
            return False
        return all(p['path'] is None or not self._fails(p['constraints'], self._values(focus, p), focus, quiet, depth + 1)
                   for p in shape['properties'])

    def _name(self, node, labels) -> str:
        return labels(node.value) if isinstance(node, ox.NamedNode) else 'a nested rule'

    def _fails(self, constraints: dict, values: list, focus, labels, depth: int, shape=None) -> list[tuple[str, str]]:
        out = []
        count = len({_key(v) + '|' + (v.language or '') if isinstance(v, ox.Literal) else _key(v) for v in values})
        low, high = constraints.get('minCount'), constraints.get('maxCount')
        if low is not None and count < _int(low):
            out.append(('minCount', 'is required' if _int(low) == 1 else f'needs at least {_int(low)} values, has {count}'))
        if high is not None and count > _int(high):
            out.append(('maxCount', f'has {count} values, at most {_int(high)} allowed' if _int(high) != 1 else f'has {count} values, only one allowed'))
        for value in values:
            out += self._value_fails(constraints, value, labels, depth)
        if 'hasValue' in constraints and not any(_key(v) == _key(constraints['hasValue']) for v in values):
            out.append(('hasValue', f'must include {_shown(constraints["hasValue"], labels)}'))
        for name in ('equals', 'disjoint', 'lessThan', 'lessThanOrEquals'):
            other = constraints.get(name)
            if not isinstance(other, ox.NamedNode):
                continue
            theirs, called = self._objects(focus, other.value), labels(other.value)
            if name == 'equals' and {_key(v) for v in values} != {_key(v) for v in theirs}:
                out.append(('equals', f'does not have the same values as {called}'))
            if name == 'disjoint':
                for v in values:
                    if any(_key(v) == _key(w) for w in theirs):
                        out.append(('disjoint', f'{_shown(v, labels)} is also a value of {called}'))
            if name in ('lessThan', 'lessThanOrEquals'):
                for v in values:
                    for w in theirs:
                        if not _below(v, w, name == 'lessThanOrEquals'):
                            words = 'less than' if name == 'lessThan' else 'at most'
                            out.append((name, f'{_shown(v, labels)} is not {words} {_shown(w, labels)}, the {called}'))
        closed = constraints.get('closed')
        if shape is not None and isinstance(closed, ox.Literal) and closed.value in ('true', '1'):
            allowed = {p['path'] for p in shape['properties'] if p['path'] and not p['inverse']} | set(shape['ignored'])
            seen = set()
            for st in self.stores:
                for q in st.quads_for_pattern(focus, None, None, None):
                    if q.predicate.value not in allowed and q.predicate.value not in seen:
                        seen.add(q.predicate.value)
                        out.append(('closed', f'{labels(q.predicate.value)} is not allowed by the rules'))
        return out

    def _value_fails(self, c: dict, value, labels, depth: int = 0) -> list[tuple[str, str]]:
        out = []
        shown = _shown(value, labels)
        if 'class' in c and isinstance(c['class'], ox.NamedNode):
            ok = not isinstance(value, ox.Literal) and c['class'].value in self.above(self.types(value))
            if not ok:
                out.append(('class', f'{shown} is not a {labels(c["class"].value)}'))
        if 'datatype' in c and isinstance(c['datatype'], ox.NamedNode):
            want = c['datatype'].value
            have = (value.datatype.value if value.datatype else XSD + 'string') if isinstance(value, ox.Literal) else None
            if have != want or not _well_formed(value, want):
                out.append(('datatype', f'{shown} is not a {local_name(want)}'))
        if 'nodeKind' in c and isinstance(c['nodeKind'], ox.NamedNode):
            kind = c['nodeKind'].value[len(SH):]
            is_iri, is_blank, is_literal = isinstance(value, ox.NamedNode), isinstance(value, ox.BlankNode), isinstance(value, ox.Literal)
            allowed = {'IRI': is_iri, 'BlankNode': is_blank, 'Literal': is_literal, 'BlankNodeOrIRI': is_iri or is_blank,
                       'BlankNodeOrLiteral': is_blank or is_literal, 'IRIOrLiteral': is_iri or is_literal}.get(kind, True)
            if not allowed:
                out.append(('nodeKind', f'{shown} is not {_kind_words(kind)}'))
        if 'in' in c and not any(_key(value) == _key(v) for v in c['in']):
            out.append(('in', f'{shown} is not one of ' + ', '.join(_shown(v, labels) for v in c['in'])))
        text = _text(value) if not isinstance(value, ox.BlankNode) else None
        if 'pattern' in c and text is not None:
            flags = 0
            if 'i' in (c.get('flags') or ''):
                flags |= re.IGNORECASE
            try:
                if not re.search(_text(c['pattern']), text, flags):
                    out.append(('pattern', f'{shown} does not match {_text(c["pattern"])}'))
            except re.error:
                pass
        if 'minLength' in c and text is not None and len(text) < _int(c['minLength']):
            out.append(('minLength', f'{shown} is shorter than {_int(c["minLength"])} characters'))
        if 'maxLength' in c and text is not None and len(text) > _int(c['maxLength']):
            out.append(('maxLength', f'{shown} is longer than {_int(c["maxLength"])} characters'))
        for name, test, words in (('minInclusive', lambda v, b: v >= b, 'at least'), ('maxInclusive', lambda v, b: v <= b, 'at most'),
                                  ('minExclusive', lambda v, b: v > b, 'more than'), ('maxExclusive', lambda v, b: v < b, 'less than')):
            if name in c:
                bound, number = _number(c[name]), _number(value)
                if bound is not None and (number is None or not test(number, bound)):
                    out.append((name, f'{shown} is not {words} {_text(c[name])}'))
        for node in c.get('node', []):
            if not self._meets(node, value, depth):
                out.append(('node', f'{shown} does not meet {self._name(node, labels)}'))
        if 'and' in c and not all(self._meets(n, value, depth) for n in c['and']):
            out.append(('and', f'{shown} does not meet all of its rules'))
        if 'or' in c and not any(self._meets(n, value, depth) for n in c['or']):
            out.append(('or', f'{shown} meets none of the choices'))
        for node in c.get('not', []):
            if self._meets(node, value, depth):
                out.append(('not', f'{shown} meets {self._name(node, labels)}, which it must not'))
        if 'xone' in c:
            met = sum(1 for n in c['xone'] if self._meets(n, value, depth))
            if met != 1:
                out.append(('xone', f'{shown} meets {met} of the choices, not exactly one'))
        return out


def _below(v, w, equal: bool) -> bool:
    """Whether v is less than w (or equal, when allowed). Numbers compare as numbers; other values of one datatype as
    text, which orders dates and times written in the same form; anything else cannot be compared, which fails."""
    if not (isinstance(v, ox.Literal) and isinstance(w, ox.Literal)):
        return False
    a, b = _number(v), _number(w)
    if a is None or b is None:
        if (v.datatype.value if v.datatype else '') != (w.datatype.value if w.datatype else ''):
            return False
        a, b = v.value, w.value
    return a <= b if equal else a < b


def _int(node) -> int:
    try:
        return int(_text(node))
    except ValueError:
        return 0


def _number(node):
    if not isinstance(node, ox.Literal):
        return None
    try:
        return float(node.value)
    except ValueError:
        return None


def _well_formed(value, datatype: str) -> bool:
    if not isinstance(value, ox.Literal):
        return False
    text = value.value
    if datatype in NUMERIC:
        return _number(value) is not None and (datatype not in (XSD + 'integer', XSD + 'int', XSD + 'long') or re.fullmatch(r'[+-]?\d+', text))
    if datatype == XSD + 'boolean':
        return text in ('true', 'false', '1', '0')
    if datatype == XSD + 'date':
        return re.fullmatch(r'-?\d{4,}-\d{2}-\d{2}(Z|[+-]\d{2}:\d{2})?', text) is not None
    if datatype == XSD + 'dateTime':
        return re.fullmatch(r'-?\d{4,}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})?', text) is not None
    return True


def _kind_words(kind: str) -> str:
    return {'IRI': 'a link', 'BlankNode': 'a nested description', 'Literal': 'a value', 'BlankNodeOrIRI': 'a link or a nested description',
            'BlankNodeOrLiteral': 'a value or a nested description', 'IRIOrLiteral': 'a link or a value'}.get(kind, kind)


def _shown(node, labels) -> str:
    if isinstance(node, ox.NamedNode):
        return labels(node.value)
    if isinstance(node, ox.Literal):
        return f'"{node.value}"'
    return 'a nested description'


def rules_for(index, shape_store=None) -> Rules:
    """The rules of an index, read once and kept with it."""
    kept = getattr(index, '_rules', None)
    if kept is None:
        kept = index._rules = Rules([index.store] + ([shape_store] if shape_store is not None else []))
    return kept


def labeller(index):
    def label(iri: str) -> str:
        row = index.db.execute('SELECT label FROM terms WHERE iri = ?', (iri,)).fetchone()
        return row[0] if row else local_name(iri)
    return label


def check(index, iri: str, shape_store=None) -> dict:
    return rules_for(index, shape_store).check(iri, labeller(index))


def summary(index, shape_store=None, limit: int = ITEM_LIMIT) -> dict:
    """The data checked against the rules, item by item in label order: how many were checked, how many meet every rule
    that applies, how many have no rule that applies, and the first items that do not meet one, with their problems."""
    kept = getattr(index, '_summary', None)
    if kept is not None:
        return kept
    rules = rules_for(index, shape_store)
    label = labeller(index)
    total = index.db.execute("SELECT count(*) FROM terms WHERE layer = 'data' AND out_degree > 0").fetchone()[0]
    rows = index.db.execute("SELECT iri, label FROM terms WHERE layer = 'data' AND out_degree > 0 ORDER BY rank LIMIT ?", (limit,)).fetchall()
    meets, without, warned, failing, problems = 0, 0, 0, [], defaultdict(int)
    for iri, name in rows:
        result = rules.check(iri, label)
        if not result['rules']:
            without += 1
        elif result['conforms']:
            meets += 1
            warned += 1 if result['warnings'] else 0
        else:
            for p in result['problems']:
                if p['severity'] != 'Violation':
                    continue
                problems[f'{label(p["path"]) + ": " if p["path"] else ""}{FAILED.get(p["constraint"], p["constraint"])}'] += 1
            if len(failing) < FAIL_LIMIT:
                failing.append({'iri': iri, 'label': name,
                                'problems': [p['message'] for p in result['problems'] if p['severity'] == 'Violation'][:5]})
    index._summary = {'items': total, 'checked': len(rows), 'conforming': meets, 'with_warnings': warned, 'without_rules': without,
                      'failing': len(rows) - meets - without, 'examples': failing,
                      'commonest': [{'rule': k, 'count': v} for k, v in sorted(problems.items(), key=lambda kv: -kv[1])[:20]],
                      'complete': len(rows) == total}
    return index._summary
