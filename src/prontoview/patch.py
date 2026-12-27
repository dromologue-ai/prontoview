"""A change to a Turtle or N-Triples file written into the file's own text, so that a reviewer sees only what changed.

ProntoView's editor writes a file back in one normal form (editing.py), which drops comments and moves statements. That
suits a file of one's own; sent to somebody else as a proposal it would show every line as changed. Here the statements
added and removed are written into the original text instead: an object is taken out where it stands, a new one is put
after the last statement about the same subject, and every other byte stays as it was.

The text is only cut and added to, never understood beyond where each statement begins and ends. What a piece of text
means is always read by the same parser as the rest of ProntoView, and the result is read back and compared with the
statements wanted before it is given to anyone.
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
  | (?P<mark>\^\^|[\[\](),;.])
''', re.VERBOSE | re.DOTALL)
_PLAIN_NAME = re.compile(r'^[^\W\d_][\w-]*$')
_OPEN, _CLOSE = '[(', '])'


class CannotPatch(ValueError):
    """The text is not laid out in a way this module can follow; the caller writes the whole file instead."""


class _Object:
    def __init__(self, start: int, end: int):
        self.start, self.end = start, end


class _Group:
    """One predicate and its objects."""

    def __init__(self, start: int, end: int):
        self.start, self.predicate, self.objects = start, (start, end), []

    @property
    def end(self) -> int:
        return self.objects[-1].end


class _Statement:
    """Every predicate and object given to one named subject, from the subject to the closing full stop."""

    def __init__(self, subject: str, start: int, head: str, names: dict):
        self.subject, self.start, self.head, self.names, self.end, self.groups = subject, start, head, names, start, []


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
    def __init__(self, text: str, base: str):
        self.text, self.base, self.tokens, self.at = text, base, _tokens(text), 0
        self.names: dict[str, str] = {}
        self.head = ''            # the directives in force, as the parser needs them to read a piece of the text

    def _peek(self) -> tuple[str, str]:
        if self.at >= len(self.tokens):
            raise CannotPatch('the text ends inside a statement')
        kind, start, end = self.tokens[self.at]
        return kind, self.text[start:end]

    def _take(self) -> tuple[str, int, int]:
        self._peek()
        self.at += 1
        return self.tokens[self.at - 1]

    def _iri(self, kind: str, piece: str) -> str:
        if kind == 'name' and '\\' not in piece:
            prefix, _, local = piece.partition(':')
            if prefix not in self.names:
                raise CannotPatch(f'the prefix {prefix}: is not declared')
            return self.names[prefix] + local
        return _read(self.head + f'{piece} <x:p> <x:o> .', self.base)[0].subject.value

    def _directive(self) -> bool:
        kind, word = self._peek()
        lower = word.lower()
        if not (kind == 'at' and word in ('@prefix', '@base') or kind == 'word' and lower in ('prefix', 'base')):
            return False
        _, start, _ = self._take()
        name = ''
        if lower.endswith('prefix'):
            _, a, b = self._take()
            name = self.text[a:b]
        _, a, end = self._take()
        address = self.text[a:end]
        if kind == 'at':
            _, dot, end = self._take()
            if self.text[dot:end] != '.':
                raise CannotPatch('a directive does not end with a full stop')
        if name:
            full = _read(self.head + f'{address} <x:p> <x:o> .', self.base)[0].subject.value if address != '<>' else self.base
            self.names = {**self.names, name[:-1]: full}
        self.head += self.text[start:end] + '\n'
        return True

    def _object(self) -> _Object:
        kind, start, end = self._take()
        first = self.text[start:end]
        if first in _OPEN and kind == 'mark':
            depth = 1
            while depth:
                kind, _, end = self._take()
                piece = self.text[end - 1:end] if kind == 'mark' else ''
                depth += (piece != '' and piece in _OPEN) - (piece != '' and piece in _CLOSE)
        elif kind == 'mark' or kind == 'at':
            raise CannotPatch('an object is missing')
        elif kind == 'string' and self.at < len(self.tokens):
            following, piece = self._peek()
            if following == 'at':
                end = self._take()[2]
            elif piece == '^^':
                self._take()
                end = self._take()[2]
        return _Object(start, end)

    def statements(self) -> list[_Statement]:
        out = []
        while self.at < len(self.tokens):
            if self._directive():
                continue
            kind, piece = self._peek()
            if kind not in ('iri', 'name'):
                # A statement about a blank node: it is never changed, so only its end is looked for.
                depth = 0
                while True:
                    kind, start, end = self._take()
                    mark = self.text[start:end] if kind == 'mark' else ''
                    if mark == '.' and depth == 0:
                        break
                    depth += (mark in ('[', '(')) - (mark in (']', ')'))
                continue
            _, start, _ = self._take()
            told = _Statement(self._iri(kind, piece), start, self.head, self.names)
            while True:
                _, a, b = self._take()
                group = _Group(a, b)
                group.objects.append(self._object())
                while self._peek()[1] == ',':
                    self._take()
                    group.objects.append(self._object())
                told.groups.append(group)
                mark = self._peek()[1]
                while self._peek() == ('mark', ';'):
                    self._take()
                if self._peek() == ('mark', '.'):
                    told.end = self._take()[2]
                    break
                if mark != ';':
                    raise CannotPatch('two predicates have no semicolon between them')
            out.append(told)
        return out


def _read(text: str, base: str, fmt=ox.RdfFormat.TURTLE) -> list[ox.Triple]:
    try:
        return [ox.Triple(q.subject, q.predicate, q.object) for q in ox.parse(text.encode(), format=fmt, base_iri=base)]
    except (SyntaxError, ValueError) as exc:
        raise CannotPatch(str(exc)) from None


def _iri_text(iri: str, names: dict[str, str], base: str, directory: str, turtle: bool, own_base: bool) -> str:
    if turtle:
        for name, space in sorted(names.items(), key=lambda item: -len(item[1])):
            if space and iri.startswith(space) and _PLAIN_NAME.match(iri[len(space):]):
                return f'{name}:{iri[len(space):]}'
        # An address made from where the working copy lies is written as the relative one the file used.
        if not own_base and iri.startswith(directory):
            return '<' + (iri[len(base):] if iri == base or iri.startswith(base + '#') else iri[len(directory):]) + '>'
    return str(ox.NamedNode(iri))


def _term_text(term, *how) -> str:
    if isinstance(term, ox.NamedNode):
        return _iri_text(term.value, *how)
    text = str(term)
    if term.language or term.datatype.value == 'http://www.w3.org/2001/XMLSchema#string':
        return text
    return text[:text.rindex('^^')] + '^^' + _iri_text(term.datatype.value, *how)


def _predicate_text(predicate, turtle: bool, *how) -> str:
    return 'a' if turtle and predicate.value == editing.RDF_TYPE else _iri_text(predicate.value, *how)


def patch(original: str, add: list[ox.Triple], remove: list[ox.Triple], base: str, turtle: bool = True) -> str:
    """The text with the statements added and removed, every other character as it was. Raises CannotPatch."""
    reader = _Reader(original, base)
    statements = reader.statements()
    newline = '\r\n' if '\r\n' in original else '\n'
    directory = base[:base.rindex('/') + 1]
    gone: dict[str, set] = {}
    for t in remove:
        gone.setdefault(t.subject.value, set()).add((t.predicate, t.object))
    cuts: list[tuple[int, int]] = []
    last: dict[str, tuple[int, _Statement]] = {}     # where a new predicate about each subject goes
    for told in statements:
        unwanted = gone.get(told.subject)
        kept_groups: list[_Group] = []
        previous: _Group | None = None
        group_cuts: list[tuple[int, int]] = []
        inner: list[tuple[int, int]] = []
        tail = 0
        for g, group in enumerate(told.groups):
            kept: list[_Object] = []
            object_cuts = []
            for o, obj in enumerate(group.objects):
                piece = original[group.predicate[0]:group.predicate[1]] + ' ' + original[obj.start:obj.end]
                # Reading a nested blank node gives its own statements too, so the one about the subject is picked out.
                mark = 'x:subject'
                if unwanted and any(t.subject == ox.NamedNode(mark) and (t.predicate, t.object) in unwanted
                                    for t in _read(told.head + f'<{mark}> {piece} .', base)):
                    object_cuts.append((group.objects[o - 1].end, obj.end) if kept else
                                       (obj.start, group.objects[o + 1].start if o + 1 < len(group.objects) else obj.end))
                else:
                    kept.append(obj)
            if kept:
                inner += object_cuts
                kept_groups.append(group)
                tail = kept[-1].end
            else:
                group_cuts.append((previous.end, group.end) if kept_groups else
                                  (group.start, told.groups[g + 1].start if g + 1 < len(told.groups) else group.end))
            previous = group
        if kept_groups:
            cuts += group_cuts + inner
            last[told.subject] = (tail, told)
        else:
            end = told.end
            while end < len(original) and original[end] in ' \t':
                end += 1
            if original.startswith(newline, end):
                end += len(newline)
            cuts.append((told.start, end))
    # New statements, gathered by subject and predicate in the order they were added.
    wanted: dict[str, dict] = {}
    for t in add:
        wanted.setdefault(t.subject.value, {}).setdefault(t.predicate, []).append(t.object)
    own_base = bool(re.search(r'(?im)^\s*@?base\b', original))
    puts: list[tuple[int, str]] = []
    tail_text = ''
    for subject, groups in wanted.items():
        at, told = last.get(subject, (None, None))
        how = (told.names if told else reader.names, base, directory, turtle, own_base)
        if not turtle:
            lines = [f'{_iri_text(subject, *how)} {_predicate_text(p, turtle, *how)} {_term_text(o, *how)} .' for p, objects in groups.items() for o in objects]
            if told:
                puts.append((told.end, ''.join(newline + line for line in lines)))
            else:
                tail_text += ''.join(line + newline for line in lines)
            continue
        pairs = [f'{_predicate_text(p, turtle, *how)} ' + ' , '.join(_term_text(o, *how) for o in objects) for p, objects in groups.items()]
        if told:
            indent = '    '
            if len(told.groups) > 1:
                before = original[:told.groups[1].start]
                space = before[len(before.rstrip(' \t')):]
                if before[:len(before) - len(space)].endswith('\n') and space:
                    indent = space
            puts.append((at, ''.join(f' ;{newline}{indent}{pair}' for pair in pairs)))
        else:
            tail_text += newline + _iri_text(subject, *how) + ' ' + f' ;{newline}    '.join(pairs) + ' .' + newline
    # Cut and put from the end, so an earlier place is never moved by a later one.
    edits = [(a, b, '') for a, b in cuts] + [(at, at, text) for at, text in puts]
    result = original
    for a, b, text in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        result = result[:a] + text + result[b:]
    if tail_text:
        if result and not result.endswith('\n'):
            result += newline
        result += tail_text
    return result


def between(original: bytes, edited: Path) -> dict:
    """The statements that differ between a file as it was fetched and its edited working copy, and the original text
    with just those changes made. `whole` says the text could not be followed, so the file is in its normal form."""
    edited = Path(edited)
    fmt = editing.FORMATS[edited.suffix.lower()]
    turtle = fmt == ox.RdfFormat.TURTLE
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
        text = patch(original.decode('utf-8'), add, remove, base, turtle).encode('utf-8')
        if set(editing.read_bytes(text, edited)[0]) != has:
            raise CannotPatch('the patched text does not say what the working copy says')
        return dict(told, text=text)
    except (CannotPatch, UnicodeDecodeError, editing.EditError):
        directory = base[:base.rindex('/') + 1]
        text = edited.read_bytes().replace(f'<{base}'.encode(), b'<').replace(f'<{directory}'.encode(), b'<')
        if directory.encode() in text or set(editing.read_bytes(text, edited)[0]) != has:
            raise editing.EditError('This change cannot be written without naming a folder on this computer, so it is not proposed') from None
        return dict(told, text=text, whole=True)
