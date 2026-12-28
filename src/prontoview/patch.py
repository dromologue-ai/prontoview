"""A change to a Turtle, TriG, N-Triples or N-Quads file written into the file's own text, so that only what changed moves.

The statements added and removed are written into the original text: an object is taken out where it stands, a new one is
put after the last statement about the same subject in the same graph, and every other byte, comments included, stays as
it was. editing.py saves a file of one's own this way (change 094), and a proposal to somebody else's repository is made
the same way (change 083), so that a reviewer sees only what changed.

The text is only cut and added to. Where each statement begins and ends is found here; what it says is always read by the
same parser as the rest of ProntoView: the statements found in the text and the statements the parser gives are walked
side by side, one for one, and any disagreement stops the patch. The caller reads the result back and compares it with
the statements wanted before it is used.
"""
from __future__ import annotations

from pathlib import Path
import re

import pyoxigraph as ox

from . import editing

_TOKEN = re.compile(r'''
    (?P<space>[\s\ufeff]+|\#[^\n]*)
  | (?P<iri><[^\x00-\x20<>"{}|^`]*>)
  | (?P<string>"""(?:"{0,2}(?:[^"\\]|\\.))*"""|\'\'\'(?:'{0,2}(?:[^'\\]|\\.))*\'\'\'|"(?:[^"\\\r\n]|\\.)*"|'(?:[^'\\\r\n]|\\.)*')
  | (?P<at>@[A-Za-z]+(?:-[A-Za-z0-9]+)*)
  | (?P<blank>_:[\w](?:[\w.\-\u00b7]*[\w\-\u00b7])?)
  | (?P<name>(?:[^\W\d_](?:[\w.\-\u00b7]*[\w\-\u00b7])?)?:(?:[\w\-:\u00b7]|%[0-9A-Fa-f]{2}|\\[_~.\-!$&'()*+,;=/?\#@%]|\.(?=[\w\-:.%\\]))*)
  | (?P<number>[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?)
  | (?P<word>[A-Za-z]+)
  | (?P<mark>\^\^|[\[\](){},;.])
''', re.VERBOSE | re.DOTALL)
_PLAIN_NAME = re.compile(r'^[^\W\d_][\w-]*$')
_BLOCKS = (ox.RdfFormat.TURTLE, ox.RdfFormat.TRIG)      # written as blocks about a subject; the rest a statement to a line


class CannotPatch(ValueError):
    """The text is not laid out in a way this module can follow; the caller writes the whole file instead."""


class _Object:
    """One object: where it stands, the statement that gives it, and what is written inside it when it is [ ] or ( )."""

    def __init__(self, start: int):
        self.start, self.end, self.quad, self.within, self.block = start, start, -1, range(0), None
        self.items: list[_Object] = []              # what a list holds

    @property
    def inner(self) -> range:
        return self.within or range(self.quad, self.quad + 1)


class _Group:
    """One predicate and its objects."""

    def __init__(self, start: int):
        self.start, self.objects = start, []

    @property
    def end(self) -> int:
        return self.objects[-1].end


class _Block:
    """Every predicate and object given to one subject, from the subject to the closing full stop, or between [ and ]."""

    def __init__(self, start: int, names: dict, nested: bool = False):
        self.start, self.end, self.names, self.nested = start, start, names, nested
        self.groups: list[_Group] = []
        self.subject, self.graph = None, None       # said by the parser, once the walk is done
        self.items: list[_Object] = []              # what the list it is about holds, when its subject is one
        self.first: _Block | None = None            # the [ ] a statement starts with, when its subject is one
        self.open = start                           # just after the [ of a nested block


class _Graph:
    """One { } of a TriG file: where its closing brace is, and whether its last statement has a full stop."""

    def __init__(self, ref):
        self.ref, self.close, self.stopped, self.name = ref, 0, True, None


def _tokens(text: str) -> list[tuple[str, int, int]]:
    out, at = [], 0
    while at < len(text):
        match = _TOKEN.match(text, at)
        if not match or match.end() == at:
            raise CannotPatch(f'the text at character {at} is not understood')
        if match.lastgroup != 'space':
            out.append((match.lastgroup, at, match.end()))
        at = match.end()
    return out


