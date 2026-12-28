"""Editing the items of data as items, through the data's own owner (spec 002 I-01 to I-09, change 030).

An item is a named term in the data layer. Its form is built from the SHACL property shapes that apply to its classes,
found as the rules check finds them (conform.Rules), so ProntoView holds nothing about a field itself. A change to an
item is a change set: statements to add and to remove, each with an IRI subject and predicate, stated against the
revision of the source it was read at. Before a change set leaves ProntoView, the item as it would be after the change
is checked with the same checker as V-16; a violation blocks it.

Where a data authoring service is named for the source, the change set is sent to it as JSON by ProntoView's own small
interface (docs/data-authoring.md, docs/data-authoring.schema.json) and the service decides: applied, proposed or
refused. Where none is named and the source is the person's own file opened with --edit, the
change set is applied to the file as editing.EditableFile applies any change, each statement in the graph it belongs to.

The page and the MCP server both call Session.item_change, which calls the functions here, so the same edit makes the
same change set and the same bytes on the wire whichever way it is made.
"""
from __future__ import annotations

from collections import Counter
import copy
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

import pyoxigraph as ox

from . import conform, editing, notation, views
from .index import COMMON, OWL, RDF, RDFS, SCHEMA_PREDICATES, SH, TYPE, local_name, namespace_of, natural_key, node_of

INTERFACE = 'prontoview-data-authoring/1'
XSD = 'http://www.w3.org/2001/XMLSchema#'
LANG_STRING = RDF + 'langString'
TEXT_LIMIT = 2000           # the most characters of a service's words that are shown
ANSWER_LIMIT = 64 * 1024    # the most bytes of a service's answer that are read
TOKEN_ENV = 'PRONTOVIEW_DATA_TOKEN'
KINDS = {XSD + 'string': 'text', LANG_STRING: 'text', XSD + 'integer': 'whole', XSD + 'int': 'whole', XSD + 'long': 'whole',
         XSD + 'nonNegativeInteger': 'whole', XSD + 'positiveInteger': 'whole', XSD + 'decimal': 'number', XSD + 'double': 'number',
         XSD + 'float': 'number', XSD + 'date': 'date', XSD + 'dateTime': 'datetime', XSD + 'boolean': 'boolean', XSD + 'anyURI': 'web'}
GRAPHED = tuple(editing.GRAPHED)


class Blocked(editing.EditError):
    """A change that breaks a violation-level rule: it is not sent. Carries every problem, in the rule's words."""

    def __init__(self, problems: list[dict]):
        self.problems = problems
        words = '; '.join(p['message'] for p in problems if p['severity'] == 'Violation')
        super().__init__(f'The change breaks the rules, so it was not sent: {words}')


# The store as it would be after a change: the rules read it through this, so nothing is written to check a change.
class Overlay:
    def __init__(self, store, add: list[ox.Quad], remove: list[ox.Quad]):
        self.store = store
        self.add = add
        self.gone = {(q.subject, q.predicate, q.object, q.graph_name) for q in remove}

    def quads_for_pattern(self, subject=None, predicate=None, obj=None, graph=None):
        for q in self.store.quads_for_pattern(subject, predicate, obj, graph):
            if (q.subject, q.predicate, q.object, q.graph_name) not in self.gone:
                yield q
        for q in self.add:
            if ((subject is None or q.subject == subject) and (predicate is None or q.predicate == predicate)
                    and (obj is None or q.object == obj) and (graph is None or q.graph_name == graph)):
                yield q


def _part(term) -> dict:
    out = editing.as_json(ox.Triple(ox.NamedNode('urn:x'), ox.NamedNode('urn:x'), term))['object']
    return out


def _key(term) -> str:
    """How a value is written in a form and in `values`: an IRI as itself, a literal as its text."""
    return term.value if isinstance(term, (ox.NamedNode, ox.Literal)) else str(term)


def _hidden(index, term) -> bool:
    """Whether a value is a blank node that is no term of its own, such as the start of a list."""
    return isinstance(term, ox.BlankNode) and index.term_id(str(term)) is None


def _labels(index):
    label = conform.labeller(index)
    return lambda iri: label(iri)


def _rules(index, shape_store):
    return conform.rules_for(index, shape_store)


