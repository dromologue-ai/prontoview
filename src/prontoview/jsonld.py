"""A change to a JSON-LD file written into the file's own text, so that every byte the change does not concern stays.

JSON-LD is JSON whose keys and values mean what its @context says, and one graph can be laid out in many ways: things
inside one another, short names, lists of graphs. Writing the statements out afresh would keep what the file says and
lose all of that, so a file is only ever cut and added to here. A change that this module cannot place is refused.

It never works out for itself what a key or a value means. It asks the parser: the file is read once with a mark on each
thing, which tells the name and graph of every object in the text, and a key with its value is read in a small document
that has the same context, which tells the statement it makes. The caller reads the result back and compares it with
the statements wanted before it is used.
"""
from __future__ import annotations

import json
import re

import pyoxigraph as ox

from . import editing
from .patch import CannotPatch

MARK, SELF, INNER = 'urn:prontoview:mark', 'urn:prontoview:self:', 'urn:prontoview:inner:'
_SCALAR = re.compile(r'"(?:[^"\\\x00-\x1f]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null')
_SPACE = re.compile(r'[ \t\r\n]*')
_MAPS = {'@language', '@index', '@id', '@type', '@graph'}     # containers whose keys are data, not properties
XSD = 'http://www.w3.org/2001/XMLSchema#'


class _Json:
    """One JSON value and where it stands. An object's parts are (key, place of the key, value); a list's are values."""

    def __init__(self, kind: str, start: int):
        self.kind, self.start, self.end, self.parts, self.value = kind, start, start, [], None

    def get(self, key: str):
        return next((v for k, _, v in self.parts if k == key), None)


def _read(text: str) -> _Json:
    def space(at):
        return _SPACE.match(text, at).end()

    def value(at, depth):
        if depth > 200:
            raise CannotPatch('the file is nested too deeply')
        at = space(at)
        head = text[at:at + 1]
        if head not in ('{', '['):
            match = _SCALAR.match(text, at)
            if not match:
                raise CannotPatch(f'the text at character {at} is not understood')
            out = _Json('scalar', at)
            out.end, out.value = match.end(), json.loads(match.group())
            return out
        out, close = _Json('object' if head == '{' else 'array', at), '}' if head == '{' else ']'
        at = space(at + 1)
        while text[at:at + 1] != close:
            if out.parts:
                if text[at:at + 1] != ',':
                    raise CannotPatch(f'a comma is missing at character {at}')
                at = space(at + 1)
            if head == '{':
                key = value(at, depth + 1)
                colon = space(key.end)
                if not isinstance(key.value, str) or text[colon:colon + 1] != ':':
                    raise CannotPatch(f'a key is missing at character {at}')
                inner = value(colon + 1, depth + 1)
                out.parts.append((key.value, key.start, inner))
            else:
                inner = value(at, depth + 1)
                out.parts.append(inner)
            at = space(inner.end)
        out.end = at + 1
        return out
    start = 1 if text.startswith('\ufeff') else 0
    out = value(start, 0)
    if space(out.end) != len(text):
        raise CannotPatch('there is more after the end of the file')
    return out