class _Reader:
    """Walks the text, noting where everything is. A statement is noted as the subject and object it is about, each a
    name for a place in the text, in the order the parser gives the statements."""

    def __init__(self, text: str):
        self.text, self.tokens, self.at = text, _tokens(text), 0
        self.names: dict[str, tuple[str, str]] = {}
        self.quads: list[tuple] = []        # (subject, object, graph), as names for places in the text
        self.blocks: list[tuple[_Block, object, object]] = []
        self.graphs: list[_Graph] = []
        self.graph = None
        self.held = None                    # a plain string the parser has read and not yet given
        self.made = 0
        self.base = 0                       # how many times the base or a prefix has changed, so a name means one thing

    def _peek(self) -> tuple[str, str]:
        if self.at >= len(self.tokens):
            raise CannotPatch('the text ends inside a statement')
        kind, start, end = self.tokens[self.at]
        return kind, self.text[start:end]

    def _is(self, mark: str) -> bool:
        return self.at < len(self.tokens) and self._peek() == ('mark', mark)

    def _take(self, mark: str = '') -> tuple[str, int, int]:
        kind, piece = self._peek()
        if mark and (kind, piece) != ('mark', mark):
            raise CannotPatch(f'{mark} is missing')
        self.at += 1
        return self.tokens[self.at - 1]

    def _new(self) -> str:
        self.made += 1
        return f'[{self.made}'

    def _give(self, subject, ref, obj: _Object | None = None, wait: bool = False, more: bool = False):
        """Note one statement. The parser gives a plain string late where a list or a [ ] goes on or ends after it,
        because only then does it know that no language or datatype follows: after what the next token gives, which
        `more` says is not yet complete."""
        if wait:
            self.held = (subject, ref, obj, self.graph)
            return
        if obj is not None:
            obj.quad = len(self.quads)
        self.quads.append((subject, ref, self.graph))
        if self.held and not more:
            self.quads.append(self._late())

    def _late(self) -> tuple:
        (subject, ref, obj, graph), self.held = self.held, None
        obj.quad = len(self.quads)
        return subject, ref, graph

    def _directive(self) -> bool:
        kind, word = self._peek()
        lower = word.lower()
        if not (kind == 'at' and word in ('@prefix', '@base') or kind == 'word' and lower in ('prefix', 'base')):
            return False
        self._take()
        name = None
        if lower.endswith('prefix'):
            _, a, b = self._take()
            name = self.text[a:b - 1]
        _, a, b = self._take()
        if kind == 'at':
            self._take('.')
        self.base += 1
        if name is not None:
            self.names = {**self.names, name: self.text[a:b]}
        return True

    def _node(self) -> object:
        """A name, an address or a labelled blank node: the same text means the same thing until a directive changes."""
        kind, start, end = self._take()
        if kind not in ('iri', 'name', 'blank'):
            raise CannotPatch('a name is missing')
        return self.text[start:end] if kind == 'blank' else (self.base, self.text[start:end])

    def _nested(self) -> tuple[str, _Block]:
        """[ ... ]: a thing with no name, and what is said of it."""
        _, start, end = self._take('[')
        ref, block = self._new(), _Block(start, self.names, True)
        block.open = end
        self.blocks.append((block, ref, self.graph))
        if not self._is(']'):
            self._groups(block, ref, ']')
        block.end = self._take(']')[2]
        return ref, block

    def _list(self, items: list, link=None) -> object:
        """( ... ): the parser gives the statement that leads to each cell just after its item, or just before it when the
        item is a string, a list or a [ ]."""
        self._take('(')
        if self._is(')'):
            self._take()
            if link:
                link('nil')
            return 'nil'
        head = cell = self._new()
        while True:
            nested = self._is('[') or self._is('(') or self._peek()[0] == 'string'
            if nested and link:
                link(cell)
            items.append(self._object(cell, None, not nested and link is not None))
            if not nested and link:
                link(cell)
            if self._is(')'):
                self._take()
                self._give(cell, 'nil')
                return head
            link = lambda ref, before=cell: self._give(before, ref)  # noqa: E731
            cell = self._new()

    def _object(self, subject, group: _Group | None, more: bool = False) -> _Object:
        kind, piece = self._peek()
        obj, before = _Object(self.tokens[self.at][1]), len(self.quads)

        def link(ref, wait=False):
            self._give(subject, ref, obj, wait, more)
        if (kind, piece) == ('mark', '['):
            ref, obj.block = self._nested()
            link(ref)
        elif (kind, piece) == ('mark', '('):
            self._list(obj.items, link)
        elif kind in ('iri', 'name', 'blank'):
            link(self._node())
        elif kind in ('string', 'number', 'word'):
            self._take()
            following = self._peek()
            if kind == 'string' and following[0] == 'at':
                self._take()
            elif kind == 'string' and following == ('mark', '^^'):
                self._take()
                self._node()
            link(None, kind == 'string' and following[0] != 'at' and following not in [('mark', m) for m in ('^^', ',', ';', '.', '}')])
        else:
            raise CannotPatch('an object is missing')
        obj.end = self.tokens[self.at - 1][2]
        obj.within = range(before, len(self.quads))
        if group is not None:
            group.objects.append(obj)
        return obj

    def _groups(self, block: _Block, ref, *stops: str):
        while True:
            kind, start, _ = self._take()
            if kind not in ('iri', 'name', 'word') or kind == 'word' and self.text[start:self.tokens[self.at - 1][2]] != 'a':
                raise CannotPatch('a predicate is missing')
            group = _Group(start)
            self._object(ref, group)
            while self._is(','):
                self._take()
                self._object(ref, group)
            block.groups.append(group)
            if not self._is(';'):
                break
            while self._is(';'):
                self._take()
            if any(self._is(s) for s in stops):
                break
        if not any(self._is(s) for s in stops):
            raise CannotPatch('two predicates have no semicolon between them')

    def _statement(self, inside: bool):
        block = _Block(self.tokens[self.at][1], self.names)
        stops = ('.', '}') if inside else ('.',)
        if self._is('['):
            ref, block.first = self._nested()
            if self.held:                   # nothing leads to this [ ], so a string at its end waits for nothing
                self.quads.append(self._late())
        elif self._is('('):
            ref = self._list(block.items)
        else:
            ref = self._node()
        self.blocks.append((block, ref, self.graph))
        if not (block.first and any(self._is(s) for s in stops)):
            self._groups(block, ref, *stops)
        if self._is('.'):
            block.end = self._take()[2]
            return True
        block.end = self.tokens[self.at - 1][2]
        return False

    def _braces(self, ref):
        self._take('{')
        graph = _Graph(ref)
        self.graph = ref
        while not self._is('}'):
            graph.stopped = self._statement(True)
        graph.close = self._take()[1]
        self.graph = None
        self.graphs.append(graph)

    def read(self, trig: bool):
        while self.at < len(self.tokens):
            if self._directive():
                continue
            if trig:
                kind, piece = self._peek()
                if self._is('{'):
                    self._braces(None)
                    continue
                if kind == 'word' and piece.lower() == 'graph':
                    self._take()
                    self._braces(self._node())
                    continue
                if kind in ('iri', 'name', 'blank') and self.at + 1 < len(self.tokens) \
                        and self.text[self.tokens[self.at + 1][1]] == '{' and self.tokens[self.at + 1][0] == 'mark':
                    self._braces(self._node())
                    continue
            self._statement(False)
        return self

    def meet(self, quads: list[ox.Quad]) -> dict:
        """Set what was found in the text beside what the parser read, one for one, and learn what each place means."""
        if len(quads) != len(self.quads):
            raise CannotPatch('the text does not hold the statements that were read from it')
        meaning: dict = {'nil': ox.NamedNode(editing.RDF + 'nil'), None: None}
        for (s, o, g), quad in zip(self.quads, quads):
            for ref, term, plain in ((s, quad.subject, ()), (o, quad.object, ox.Literal), (g, quad.graph_name, ox.DefaultGraph)):
                if not isinstance(term, plain) if ref is None else meaning.setdefault(ref, term) != term:
                    raise CannotPatch('the text and what was read from it disagree')
        for block, ref, graph in self.blocks:
            block.subject, block.graph = meaning.get(ref), meaning.get(graph) or ox.DefaultGraph()
        for graph in self.graphs:
            graph.name = ox.DefaultGraph() if graph.ref is None else meaning.get(graph.ref)
        return meaning