def _classes(index, iri: str) -> list[str]:
    return sorted({q.object.value for q in index.store.quads_for_pattern(node_of(iri), ox.NamedNode(TYPE), None, None)
                   if isinstance(q.object, ox.NamedNode)})


def fields(index, shape_store, classes) -> list[dict]:
    """One field per property shape that applies to things of these classes, merged by path, in sh:order then label."""
    rules, label = _rules(index, shape_store), _labels(index)
    applying = []
    for c in sorted(rules.above(classes)):
        for shape in rules.by_class.get(c, ()):
            if shape not in applying:
                applying.append(shape)
    merged: dict[tuple[str, bool], dict] = {}
    for shape in applying:
        for prop in shape['properties']:
            if prop['path'] is None:
                continue
            c = prop['constraints']
            key = (prop['path'], prop['inverse'])
            field = merged.setdefault(key, {
                'path': prop['path'], 'label': prop['name'] or label(prop['path']), 'description': prop['description'],
                'order': prop['order'], 'read_only': prop['inverse'], 'inverse': prop['inverse'], 'required': False, 'single': False,
                'datatype': None, 'class': None, 'class_label': None, 'choices': None, 'pattern': None, 'language': None,
                'kind': 'any', 'severity': prop['severity'], 'classes': None, 'placeholders': None})
            if field['order'] is None and prop['order'] is not None:
                field['order'] = prop['order']
            if not field['description'] and prop['description']:
                field['description'] = prop['description']
            if 'minCount' in c and conform._int(c['minCount']) >= 1 and prop['severity'] == 'Violation':
                field['required'] = True
            if 'maxCount' in c and conform._int(c['maxCount']) == 1:
                field['single'] = True
            if isinstance(c.get('datatype'), ox.NamedNode) and not field['datatype']:
                field['datatype'] = c['datatype'].value
            if isinstance(c.get('class'), ox.NamedNode) and not field['class']:
                field['class'], field['class_label'] = c['class'].value, label(c['class'].value)
            if 'in' in c and field['choices'] is None:
                field['choices'] = [{'key': _key(v), 'label': label(v.value) if isinstance(v, ox.NamedNode) else _key(v), 'value': _part(v)}
                                    for v in c['in'] if not isinstance(v, ox.BlankNode)]
            if 'pattern' in c and not field['pattern']:
                field['pattern'] = conform._text(c['pattern'])
            if isinstance(c.get('nodeKind'), ox.NamedNode) and c['nodeKind'].value == SH + 'IRI' and field['kind'] == 'any':
                field['kind'] = 'link'
            if 'or' in c and not field['class'] and field['choices'] is None:
                found = _references(rules, c['or'])
                if found:
                    classes, placeholders = found
                    field['class'], field['class_label'] = classes[0], label(classes[0])
                    field['classes'] = [{'iri': k, 'label': label(k)} for k in classes]
                    field['placeholders'] = [{'key': _key(v), 'label': _key(v), 'value': _part(v)} for v in placeholders]
    for field in merged.values():
        if field['choices'] is not None:
            field['kind'] = 'choice'
        elif field['class']:
            field['kind'] = 'link'
        elif field['datatype']:
            field['kind'] = KINDS.get(field['datatype'], 'text')
        elif field['kind'] == 'any':
            field['kind'] = 'text'
    return sorted(merged.values(), key=lambda f: (f['order'] is None, f['order'] or 0, f['label'].lower(), f['path']))


def _references(rules, alternatives, depth: int = 0):
    """When every alternative of an sh:or is an item of some class, or one stated value (sh:hasValue), such as the word
    'unknown' kept until a reference is known: the classes and the stated values, in order. Otherwise None, and the field
    is read as it was. An alternative may itself name a node shape (sh:node) whose rule is another such sh:or."""
    if depth > 4:
        return None
    classes, placeholders = [], []
    for node in alternatives:
        own = rules._constraints(node)[0]
        inner = [n for n in own.get('node', [])]
        if isinstance(own.get('class'), ox.NamedNode):
            classes.append(own['class'].value)
        elif 'hasValue' in own and not isinstance(own['hasValue'], ox.BlankNode):
            placeholders.append(own['hasValue'])
        elif 'or' in own:
            found = _references(rules, own['or'], depth + 1)
            if not found:
                return None
            classes += found[0]; placeholders += found[1]
        elif len(inner) == 1:
            found = _references(rules, [inner[0]], depth + 1)
            if not found:
                return None
            classes += found[0]; placeholders += found[1]
        else:
            return None
    if not classes:
        return None
    return list(dict.fromkeys(classes)), list(dict.fromkeys(placeholders))