class _Context:
    """The @context entries in force at a place, and what the parser says a key and a value there mean."""

    def __init__(self, texts: tuple[str, ...], base: str):
        self.texts, self.base = texts, base
        self.head = '{"@context":[' + ','.join(texts) + '],"@graph":['
        self.defined: dict[str, object] = {}
        self.vocabulary = ''

        def gather(entry):
            if isinstance(entry, list):
                for one in entry:
                    gather(one)
            elif entry is None:
                self.defined.clear()
                self.vocabulary = ''
            elif isinstance(entry, dict):
                self.vocabulary = entry.get('@vocab') or self.vocabulary
                self.defined.update({k: v for k, v in entry.items() if not k.startswith('@')})
        for text in texts:
            gather(json.loads(text))
        self._terms: dict[str, str] | None = None

    def keyword(self, key: str) -> str:
        """The JSON-LD keyword a key stands for, or nothing."""
        meant = self.defined.get(key, key)
        meant = meant.get('@id', '') if isinstance(meant, dict) else meant
        return meant if isinstance(meant, str) and meant.startswith('@') else ''

    def container(self, key: str) -> set:
        meant = self.defined.get(key)
        found = meant.get('@container') if isinstance(meant, dict) else None
        return set(found if isinstance(found, list) else [found] if found else [])

    def closed(self, key: str) -> bool:
        """Whether what stands under a key is not a plain value, a thing or a list of them."""
        meant = self.defined.get(key)
        return bool(self.container(key) & _MAPS) or isinstance(meant, dict) and (meant.get('@type') == '@json' or '@reverse' in meant)

    def meanings(self, pairs: list[tuple[str, str]]) -> list[list[tuple]]:
        """The (predicate, object) pairs that each key and value, given as JSON text, make about one thing."""
        def ask(some):
            body = ','.join(f'{{"@id":"{SELF}{i}",{json.dumps(k)}:{v}}}' for i, (k, v) in enumerate(some))
            out = [[] for _ in some]
            whose = {}
            for q in ox.parse((self.head + body + ']}').encode(), format=ox.RdfFormat.JSON_LD, base_iri=self.base):
                name = q.subject.value
                at = int(name[len(SELF):]) if isinstance(q.subject, ox.NamedNode) and name.startswith(SELF) else whose.get(q.subject)
                if at is None:
                    raise ValueError('a statement about something else')
                out[at].append((q.predicate, q.object) if q.subject not in whose else (None, q.object))
                if isinstance(q.object, ox.BlankNode):
                    whose[q.object] = at
            return out
        if not pairs:
            return []
        try:
            return ask(pairs)
        except (SyntaxError, ValueError):
            if len(pairs) == 1:
                return [[]]
            return [self.meanings([pair])[0] for pair in pairs]

    def terms(self) -> dict[str, str]:
        """Each short name the context defines, with the address it stands for."""
        if self._terms is None:
            names = [k for k in self.defined if not self.keyword(k)]
            told = self.meanings([(k, '"x"') for k in names])
            self._terms = {k: pairs[0][0].value for k, pairs in zip(names, told) if len(pairs) == 1 and pairs[0][0]}
        return self._terms

    def short(self, iri: str) -> list[str]:
        """The ways an address might be written here, the shortest first; the parser has the last word on each."""
        out = [k for k, v in self.terms().items() if v == iri]
        if self.vocabulary and iri.startswith(self.vocabulary) and len(iri) > len(self.vocabulary):
            out.append(iri[len(self.vocabulary):])
        for k, v in self.defined.items():
            v = v.get('@id') if isinstance(v, dict) else v
            if isinstance(v, str) and v and iri.startswith(v) and len(iri) > len(v):
                out.append(f'{k}:{iri[len(v):]}')
        return [*out, iri]


class _Thing:
    """An object in the text that stands for a thing in the graph."""

    def __init__(self, at: int, json_: _Json, context: _Context, holder: _Json | None):
        self.at, self.json, self.context, self.holder = at, json_, context, holder
        self.term = self.graph = None
        self.drop: set[int] = set()         # which of its keys go
        self.new: list[tuple[str, str]] = []    # keys that are added, with their text
        self.values: dict[int, _Values] = {}


class _Values:
    """What stands under one key: each value with the statements it makes."""

    def __init__(self, key: str, whole: _Json, items: list, mapped: bool):
        self.key, self.whole, self.items, self.mapped = key, whole, items, mapped   # mapped: a value for each language
        self.told: list[list[tuple]] = []
        self.drop: set[int] = set()
        self.add: list[str] = []