def _spaces(names: dict[str, str], text: str, base: str) -> dict[str, str]:
    """Each prefix in force with the address it stands for."""
    out = {}
    for name, address in names.items():
        try:
            out[name] = str(next(iter(ox.parse(f'{_base_of(text)}<x:s> <x:p> {address} .'.encode(), format=ox.RdfFormat.TURTLE, base_iri=base))).object.value)
        except (SyntaxError, ValueError, StopIteration):
            continue
    return out


def _base_of(text: str) -> str:
    found = re.search(r'(?im)^\s*@?base\s+(<[^>]*>)', text)
    return f'@base {found.group(1)} .\n' if found else ''


class _Writer:
    """Writes a term as the file writes its own: with the file's prefixes, and a file's own address as a relative one."""

    def __init__(self, text: str, base: str, fmt, labels: dict):
        self.base, self.directory = base, base[:base.rindex('/') + 1]
        self.turtle, self.own_base, self.text, self.labels = fmt in _BLOCKS, bool(_base_of(text)), text, labels
        self._known: dict[int, dict[str, str]] = {}

    def spaces(self, names: dict) -> dict[str, str]:
        if id(names) not in self._known:
            self._known[id(names)] = _spaces(names, self.text, self.base)
        return self._known[id(names)]

    def iri(self, iri: str, names: dict) -> str:
        if self.turtle:
            for name, space in sorted(self.spaces(names).items(), key=lambda item: -len(item[1])):
                if space and iri.startswith(space) and _PLAIN_NAME.match(iri[len(space):]):
                    return f'{name}:{iri[len(space):]}'
            if not self.own_base and iri.startswith(self.directory):
                return '<' + (iri[len(self.base):] if iri == self.base or iri.startswith(self.base + '#') else iri[len(self.directory):]) + '>'
        return str(ox.NamedNode(iri))

    def term(self, term, names: dict) -> str:
        if isinstance(term, ox.NamedNode):
            return self.iri(term.value, names)
        if isinstance(term, ox.BlankNode):
            if term not in self.labels:
                raise CannotPatch('a thing with no name in the text is named by the change')
            return self.labels[term]
        text = str(term)
        if term.language or term.datatype.value == editing.XSD_STRING:
            return text
        return text[:text.rindex('^^')] + '^^' + self.iri(term.datatype.value, names)

    def predicate(self, predicate, names: dict) -> str:
        return 'a' if self.turtle and predicate.value == editing.RDF_TYPE else self.iri(predicate.value, names)

    def pairs(self, groups: dict, names: dict) -> list[str]:
        return [f'{self.predicate(p, names)} ' + ' , '.join(self.term(o, names) for o in objects) for p, objects in groups.items()]