def form(index, shape_store, iri: str | None = None, of_class: str | None = None) -> dict:
    """The form for an item (its fields with their present values, and its other statements), or the empty form for a
    new item of one class. Raises KeyError for an IRI that names no item and ValueError for a class with no rules."""
    label = _labels(index)
    if iri:
        if index.term_id(iri) is None:
            raise KeyError(iri)
        classes = _classes(index, iri)
    elif of_class:
        if index.term_id(of_class) is None:
            raise KeyError(of_class)
        classes = [of_class]
    else:
        raise ValueError('Name an item by its IRI, or a class to add an item of')
    found = fields(index, shape_store, classes)
    paths = {f['path'] for f in found if not f['inverse']}
    other = []
    focus = node_of(iri) if iri else None
    for f in found:
        f['values'] = []
        if focus is None:
            continue
        if f['inverse']:
            terms = [q.subject for q in index.store.quads_for_pattern(None, ox.NamedNode(f['path']), focus, None)]
        else:
            terms = [q.object for q in index.store.quads_for_pattern(focus, ox.NamedNode(f['path']), None, None)]
        seen = set()
        for term in terms:
            if _hidden(index, term) or _key(term) in seen:
                continue
            seen.add(_key(term))
            f['values'].append({'key': _key(term), 'label': _key(term) if isinstance(term, ox.Literal) else label(_key(term))})
            if isinstance(term, ox.Literal) and term.language and not f['language']:
                f['language'] = term.language
    if focus is not None:
        for q in index.store.quads_for_pattern(focus, None, None, None):
            if q.predicate.value in paths or q.predicate.value == TYPE:
                continue
            statement = editing.as_json(ox.Triple(q.subject, q.predicate, q.object))
            other.append({'statement': statement, 'predicate_label': label(q.predicate.value),
                          'label': _key(q.object) if isinstance(q.object, ox.Literal) else label(_key(q.object)),
                          'editable': not _hidden(index, q.object)})
        other.sort(key=lambda o: (o['predicate_label'].lower(), o['label']))
    out = {'item': iri, 'new': not iri, 'classes': [{'iri': c, 'label': label(c)} for c in classes], 'fields': found, 'other': other}
    if not iri:
        out['namespace'] = _namespace_for(index, of_class)
    return out


def _namespace_for(index, of_class: str) -> str:
    """Where a new item of a class is named, as the page first suggests it: beside the class's other items, else beside
    any item of the data, else nowhere (the person types it)."""
    for q in index.store.quads_for_pattern(None, ox.NamedNode(TYPE), ox.NamedNode(of_class), None):
        if isinstance(q.subject, ox.NamedNode):
            return namespace_of(q.subject.value)
    row = index.db.execute("SELECT iri FROM terms WHERE layer = 'data' AND out_degree > 0 ORDER BY rank LIMIT 1").fetchone()
    return namespace_of(row[0]) if row else ''


def _term_for(field: dict, text: str):
    """A field's value as a statement's object: the person's text read as the field's kind of value."""
    try:
        if field['kind'] == 'choice':
            for choice in field['choices']:
                if choice['key'] == text:
                    value = choice['value']
                    return ox.NamedNode(value['iri']) if 'iri' in value else editing._term(value, 'object')
            # Outside the list: made as the list's own kind of value, so the rule says, in its words, that it is not allowed.
            first = field['choices'][0]['value'] if field['choices'] else {'value': ''}
            if 'iri' in first:
                return ox.NamedNode(text)
            return editing._term({k: v for k, v in first.items() if k != 'value'} | {'value': text}, 'object')
        if field['kind'] == 'link':
            for placeholder in field.get('placeholders') or ():
                if placeholder['key'] == text:
                    value = placeholder['value']
                    return ox.NamedNode(value['iri']) if 'iri' in value else editing._term(value, 'object')
            return node_of(text)
        datatype = field['datatype']
        if datatype in (None, XSD + 'string'):
            return ox.Literal(text, language=field['language']) if field['language'] else ox.Literal(text)
        if datatype == LANG_STRING:
            return ox.Literal(text, language=field['language'] or 'en')
        return ox.Literal(text, datatype=ox.NamedNode(datatype))
    except (ValueError, TypeError, editing.EditError):
        raise editing.EditError(f'{field["label"]}: {text!r} is not a web address (IRI)') from None