class _Document:
    def __init__(self, text: str, base: str):
        self.text, self.base = text, base
        self.root = _read(text)
        self.things: list[_Thing] = []
        self.at: dict[int, _Thing] = {}
        self.contexts: dict[tuple, _Context] = {}
        self.homes: list[tuple[_Thing | None, _Json, _Context]] = []     # lists that hold the things of a graph
        self.edits: list[tuple[int, int, str]] = []
        self.marks: list[tuple[int, str]] = []
        self._walk(self.root, self._context(()), None, True)

    def _context(self, texts: tuple) -> _Context:
        if texts not in self.contexts:
            self.contexts[texts] = _Context(texts, self.base)
        return self.contexts[texts]

    def _under(self, thing: _Json, context: _Context) -> _Context:
        own = thing.get('@context')
        return self._context(context.texts + (self.text[own.start:own.end],)) if own else context

    def _walk(self, value: _Json, context: _Context, holder: _Json | None, top: bool = False, graph: _Thing | None = None):
        if value.kind == 'array':
            if top:
                self.homes.append((graph, value, context))
            for one in value.parts:
                self._walk(one, context, value, False)
            return
        if value.kind != 'object':
            return
        context = self._under(value, context)
        words = {context.keyword(k): v for k, _, v in value.parts}
        if '@value' in words:
            return
        if '@list' in words or '@set' in words:
            self._walk(words.get('@list') or words['@set'], context, None)
            return
        only = '@graph' in words and all(context.keyword(k) in ('@context', '@graph', '@included') for k, _, _ in value.parts)
        thing = None
        if not only:
            thing = _Thing(len(self.things), value, context, holder)
            self.things.append(thing)
            self.at[value.start] = thing
            self.marks.append((value.start + 1, f'"{MARK}":{{"@value":"{thing.at}"}}' + (',' if value.parts else '')))
        if top and not only:
            self.homes.append((graph, value, context))
        for key, _, inner in value.parts:
            word = context.keyword(key)
            if word == '@graph':
                self._walk(inner, context, None, True, thing)
            elif word == '@included':
                self._walk(inner, context, None)
            elif word == '@reverse' and inner.kind == 'object':
                for _, _, one in inner.parts:
                    self._walk(one, context, None)
            elif not word and not context.closed(key):
                self._walk(inner, context, None)

    def meet(self, quads: list[ox.Quad]):
        """Read the file with a mark on every thing, and learn the name and graph of each."""
        text = self.text
        for at, mark in sorted(self.marks, reverse=True):
            text = text[:at] + mark + text[at:]
        try:
            read = list(ox.parse(text.encode(), format=ox.RdfFormat.JSON_LD, base_iri=self.base))
        except (SyntaxError, ValueError) as exc:
            raise CannotPatch(f'the file cannot be followed: {exc}') from None
        plain = [q for q in read if q.predicate.value != MARK]
        named, self.names = editing.named(plain)
        if named != quads:
            raise CannotPatch('the text does not hold the statements that were read from it')
        for q in read:
            if q.predicate.value == MARK:
                thing = self.things[int(q.object.value)]
                thing.term, thing.graph = self.names.get(q.subject, q.subject), self.names.get(q.graph_name, q.graph_name)

    def look(self, thing: _Thing):
        """Find the statements each key of one thing makes."""
        if thing.values:
            return
        asked, where, context = [], [], thing.context
        for i, (key, _, value) in enumerate(thing.json.parts):
            word = context.keyword(key)
            if word and word != '@type':
                continue
            mapped = value.kind == 'object' and context.container(key) == {'@language'}
            whole = context.closed(key) or '@list' in context.container(key)
            items = value.parts if value.kind == 'array' and not whole or mapped else [value]
            thing.values[i] = _Values(key, value, items, mapped)
            for item in items:
                if mapped:
                    told = '{' + json.dumps(item[0]) + ':' + self.text[item[2].start:item[2].end] + '}'
                elif item.start in self.at:
                    told = f'{{"@id":"{INNER}{self.at[item.start].at}"}}'
                else:
                    told = self.text[item.start:item.end]
                asked.append((key, told))
                where.append(i)

        def term(o):
            if isinstance(o, ox.NamedNode) and o.value.startswith(INNER):
                return self.things[int(o.value[len(INNER):])].term
            return self.names.get(o, o)
        for i, pairs in zip(where, context.meanings(asked)):
            thing.values[i].told.append([(p, term(o)) for p, o in pairs])

    def inner(self, values: _Values, n: int) -> _Thing | None:
        item = values.items[n]
        return None if values.mapped else self.at.get(item.start)

    def thin(self, thing: _Thing, values: _Values, n: int, pairs: set) -> set:
        """Take out some of the values that one language has in a language map; the statements that go."""
        language, _, held = values.items[n] if values.mapped else ('', 0, None)
        if held is None or held.kind != 'array':
            raise CannotPatch('one value in the file makes several statements, and only some of them go')
        told = thing.context.meanings([(values.key, f'{{{json.dumps(language)}:{self.text[v.start:v.end]}}}') for v in held.parts])
        drop = {i for i, some in enumerate(told) if some and all(pair in pairs for pair in some)}
        self.rewrite(held, drop, [])
        return {pair for i in drop for pair in told[i]}

    def left(self, thing: _Thing) -> bool:
        """Whether anything is still said of a thing where it stands, once what goes has gone."""
        return bool(thing.new) or any(i not in thing.drop and thing.context.keyword(k) not in ('@id', '@context')
                                      for i, (k, _, _) in enumerate(thing.json.parts))

    # Writing

    def joint(self, holder: _Json) -> str:
        """What stands between two parts of an object or a list, as the file has it."""
        starts = [p[1] if holder.kind == 'object' else p.start for p in holder.parts]
        ends = [(p[2] if holder.kind == 'object' else p).end for p in holder.parts]
        if len(starts) > 1:
            return self.text[ends[0]:starts[1]]
        return ',' + (self.text[holder.start + 1:starts[0]] or ' ') if starts else ', '

    def pretty(self, value, joint: str) -> str:
        if '\n' not in joint:
            return json.dumps(value, ensure_ascii=False)
        pad = joint[joint.rindex('\n') + 1:]
        unit = '\t' if '\t' in pad else 2
        return json.dumps(value, ensure_ascii=False, indent=unit).replace('\n', ('\r\n' if '\r\n' in joint else '\n') + pad)

    def rewrite(self, holder: _Json, drop: set[int], add: list[str]):
        """Take some parts of an object or a list out and put new ones after the last that stays."""
        spans = [(p[1], p[2].end) if holder.kind == 'object' else (p.start, p.end) for p in holder.parts]
        joint = self.joint(holder)
        stay = [i for i in range(len(spans)) if i not in drop]
        if not stay:
            if spans:
                self.edits.append((spans[0][0], spans[-1][1], joint.join(add)) if add else (holder.start + 1, holder.end - 1, ''))
            elif add:
                self.edits.append((holder.start + 1, holder.end - 1, joint.join(add)))
            return
        for i in sorted(drop):
            if i > stay[0]:
                self.edits.append((spans[i - 1][1], spans[i][1], ''))
            else:
                self.edits.append((spans[i][0], spans[i + 1][0], ''))
        if add:
            self.edits.append((spans[stay[-1]][1], spans[stay[-1]][1], ''.join(joint + one for one in add)))

    def cut(self, start: int, end: int) -> str:
        """The text between two places, with the edits inside it made; an edit inside another is left out."""
        inside = sorted((e for e in dict.fromkeys(self.edits) if start <= e[0] and e[1] <= end and e[:2] != (start, end)),
                        key=lambda e: (e[0], e[1] > e[0], -e[1]))
        out, at = [], start
        for a, b, new in inside:
            if a < at:
                continue
            out += [self.text[at:a], new]
            at = b
        return ''.join(out) + self.text[at:end]

    def written(self, context: _Context, predicate, term, things: dict, taken=()) -> tuple[str, object]:
        """A key and a value that the parser reads, in this context, as the predicate and the object wanted."""
        if predicate.value == editing.RDF_TYPE and isinstance(term, ox.NamedNode):
            keys = [k for k in context.defined if context.keyword(k) == '@type'] + ['@type']
            forms = context.short(term.value)
        else:
            keys = context.short(predicate.value)
            if isinstance(term, ox.Literal):
                forms, kind = [], term.datatype.value
                if kind in (XSD + 'integer', XSD + 'double', XSD + 'boolean') and _SCALAR.fullmatch(term.value):
                    forms.append(json.loads(term.value))
                forms.append(term.value)
                if term.language:
                    forms.append({'@value': term.value, '@language': term.language})
                elif kind == editing.XSD_STRING:
                    forms.append({'@value': term.value})
                    forms.append({'@value': term.value, '@type': kind})
                else:
                    forms += [{'@value': term.value, '@type': k} for k in context.short(kind)]
            elif isinstance(term, ox.BlankNode):
                if term not in things:
                    raise CannotPatch('a thing with no name in the file is named by the change')
                forms = [things[term], {'@id': things[term]}]
            else:
                forms = [{'@id': term.value}]
                if any(isinstance(context.defined.get(k), dict) and context.defined[k].get('@type') in ('@id', '@vocab') for k in keys):
                    forms.insert(0, term.value)
        keys = [k for k in dict.fromkeys(keys) if k not in taken and not context.closed(k)]
        choices = [(k, f) for k in keys for f in forms]
        wanted = {ox.BlankNode(things[term][2:])} if isinstance(term, ox.BlankNode) else {term}
        for (key, form), told in zip(choices, context.meanings([(k, json.dumps(f)) for k, f in choices])):
            if len(told) == 1 and told[0][0] == predicate and told[0][1] in wanted:
                return key, form
        raise CannotPatch(f'the file\'s own context leaves no way to write {predicate.value}')