def patch(original: str, quads: list[ox.Quad], add: list[ox.Quad], remove: list[ox.Quad], base: str, fmt=ox.RdfFormat.TURTLE) -> str:
    """The text with the statements added and removed, every other character as it was. `quads` are the statements the
    parser read from it, in order. Raises CannotPatch."""
    newline = '\r\n' if '\r\n' in original else '\n'
    if fmt not in _BLOCKS:
        return _patch_lines(original, quads, add, remove, base, newline, fmt)
    reader = _Reader(original).read(fmt == ox.RdfFormat.TRIG)
    meaning = reader.meet(quads)
    write = _Writer(original, base, fmt, {term: ref for ref, term in meaning.items() if isinstance(ref, str) and ref.startswith('_:')})
    gone = set(remove)
    is_gone = lambda i: quads[i] in gone  # noqa: E731
    cuts: list[tuple[int, int]] = []
    tails: dict[tuple, tuple[_Block, int]] = {}     # where a new predicate about each subject in each graph goes

    def follow(obj: _Object):
        """Cut what is gone out of what is written inside an object that stays."""
        if obj.block is not None:
            trim(obj.block)
        for item in obj.items:
            if is_gone(item.quad):
                raise CannotPatch('a list is changed inside')
            follow(item)

    def without(parts: list, i: int, stays) -> list[tuple[int, int]]:
        """The cuts that take one part out of a list of them. Where a later part stays, the part goes with the mark after
        it; at the end of the list the mark before it goes. A remark between two parts is kept, but for one that ends the
        line of the part that goes."""
        part = parts[i]
        if any(stays(other) for other in parts[i + 1:]) or not any(stays(other) for other in parts[:i]):
            if i + 1 == len(parts):
                return [(part.start, part.end)]
            line = original.find('\n', part.end)
            remarks = [r for r in between(part.end, parts[i + 1].start) if r[0] == '#' and r[1] > line >= 0]
            return [(part.start, remarks[0][1] if remarks else parts[i + 1].start)]
        before = parts[i - 1]
        gap = between(before.end, part.start) if stays(before) else []
        last = max((end for kind, _, end in gap if kind == '#'), default=None)
        if last is None:
            return [(before.end, part.end)]
        return [(start, end) for kind, start, end in gap if kind != '#' and end <= last] + [(last + 1, part.end)]

    def between(start: int, end: int) -> list[tuple[str, int, int]]:
        """The remarks and the marks that stand between two parts, each with its place."""
        return [(m[0][0], start + m.start(), start + m.end()) for m in re.finditer(r'#[^\n]*|[;,]', original[start:end])]

    def trim(block: _Block) -> bool:
        """Cut what is gone out of one block; whether anything of it is left."""
        kept_groups, group_cuts, inner, tail = [], [], [], block.open if block.nested else 0
        for g, group in enumerate(block.groups):
            kept, object_cuts = [], []
            for o, obj in enumerate(group.objects):
                if is_gone(obj.quad):
                    if not all(is_gone(i) for i in obj.inner):
                        raise CannotPatch('a thing written inside another is kept while the statement that leads to it goes')
                    object_cuts += without(group.objects, o, lambda other: not is_gone(other.quad))
                    continue
                follow(obj)
                kept.append(obj)
            if kept:
                inner += object_cuts
                kept_groups.append(group)
                tail = kept[-1].end
            else:
                group_cuts += without(block.groups, g, lambda other: not all(is_gone(obj.quad) for obj in other.objects))
        head = trim(block.first) if block.first else bool(block.items) and not all(is_gone(item.quad) for item in block.items)
        if head:
            for item in block.items:
                follow(item)
        if (block.nested or head) and block.groups and not kept_groups:
            if block.items:
                raise CannotPatch('nothing is said of a list any longer, and a list cannot stand alone')
            group_cuts = [(block.groups[0].start, block.end - (original[block.end - 1] in '.]'))]
        if kept_groups or block.nested or head:
            cuts.extend(group_cuts + inner)
            key = (block.subject, block.graph)
            if kept_groups and (not block.nested or key not in tails):
                tails[key] = (block, tail)
            elif block.nested:
                tails.setdefault(key, (block, block.open))
            return bool(kept_groups) or head
        end = block.end
        while end < len(original) and original[end] in ' \t':
            end += 1
        start = block.start
        if original.startswith(newline, end) or end >= len(original):
            line = original.rfind('\n', 0, start) + 1
            if not original[line:start].strip():
                start = line
                end += len(newline) if original.startswith(newline, end) else 0
        cuts.append((start, end))
        return False
    for block, _, _ in reader.blocks:
        if not block.nested:
            trim(block)
    wanted: dict[tuple, dict] = {}
    for q in add:
        wanted.setdefault((q.subject, q.graph_name), {}).setdefault(q.predicate, []).append(q.object)
    puts: list[tuple[int, str]] = []
    tail_text, new_graphs = '', {}
    for (subject, graph), groups in wanted.items():
        block, at = tails.get((subject, graph), (None, None))
        if block:
            pairs, indent = write.pairs(groups, block.names), '    '
            if at == block.open and block.nested:
                puts.append((at, f' {" ; ".join(pairs)} '))
                continue
            if len(block.groups) > 1:
                before = original[:block.groups[1].start]
                space = before[len(before.rstrip(' \t')):]
                if before[:len(before) - len(space)].endswith('\n') and space:
                    indent = space
            joint = ' ; ' if block.nested and '\n' not in original[block.start:block.end] else f' ;{newline}{indent}'
            puts.append((at, ''.join(joint + pair for pair in pairs)))
            continue
        lines = lambda names, pad: (pad + write.term(subject, names) + ' ' + f' ;{newline}{pad}    '.join(write.pairs(groups, names)) + ' .' + newline)  # noqa: E731,B023
        if isinstance(graph, ox.DefaultGraph):
            tail_text += newline + lines(reader.names, '')
            continue
        home = next((g for g in reversed(reader.graphs) if g.name == graph), None)
        if home is None:
            new_graphs.setdefault(graph, []).append(lines(reader.names, '    '))
            continue
        before = original[:home.close].rstrip()
        stop = '' if home.stopped else ' .'
        puts.append((len(before), stop + newline + lines(reader.names, '    ').rstrip('\r\n')))
        home.stopped = True
        if len(before) == home.close:
            puts.append((home.close, newline))
    for graph, made in new_graphs.items():
        tail_text += newline + write.term(graph, reader.names) + ' {' + newline + ''.join(made) + '}' + newline
    return _apply(original, cuts, puts, tail_text, newline)