def _graph_of_item(index, iri: str, of_class: str | None):
    """The graph a new statement about an item goes in: the graph of its type statement, or for a new item the graph
    that holds most items of its class. The default graph when there is none."""
    if not of_class:
        for q in index.store.quads_for_pattern(node_of(iri), ox.NamedNode(TYPE), None, None):
            return q.graph_name
        for q in index.store.quads_for_pattern(node_of(iri), None, None, None):
            return q.graph_name
        return ox.DefaultGraph()
    counts = Counter()
    for n, q in enumerate(index.store.quads_for_pattern(None, ox.NamedNode(TYPE), ox.NamedNode(of_class), None)):
        if n >= 5000:
            break
        counts[q.graph_name] += 1
    return counts.most_common(1)[0][0] if counts else ox.DefaultGraph()


def change_set(index, shape_store, iri: str, values: dict, add: list, remove: list, of_class: str | None = None,
               graphs: bool = False) -> tuple[list[ox.Quad], list[ox.Quad], list[dict]]:
    """The statements to add and to remove for one edit of an item (or the making of a new one), and the item's fields.
    `values` maps a field's property to the whole list of values it should have; a field left out is left as it is."""
    if not isinstance(values, dict) or not isinstance(add, list) or not isinstance(remove, list):
        raise editing.EditError('values is an object of lists of text; add and remove are lists of statements')
    try:
        focus = node_of(iri)
    except (ValueError, TypeError):
        raise editing.EditError(f'{iri!r} is not an IRI') from None
    exists = next(iter(index.store.quads_for_pattern(focus, None, None, None)), None) is not None
    if of_class:
        if exists:
            raise editing.EditError(f'{iri} is already used in this source; choose another address for the new item')
        classes = [of_class]
    else:
        if not exists:
            raise KeyError(iri)
        classes = _classes(index, iri)
    found = fields(index, shape_store, classes)
    by_path = {f['path']: f for f in found if not f['read_only']}
    unknown = sorted(set(values) - set(by_path))
    if unknown:
        raise editing.EditError('The rules state no field for ' + ', '.join(unknown) + ', so it cannot be changed in the form')
    graph = _graph_of_item(index, iri, of_class) if graphs else ox.DefaultGraph()
    adding: list[ox.Quad] = []
    removing: list[ox.Quad] = []
    if of_class:
        adding.append(ox.Quad(focus, ox.NamedNode(TYPE), ox.NamedNode(of_class), graph))
    for path, given in values.items():
        if not isinstance(given, list) or not all(isinstance(v, str) for v in given):
            raise editing.EditError(f'Give the values of {by_path[path]["label"]} as a list of text')
        field = by_path[path]
        wanted = list(dict.fromkeys(_term_for(field, v.strip()) for v in given if v.strip()))
        present = [q for q in index.store.quads_for_pattern(focus, ox.NamedNode(path), None, None) if not _hidden(index, q.object)]
        have = {q.object for q in present}
        removing += [q for q in present if q.object not in wanted]
        adding += [ox.Quad(focus, ox.NamedNode(path), term, graph) for term in wanted if term not in have]
    shaped = set(by_path) | {f['path'] for f in found}
    for given, into in ((add, adding), (remove, removing)):
        for item in given:
            triple = editing.statement(item)
            if triple.subject != focus:
                raise editing.EditError('A plain statement in an item\'s change must be about the item itself')
            if triple.predicate.value in shaped or triple.predicate.value == TYPE:
                raise editing.EditError(f'{local_name(triple.predicate.value)} has a field of its own; change it there')
            if into is removing:
                held = list(index.store.quads_for_pattern(triple.subject, triple.predicate, triple.object, None))
                if not held:
                    raise editing.EditError('Not in the source, so it cannot be removed: '
                                            f'{local_name(triple.predicate.value)} {_key(triple.object)}')
                removing += held
            else:
                if next(iter(index.store.quads_for_pattern(triple.subject, triple.predicate, triple.object, None)), None) is not None:
                    raise editing.EditError(f'Already in the source: {local_name(triple.predicate.value)} {_key(triple.object)}')
                adding.append(ox.Quad(triple.subject, triple.predicate, triple.object, graph))
    if not adding and not removing:
        raise editing.EditError('The change adds and removes nothing')
    return list(dict.fromkeys(adding)), list(dict.fromkeys(removing)), found