def patch(original: str, quads: list[ox.Quad], add: list[ox.Quad], remove: list[ox.Quad], base: str, fmt=None) -> str:
    """The text with the statements added and removed, every other character as it was. Raises CannotPatch."""
    doc = _Document(original, base)
    doc.meet(quads)
    of: dict[tuple, list[_Thing]] = {}
    labels: dict[ox.BlankNode, str] = {}        # things with no address that the file names itself, as _:x
    for thing in doc.things:
        of.setdefault((thing.term, thing.graph), []).append(thing)
        if isinstance(thing.term, ox.BlankNode):
            own = next((v.value for k, _, v in thing.json.parts if thing.context.keyword(k) == '@id'), None)
            if isinstance(own, str) and own.startswith('_:'):
                labels[thing.term] = own
    for raw, name in doc.names.items():
        if f'_:{raw.value}' in original:
            labels.setdefault(name, f'_:{raw.value}')

    # What goes.
    gone: dict[tuple, set] = {}
    for q in remove:
        gone.setdefault((q.subject, q.graph_name), set()).add((q.predicate, q.object))
    moved: list[_Thing] = []
    for where, pairs in gone.items():
        found: set = set()
        for thing in of.get(where, []):
            doc.look(thing)
            for values in thing.values.values():
                for n, told in enumerate(values.told):
                    heads = [pair for pair in told if pair[0] is not None]
                    if len(told) > len(heads):          # a list: it goes when the statement that leads to it does
                        if any(p == heads[0][0] and isinstance(o, ox.BlankNode) and (o, where[1]) not in of for p, o in pairs):
                            values.drop.add(n)
                        continue
                    if heads and all(pair in pairs for pair in heads):
                        values.drop.add(n)
                        found.update(heads)
                    elif any(pair in pairs for pair in heads):
                        found.update(doc.thin(thing, values, n, pairs))
        for p, o in pairs - found:
            if (where[0], where[1]) in of and not isinstance(o, ox.BlankNode):
                raise CannotPatch(f'the place where {p.value} is stated could not be found')

    # What comes, into the thing that is already there where there is one.
    fresh: dict[tuple, list[ox.Quad]] = {}
    for q in add:
        here = of.get((q.subject, q.graph_name))
        if not here:
            fresh.setdefault((q.subject, q.graph_name), []).append(q)
            continue
        thing = max(here, key=lambda t: len(t.json.parts))
        doc.look(thing)
        taken = [v.key for v in thing.values.values() if v.mapped or thing.context.closed(v.key)]
        key, form = doc.written(thing.context, q.predicate, q.object, labels, taken)
        there = next((v for v in thing.values.values() if v.key == key), None)
        if there is not None:
            there.add.append(form)
        else:
            held = next((n for n, (k, _) in enumerate(thing.new) if k == key), None)
            if held is None:
                thing.new.append((key, [form]))
            else:
                thing.new[held][1].append(form)

    # The values under each key, then the keys of each thing, then the things of each graph.
    def settle(thing: _Thing):
        if getattr(thing, 'settled', False):
            return
        thing.settled = True
        for i, values in thing.values.items():
            for n in range(len(values.items)):
                inner = doc.inner(values, n)
                if inner is not None:
                    settle(inner)
                    if n in values.drop and doc.left(inner):
                        moved.append(inner)
            if len(values.drop) == len(values.items) and not values.add and values.drop:
                thing.drop.add(i)
                continue
            if values.mapped or values.whole.kind == 'array' and values.items is values.whole.parts:
                joint, texts = doc.joint(values.whole), values.add
                spare = sorted(values.drop)
                if not values.mapped and len(spare) == len(texts) == 1:         # one value for another, in its place
                    item = values.items[spare[0]]
                    doc.edits.append((item.start, item.end, doc.pretty(texts[0], joint)))
                elif spare or texts:
                    doc.rewrite(values.whole, values.drop, [doc.pretty(t, joint) for t in texts])
            elif values.add:
                joint = doc.joint(thing.json)
                if values.drop and len(values.add) == 1:
                    doc.edits.append((values.whole.start, values.whole.end, doc.pretty(values.add[0], joint)))
                elif values.drop:
                    doc.edits.append((values.whole.start, values.whole.end, doc.pretty(values.add, joint)))
                else:
                    doc.edits.append((values.whole.start, values.whole.start, '['))
                    doc.edits.append((values.whole.end, values.whole.end, ''.join(', ' + json.dumps(f, ensure_ascii=False) for f in values.add) + ']'))
        if thing.drop or thing.new:
            joint = doc.joint(thing.json)
            doc.rewrite(thing.json, thing.drop, [f'{json.dumps(k)}: ' + doc.pretty(f[0] if len(f) == 1 else f, joint) for k, f in thing.new])
    for thing in doc.things:
        settle(thing)

    default = ox.DefaultGraph()
    homes: dict[object, tuple[_Json, _Context, _Thing | None]] = {}
    for thing, holder, context in doc.homes:
        homes.setdefault(default if thing is None else thing.term, (holder, context, thing))
    puts: dict[object, list] = {}
    for inner in moved:
        puts.setdefault(inner.graph, []).append(inner)
    for (subject, graph), some in fresh.items():
        puts.setdefault(graph, []).append((subject, some))
    new_graphs = [g for g in puts if g not in homes]
    for g in new_graphs:
        puts.setdefault(default, []).append((g, puts.pop(g)))

    def thing_text(context: _Context, subject, some: list[ox.Quad]) -> dict:
        if isinstance(subject, ox.BlankNode) and subject not in labels:
            raise CannotPatch('a thing with no name in the file is named by the change')
        ids = [k for k in context.defined if context.keyword(k) == '@id'] + ['@id']
        out: dict = {ids[0]: labels[subject] if isinstance(subject, ox.BlankNode) else subject.value}
        for q in some:
            key, form = doc.written(context, q.predicate, q.object, labels)
            out[key] = form if key not in out else [*out[key], form] if isinstance(out[key], list) else [out[key], form]
        return out

    def text_of(put, context: _Context, joint: str) -> str:
        if isinstance(put, _Thing):
            text = doc.cut(put.json.start, put.json.end)
            if put.context.texts != context.texts and put.json.get('@context') is None:
                text = '{"@context": [' + ', '.join(put.context.texts) + '], ' + text[1:].lstrip()
            return text
        subject, some = put
        if isinstance(some[0], ox.Quad):
            return doc.pretty(thing_text(context, subject, some), joint)
        name = labels[subject] if isinstance(subject, ox.BlankNode) else subject.value
        return f'{{"@id": {json.dumps(name)}, "@graph": [' + ', '.join(text_of(one, context, joint) for one in some) + ']}'
    empty = {id(t.holder): set() for t in doc.things if t.holder is not None}
    listed = {id(holder) for _, holder, _ in doc.homes}
    for thing in doc.things:                # a thing of which nothing is said any longer leaves its list
        if id(thing.holder) in listed and (thing.drop or any(v.drop for v in thing.values.values())) and not doc.left(thing):
            empty[id(thing.holder)].add(next(n for n, one in enumerate(thing.holder.parts) if one is thing.json))
    done = set()
    for graph in homes:
        holder, context, _ = homes[graph]
        done.add(id(holder))
        drop, some = empty.get(id(holder), set()), puts.get(graph, [])
        if holder.kind == 'array':
            if drop or some:
                joint = doc.joint(holder)
                doc.rewrite(holder, drop, [text_of(one, context, joint) for one in some])
        elif some:                          # one thing on its own: it becomes the first of a list
            own = holder.get('@context')
            texts = []
            for one in some:
                text = text_of(one, context, ', ')
                if own is not None and not text.startswith('{"@context"'):
                    text = '{"@context": ' + original[own.start:own.end] + ', ' + text[1:]
                texts.append(text)
            doc.edits.append((holder.start, holder.start, '['))
            doc.edits.append((holder.end, holder.end, ''.join(',\n' + t for t in texts) + ']'))
    for _, holder, _ in doc.homes:
        if id(holder) not in done and empty.get(id(holder)):
            doc.rewrite(holder, empty[id(holder)], [])
    return doc.cut(0, len(original))