def _patch_lines(original: str, quads, add, remove, base: str, newline: str, fmt) -> str:
    """N-Triples and N-Quads: a statement to a line."""
    places, start = [], None
    tokens = _tokens(original)
    labels = {}
    for kind, a, b in tokens:
        start = a if start is None else start
        if kind == 'mark' and original[a:b] == '.':
            places.append((start, b))
            start = None
    if start is not None or len(places) != len(quads):
        raise CannotPatch('the text does not hold the statements that were read from it')
    at = 0
    for (a, b), q in zip(places, quads):
        named = []
        while at < len(tokens) and tokens[at][2] <= b:
            if tokens[at][0] == 'blank':
                named.append(original[tokens[at][1]:tokens[at][2]])
            at += 1
        blank = [t for t in (q.subject, q.object, q.graph_name) if isinstance(t, ox.BlankNode)]
        if len(named) != len(blank):
            raise CannotPatch('the text and what was read from it disagree')
        labels.update(zip(blank, named))
    write, gone = _Writer(original, base, fmt, labels), set(remove)
    cuts, last, near = [], {}, {}
    for (a, b), q in zip(places, quads):
        if q in gone:
            end = b
            while end < len(original) and original[end] in ' \t':
                end += 1
            cuts.append((a, end + len(newline)) if original.startswith(newline, end) else (a, b))
        else:
            last[q.subject, q.graph_name] = near[q.subject] = b
    puts, tail_text = [], ''
    for q in add:
        parts = [write.term(q.subject, {}), write.predicate(q.predicate, {}), write.term(q.object, {})]
        if not isinstance(q.graph_name, ox.DefaultGraph):
            parts.append(write.term(q.graph_name, {}))
        line = ' '.join(parts) + ' .'
        at = last.get((q.subject, q.graph_name)) or near.get(q.subject)
        if at is None:
            tail_text += line + newline
        else:
            puts.append((at, newline + line))
    return _apply(original, cuts, puts, tail_text, newline)