def offered(index, most: int = 2_000) -> dict:
    """What a form that edits a graph can offer (spec 017 GF-06): each property the data uses or the ontology defines, with
    whether it leads to a thing or to a value and of what datatype, and each class."""
    db, store = index.db, index.store
    named = lambda ids: db.execute(f"SELECT iri, label FROM terms WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()  # noqa: E731
    of_kinds = lambda kinds: db.execute(f"SELECT iri, label FROM terms WHERE layer = 'ontology' AND kind IN ({','.join('?' * len(kinds))}) "  # noqa: E731
                                        'ORDER BY rank LIMIT ?', (*kinds, most)).fetchall()
    # The index lists the data's own properties; one from a vocabulary any file may use, such as foaf:name, is found here.
    spaces = [c for c in COMMON if c not in (RDF, OWL, SH, XSD)]
    common = {(iri, label) for space in spaces for iri, label in db.execute('SELECT iri, label FROM terms WHERE namespace = ? LIMIT ?', (space, most))
              if iri not in SCHEMA_PREDICATES and next(iter(store.quads_for_pattern(None, ox.NamedNode(iri), None, None)), None)}
    properties = []
    for iri, label in sorted({*common, *named(index.info.get('data_properties', [])[:most]), *of_kinds(tuple(notation.PROPERTY_TYPES))}, key=lambda r: (natural_key(r[1]), r[0])):
        if iri.startswith((RDF, SH)):
            continue
        p = ox.NamedNode(iri)
        used = next((q.object for q in store.quads_for_pattern(None, p, None, None)), None)
        types = {q.object.value for q in store.quads_for_pattern(p, ox.NamedNode(TYPE), None, None) if isinstance(q.object, ox.NamedNode)}
        declared = next((q.object.value for q in store.quads_for_pattern(p, ox.NamedNode(RDFS + 'range'), None, None) if isinstance(q.object, ox.NamedNode)), None)
        value = types & {OWL + 'DatatypeProperty'} or not types & {OWL + 'ObjectProperty'} and (
            isinstance(used, ox.Literal) or used is None and (declared or '').startswith(XSD))
        link = not value and (types & {OWL + 'ObjectProperty'} or used is not None)
        datatype = (declared if (declared or '').startswith(XSD) else used.datatype.value if isinstance(used, ox.Literal) and not used.language else None)
        properties.append({'iri': iri, 'label': label, 'leads_to': 'value' if value else 'thing' if link else None, 'datatype': datatype if value else None})
    classes = {(c['iri'], c['label']) for c in views.mapping(index)['classes']} | set(of_kinds(tuple(views.CLASSES)))
    return {'properties': properties, 'classes': [{'iri': i, 'label': name} for i, name in sorted(classes, key=lambda r: (natural_key(r[1]), r[0]))]}


def removal(index, iri: str, graphed_file: bool, predicate: str = '', value: str = '') -> dict:
    """The statements that go when a node goes, or when one relationship of it does (spec 017 GF-07): what is said of it,
    what leads to it from other nodes, and what is said of the things with no name that nothing else leads to. A list
    that names it is left as it is and counted."""
    store, here = index.store, node_of(iri)
    if predicate:
        first = list(store.quads_for_pattern(here, ox.NamedNode(predicate), node_of(value), None))
        if not first:
            raise KeyError(value)
        leading, listed = [], 0
    else:
        first = list(store.quads_for_pattern(here, None, None, None))
        into = [q for q in store.quads_for_pattern(None, None, here, None) if q.subject != here]
        leading = [q for q in into if q.predicate.value not in (RDF + 'first', RDF + 'rest')]
        listed = len(into) - len(leading)
    gone = set(first) | set(leading)
    within, queue = [], [q.object for q in first if isinstance(q.object, ox.BlankNode) and q.object != here]
    while queue:
        thing = queue.pop()
        if any(q not in gone for q in store.quads_for_pattern(None, None, thing, None)):
            continue
        for q in store.quads_for_pattern(thing, None, None, None):
            if q not in gone:
                gone.add(q)
                within.append(q)
                if isinstance(q.object, ox.BlankNode):
                    queue.append(q.object)
    return {'remove': [editing.as_json(q, graphed_file) for q in first + leading + within], 'about': len(first), 'leading': len(leading),
            'within': len(within), 'listed': listed}


def check(index, shape_store, iri: str, adding: list[ox.Quad], removing: list[ox.Quad]) -> dict:
    """The item as it would be after the change, checked against every rule that applies, with the V-16 checker."""
    base = _rules(index, shape_store)
    after = copy.copy(base)
    after.stores = [Overlay(index.store, adding, removing)] + base.stores[1:]
    return after.check(iri, _labels(index))


def wire(quad: ox.Quad) -> dict:
    """A statement as the interface writes it, naming its graph when it is in a named graph."""
    out = editing.as_json(ox.Triple(quad.subject, quad.predicate, quad.object))
    if isinstance(quad.graph_name, ox.NamedNode):
        out['graph'] = {'iri': quad.graph_name.value}
    return out


def request(source: str, revision: str, iri: str, new: bool, note: str, adding, removing) -> dict:
    """The change set as the interface's request: statements sorted, so the same edit is always the same request."""
    order = lambda s: json.dumps(s, sort_keys=True, ensure_ascii=False)  # noqa: E731
    return {'interface': INTERFACE, 'source': source, 'revision': revision, 'item': iri, 'new': bool(new),
            'note': str(note or '')[:500], 'add': sorted((wire(q) for q in adding), key=order),
            'remove': sorted((wire(q) for q in removing), key=order)}


def encode(body: dict) -> bytes:
    """The request's bytes: sorted keys, no spaces, UTF-8. The page and MCP both send exactly these."""
    return json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise URLError('a data authoring service may not redirect')


class DataService:
    """A data authoring service named by the person or host for one data source. Never read from a source."""

    def __init__(self, address: str):
        url = urlsplit(str(address or ''))
        if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.fragment:
            raise ValueError('Give a data authoring service as an http or https address without credentials')
        if url.scheme == 'http' and url.hostname not in ('127.0.0.1', 'localhost', '::1'):
            raise ValueError('Use https for a data authoring service that is not on this machine')
        self.address = str(address)

    def send(self, body: bytes) -> tuple[dict | None, str | None]:
        """(the service's answer, or None with ProntoView's reason why it has none)."""
        headers = {'Content-Type': 'application/json', 'Accept': 'application/json', 'X-ProntoView-Interface': INTERFACE}
        token = os.environ.get(TOKEN_ENV, '')
        if token:
            headers['Authorization'] = 'Bearer ' + token
        try:
            with build_opener(_NoRedirect).open(Request(self.address, data=body, method='POST', headers=headers), timeout=60) as response:
                raw = response.read(ANSWER_LIMIT + 1)
        except HTTPError as exc:
            raw = exc.read(ANSWER_LIMIT + 1)
            if not raw:
                return None, f'The data authoring service answered {exc.code} and said nothing'
        except (URLError, OSError) as exc:
            return None, f'The data authoring service cannot be reached: {getattr(exc, "reason", exc)}'
        if len(raw) > ANSWER_LIMIT:
            return None, 'The data authoring service gave an answer too long to read'
        try:
            answer = json.loads(raw)
        except ValueError:
            return None, 'The data authoring service gave an answer that is not JSON'
        return read_answer(answer)


def read_answer(answer) -> tuple[dict | None, str | None]:
    """The answer, when it is one the interface allows; its text cut to what is shown."""
    need = {'applied': ('revision',), 'proposed': ('reference', 'approver'), 'refused': ('reason',)}
    if not isinstance(answer, dict) or answer.get('outcome') not in need:
        return None, 'The data authoring service gave an answer with no outcome ProntoView knows (applied, proposed or refused)'
    outcome = answer['outcome']
    kept = {'outcome': outcome}
    for key in need[outcome] + ('message',):
        value = answer.get(key)
        if value is None and key == 'message':
            continue
        if not isinstance(value, str) or not value.strip():
            return None, f'The data authoring service answered {outcome} without {key}'
        kept[key] = value[:TEXT_LIMIT]
    return kept, None


def graphed(path) -> bool:
    return path is not None and str(path).lower().endswith(GRAPHED)