def _apply(original: str, cuts, puts, tail_text: str, newline: str) -> str:
    # Cut and put from the end, so an earlier place is never moved by a later one; several put in one place keep their order.
    edits = [(a, b, 0, '') for a, b in cuts] + [(at, at, n, text) for n, (at, text) in enumerate(puts, 1)]
    result = original
    for a, b, _, text in sorted(edits, key=lambda e: (e[0], e[1], e[2]), reverse=True):
        result = result[:a] + text + result[b:]
    if tail_text:
        if result and not result.endswith('\n'):
            result += newline
        result += tail_text
    return result


def between(original: bytes, edited: Path, followed: bool = False) -> dict:
    """The statements that differ between a file as it was fetched and its edited working copy, and the original text
    with just those changes made. `whole` says the text could not be followed, so the file is in its normal form;
    `followed` says that every change to the working copy was itself written into its text, so it can stand as it is."""
    edited = Path(edited)
    fmt = editing.format_of(edited)
    base = edited.resolve().as_uri()
    before, _ = editing.read_bytes(original, edited)
    after, _ = editing.read_bytes(edited.read_bytes(), edited)
    had, has = set(before), set(after)
    add, remove = [t for t in dict.fromkeys(after) if t not in had], [t for t in dict.fromkeys(before) if t not in has]
    told = {'add': add, 'remove': remove, 'whole': False}
    if not add and not remove:
        return dict(told, text=original)
    try:
        if any(isinstance(part, ox.BlankNode) for t in add + remove for part in (t.subject, t.object)):
            raise CannotPatch('a statement about a blank node differs')
        text = patch(original.decode('utf-8'), before, add, remove, base, fmt).encode('utf-8')
        if set(editing.read_bytes(text, edited)[0]) != has:
            raise CannotPatch('the patched text does not say what the working copy says')
        return dict(told, text=text)
    except (CannotPatch, UnicodeDecodeError, editing.EditError):
        directory = base[:base.rindex('/') + 1]
        text = edited.read_bytes().replace(f'<{base}'.encode(), b'<').replace(f'<{directory}'.encode(), b'<')
        if directory.encode() in text or set(editing.read_bytes(text, edited)[0]) != has:
            raise editing.EditError('This change cannot be written without naming a folder on this computer, so it is not proposed') from None
        return dict(told, text=text, whole=not followed)
