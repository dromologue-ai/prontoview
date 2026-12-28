"""Editing a graph file of your own, an ontology or data: statements added and removed as one checked change, written
back to the file, with a history that can be undone.

A change names whole statements. A statement's subject is an IRI or a thing with no name in the file (a blank node), its
predicate an IRI, and its object either of those or a literal; in a file with named graphs it also names its graph. A
blank node is called by its place in the order of first use (b1, b2) at the revision the change was made against.
Every change is made against the revision it was read at, the SHA-256 of the file's bytes, so two changes cannot
overwrite each other.

The change is written into the file's own text (patch.py, jsonld.py), so comments, layout and everything else it does
not concern stay byte for byte; the result is read back and compared before it replaces the file. Where a Turtle, TriG
or N-Quads text cannot be followed, the file is written in one normal form instead and the answer says so (`whole`); a
JSON-LD file is never rewritten, and the change is refused. The file as it was before the first change and before each
of the last changes is kept, so undoing gives back the same bytes.

An implementer's records are never edited here: they go through its authoring interface (server.Authoring).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time

import pyoxigraph as ox

FORMATS = {'.ttl': ox.RdfFormat.TURTLE, '.nt': ox.RdfFormat.N_TRIPLES}       # what a repository's files are edited as
GRAPHED = {'.trig': ox.RdfFormat.TRIG, '.nq': ox.RdfFormat.N_QUADS, '.jsonld': ox.RdfFormat.JSON_LD, '.json': ox.RdfFormat.JSON_LD}
EDITABLE = {**FORMATS, **GRAPHED}       # GRAPHED: the formats that can hold named graphs
KEPT = 20                               # how many earlier states of a file are kept, so undoing gives back the same bytes
PREFIX = re.compile(rb'@prefix\s+([A-Za-z][\w.-]*)?:\s*<([^>]*)>\s*\.|PREFIX\s+([A-Za-z][\w.-]*)?:\s*<([^>]*)>', re.I)
RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
RDF_TYPE = RDF + 'type'
XSD_STRING = 'http://www.w3.org/2001/XMLSchema#string'
RDFS_LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'
MAX_STATEMENTS = 1000


class EditError(ValueError):
    """A change that is refused, with the reason in plain words."""


class StaleError(EditError):
    """The file changed since the revision the change was made against."""


def revision(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def editable_file(path: Path) -> bool:
    path = Path(path)
    return path.is_file() and path.suffix.lower() in EDITABLE


def format_of(path: Path):
    return EDITABLE[Path(path).suffix.lower()]


def holds_graphs(path: Path) -> bool:
    return Path(path).suffix.lower() in GRAPHED


NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$')
HEADERS = {
    'ontology': ('<{ns}> a owl:Ontology ;\n    dcterms:title {title}@en{description} .\n'),
    'vocabulary': ('<{ns}> a skos:ConceptScheme ;\n    dcterms:title {title}@en{description} .\n'),
    'taxonomy': ('<{ns}> a skos:ConceptScheme ;\n    dcterms:title {title}@en{description} .\n'),
    'graph': ('<{ns}> a void:Dataset ;\n    dcterms:title {title}@en{description} .\n'),
}
MAKES = {'Turtle': '.ttl', 'TriG': '.trig', 'N-Triples': '.nt', 'N-Quads': '.nq', 'JSON-LD': '.jsonld'}     # what a new graph can be kept as


def new_file(folder: Path, name: str, kind: str, title: str, namespace: str, description: str = '',
             form: str = 'Turtle', conforms: str = '') -> Path:
    """Write a new, empty ontology, vocabulary or graph: the prefixes it needs and a header naming it. A graph may be in any
    format that is written here, and may name the ontology it is written to. Never overwrites."""
    if not NAME.match(name or ''):
        raise EditError('Name the file with letters, digits, hyphens and underscores only, such as my-ontology')
    if kind not in HEADERS:
        raise EditError('Choose ontology, taxonomy, vocabulary or graph')
    if form not in MAKES or (kind != 'graph' and form != 'Turtle'):
        raise EditError('Choose Turtle, or for a graph TriG, N-Triples, N-Quads or JSON-LD')
    title = ' '.join(str(title or '').split())
    if not title:
        raise EditError('Give the new file a title')
    namespace = str(namespace or '').strip()
    try:
        ox.NamedNode(namespace)
    except ValueError:
        raise EditError('Give the namespace as a full IRI, such as https://example.org/my-ontology#') from None
    if not re.match(r'^[a-z][a-z0-9+.-]*:', namespace) or not namespace.endswith(('#', '/')):
        raise EditError('Give the namespace as a full IRI ending in # or /, such as https://example.org/my-ontology#')
    path = Path(folder) / f'{name}{MAKES[form]}'
    taken = next((p for p in (path.with_name(name + ending) for ending in MAKES.values()) if p.exists()), None)
    if taken:
        raise EditError(f'{taken.name} already exists; choose another name')
    text = lambda value: json.dumps(value, ensure_ascii=False)
    words = ' '.join(str(description or '').split())
    more = f' ;\n    dcterms:description {text(words)}@en' if words else ''
    if kind == 'graph' and conforms:
        try:
            more += f' ;\n    dcterms:conformsTo {ox.NamedNode(conforms)}'
        except ValueError:
            raise EditError('Give the ontology the graph is written to by its full address') from None
    header = HEADERS[kind].format(ns=namespace.rstrip('#/'), title=text(title), description=more)
    body = (f'@prefix : <{namespace}> .\n@prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
            '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n@prefix skos: <http://www.w3.org/2004/02/skos/core#> .\n'
            '@prefix dcterms: <http://purl.org/dc/terms/> .\n' + ('@prefix void: <http://rdfs.org/ns/void#> .\n' if kind == 'graph' else '')
            + '\n' + header)
    read = list(ox.parse(body.encode(), format=ox.RdfFormat.TURTLE))        # refuse anything that would not read back
    if form not in ('Turtle', 'TriG'):
        body = ox.serialize(read, format=format_of(path)).decode()
    with open(path, 'x', encoding='utf-8') as handle:
        handle.write(body)
    return path


def _term(value, role: str):
    """A statement part from its JSON form: {"iri": ...}, {"blank": ...} or {"value": ..., "language"?: ..., "datatype"?: ...}."""
    if not isinstance(value, dict):
        raise EditError(f'The {role} must be an object naming an IRI or a value')
    try:
        if set(value) == {'iri'}:
            iri = str(value['iri'])         # the page writes a thing with no name as the address _:b1
            return ox.BlankNode(iri[2:]) if iri.startswith('_:') and role != 'predicate' else ox.NamedNode(iri)
        if set(value) == {'blank'} and role != 'predicate':
            return ox.BlankNode(str(value['blank']))
        if role != 'object':
            raise EditError(f'The {role} of a statement must be an IRI')
        if not set(value) <= {'value', 'language', 'datatype'} or 'value' not in value or ('language' in value and 'datatype' in value):
            raise EditError('A value has text and either a language or a datatype, not both')
        if value.get('language'):
            return ox.Literal(str(value['value']), language=str(value['language']))
        if value.get('datatype'):
            return ox.Literal(str(value['value']), datatype=ox.NamedNode(str(value['datatype'])))
        return ox.Literal(str(value['value']))
    except (ValueError, TypeError) as exc:
        raise EditError(f'The {role} is not valid: {exc}') from None


def statement(item) -> ox.Triple:
    if not isinstance(item, dict) or set(item) - {'graph'} != {'subject', 'predicate', 'object'}:
        raise EditError('A statement has exactly a subject, a predicate and an object, and may name its graph')
    return ox.Triple(_term(item['subject'], 'subject'), _term(item['predicate'], 'predicate'), _term(item['object'], 'object'))


def graph_of(item):
    """The graph a statement names; the file's own unnamed graph where it says null."""
    return ox.DefaultGraph() if item['graph'] is None else _term(item['graph'], 'graph')


def as_json(triple, graphed: bool = False) -> dict:
    """A statement in its JSON form; from a file that can hold named graphs, a quad also says which graph it is in."""
    def part(term):
        if isinstance(term, ox.DefaultGraph):
            return None
        if isinstance(term, ox.NamedNode):
            return {'iri': term.value}
        if isinstance(term, ox.BlankNode):
            return {'blank': term.value}
        out = {'value': term.value}
        if term.language:
            out['language'] = term.language
        elif term.datatype.value != XSD_STRING:
            out['datatype'] = term.datatype.value
        return out
    told = {'subject': part(triple.subject), 'predicate': part(triple.predicate), 'object': part(triple.object)}
    return dict(told, graph=part(triple.graph_name)) if graphed else told


def renamed(quads, names: dict[ox.BlankNode, ox.BlankNode], before: str = ''):
    """The statements one by one, with each blank node called by its place in the order of first use: b1, b2 and on, with
    `before` in front. What each was called is put in `names`."""
    def stable(term):
        if not isinstance(term, ox.BlankNode):
            return term
        if term not in names:
            names[term] = ox.BlankNode(f'{before}b{len(names) + 1}')
        return names[term]
    for q in quads:
        yield ox.Quad(stable(q.subject), q.predicate, stable(q.object), stable(q.graph_name))


def named(quads) -> tuple[list[ox.Quad], dict[ox.BlankNode, ox.BlankNode]]:
    """The statements with their blank nodes renamed, and what each was called."""
    names: dict[ox.BlankNode, ox.BlankNode] = {}
    return list(renamed(quads, names)), names


def _read(path: Path) -> tuple[list[ox.Quad], dict[str, str]]:
    return read_bytes(path.read_bytes(), path)


def read_bytes(raw: bytes, path: Path) -> tuple[list[ox.Quad], dict[str, str]]:
    """The statements and prefixes of a file's bytes, read as the file at `path` would be."""
    try:
        quads, _ = named(ox.parse(raw, format=format_of(path), base_iri=path.resolve().as_uri()))
    except (SyntaxError, ValueError) as exc:
        raise EditError(f'{path.name} cannot be read: {exc}') from None
    prefixes = {}
    for match in PREFIX.finditer(raw):
        name = (match.group(1) or match.group(3) or b'').decode()
        prefixes[name] = (match.group(2) or match.group(4)).decode()
    return quads, prefixes


def same(one: list[ox.Quad], other: list[ox.Quad]) -> bool:
    """Whether two lists of statements say the same, whatever their blank nodes are called."""
    a, b = set(one), set(other)
    if a == b:
        return True
    if len(a) != len(b):
        return False
    blank = lambda q: any(isinstance(t, ox.BlankNode) for t in (q.subject, q.object, q.graph_name))
    if {q for q in a if not blank(q)} != {q for q in b if not blank(q)}:
        return False
    left, right = ox.Dataset(q for q in a if blank(q)), ox.Dataset(q for q in b if blank(q))
    for told in (left, right):
        told.canonicalize(ox.CanonicalizationAlgorithm.UNSTABLE)
    return left == right


def followed(before: list[ox.Quad], after: list[ox.Quad]) -> dict[str, str]:
    """What each blank node that a change gave another place, and so another name, is called now. The two lists say the
    same, so a thing is known by what is said of it and about it; one that looks like another is left out."""
    def told(quads):
        near: dict[ox.BlankNode, list] = {}
        for q in quads:
            for me, other, way in ((q.subject, q.object, 'out'), (q.object, q.subject, 'in')):
                if isinstance(me, ox.BlankNode):
                    near.setdefault(me, []).append((way, q.predicate.value, other, str(q.graph_name)))
        seen = dict.fromkeys(near, '')
        for _ in range(12):
            made = {me: hashlib.sha256(json.dumps(sorted([way, p, seen[o] if o in seen else 'self' if o == me else str(o), '' if g.startswith('_:') else g]
                                                         for way, p, o, g in said)).encode()).hexdigest() for me, said in near.items()}
            settled = len(set(made.values())) == len(set(seen.values()))
            seen = made
            if settled:
                break
        only: dict[str, ox.BlankNode | None] = {}
        for me, mark in seen.items():
            only[mark] = None if mark in only else me
        return only
    old, new = told(before), told(after)
    return {str(was): str(new[mark]) for mark, was in old.items() if was is not None and new.get(mark) is not None and new[mark] != was}


def write_into(raw: bytes, path: Path, quads: list[ox.Quad], wanted: list[ox.Quad], add: list[ox.Quad], remove: list[ox.Quad],
               prefixes: dict[str, str]) -> tuple[bytes, bool]:
    """The file's bytes with a change made in its own text, and whether it had to be written whole instead."""
    from . import jsonld, patch
    fmt, base = format_of(path), path.resolve().as_uri()
    way = jsonld if fmt == ox.RdfFormat.JSON_LD else patch
    try:
        text = way.patch(raw.decode('utf-8'), quads, add, remove, base, fmt).encode('utf-8')
        if not same(read_bytes(text, path)[0], wanted):
            raise patch.CannotPatch('the changed text does not say what the change asked for')
        return text, False
    except (patch.CannotPatch, UnicodeDecodeError, RecursionError, EditError) as exc:
        if way is jsonld:
            raise EditError(f'This change cannot be written into {path.name} without rewriting the rest of it, so nothing was changed: {exc}') from None
    holds = fmt in (ox.RdfFormat.TURTLE, ox.RdfFormat.TRIG)
    data = ox.serialize(wanted if holds_graphs(path) else (q.triple for q in wanted), format=fmt, prefixes=prefixes if holds else None)
    return data, True


def _put(path: Path, data: bytes):
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name + '.')
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(data)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


class EditableFile:
    """One ontology file opened for editing, with its history kept under the cache folder."""

    def __init__(self, path: Path, history: Path):
        self.path = Path(path).resolve()
        if not editable_file(self.path):
            raise EditError('Only a Turtle (.ttl), TriG (.trig), N-Triples (.nt), N-Quads (.nq) or JSON-LD (.jsonld, .json) file can be edited')
        key = hashlib.sha256(str(self.path).encode()).hexdigest()[:24]
        self.history = Path(history) / key
        self.lock = threading.Lock()

    def revision(self) -> str:
        return revision(self.path)

    def changes(self) -> list[dict]:
        log = self.history / 'log.jsonl'
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def apply(self, base_revision: str, add: list, remove: list, note: str = '') -> dict:
        """Apply one change, or refuse it and change nothing. Returns the new revision and what changed."""
        if not isinstance(add, list) or not isinstance(remove, list):
            raise EditError('add and remove are lists of statements')
        if not add and not remove:
            raise EditError('The change adds and removes nothing')
        if len(add) + len(remove) > MAX_STATEMENTS:
            raise EditError(f'One change holds at most {MAX_STATEMENTS} statements')
        adding, removing = [statement(s) for s in add], [statement(s) for s in remove]
        from .handover import keep_marks
        with self.lock:
            current = self.revision()
            if base_revision != current:
                raise StaleError('The file changed since you read it; read it again and repeat the change')
            raw = self.path.read_bytes()
            quads, prefixes = read_bytes(raw, self.path)
            adding, removing = self._placed(quads, add, adding, remove, removing)
            present, gone = set(quads), set(removing)
            keep_marks(quads, gone - set(adding))
            already = [s for s in adding if s in present and s not in gone]
            if already:
                raise EditError('Already in the file: ' + _show(already[0]))
            kept = [t for t in quads if t not in gone]
            for new in dict.fromkeys(adding):
                last = max((i for i, t in enumerate(kept) if t.subject == new.subject and t.graph_name == new.graph_name), default=len(kept) - 1)
                kept.insert(last + 1, new)
            back = gone & set(adding)       # taken out and put back: it stays where it is
            data, whole = write_into(raw, self.path, quads, kept, [s for s in dict.fromkeys(adding) if s not in back],
                                     [s for s in dict.fromkeys(removing) if s not in back], prefixes)
            entry = self._record(current, raw, data, note, whole=whole,
                                 add=[as_json(s, holds_graphs(self.path)) for s in adding],
                                 remove=[as_json(s, holds_graphs(self.path)) for s in removing])
            now = read_bytes(data, self.path)[0]
            return {'revision': entry['after'], 'number': entry['number'], 'added': len(adding), 'removed': len(removing), 'whole': whole,
                    'renamed': followed(kept, now) if set(now) != set(kept) else {}}

    def _placed(self, quads: list, add: list, adding: list, remove: list, removing: list) -> tuple[list, list]:
        """Each statement of a change in its graph: the one it names, else where it stands, or where its subject is."""
        graphs, blanks, homes = {}, set(), {}
        for q in quads:
            graphs.setdefault(q.triple, []).append(q.graph_name)
            blanks.update(t for t in (q.subject, q.object, q.graph_name) if isinstance(t, ox.BlankNode))
            if q.subject not in homes or q.predicate.value == RDF_TYPE and homes[q.subject][0] != RDF_TYPE:
                homes[q.subject] = (q.predicate.value, q.graph_name)
        out, taken = [], []
        for item, triple in zip(remove, removing):
            places = graphs.get(triple, [])
            if 'graph' in item:
                places = [g for g in places if g == graph_of(item)]
            if not places:
                raise EditError('Not in the file, so it cannot be removed: ' + _show(triple))
            taken += [ox.Quad(*triple, g) for g in dict.fromkeys(places)]
        for item, triple in zip(add, adding):
            graph = graph_of(item) if 'graph' in item else homes.get(triple.subject, ('', ox.DefaultGraph()))[1]
            if not holds_graphs(self.path) and not isinstance(graph, ox.DefaultGraph):
                raise EditError(f'{self.path.name} cannot hold named graphs; keep the file as TriG, N-Quads or JSON-LD to use them')
            unknown = next((t for t in (triple.subject, triple.object, graph) if isinstance(t, ox.BlankNode) and t not in blanks), None)
            if unknown is not None:
                raise EditError(f'Nothing without a name in the file is called {unknown.value}')
            out.append(ox.Quad(*triple, graph))
        return out, taken

    def _record(self, current: str, raw: bytes, data: bytes, note: str, **told) -> dict:
        """Put the new bytes in place and note the change, with the file as it was."""
        states = self.history / 'before'
        states.mkdir(parents=True, exist_ok=True)
        original = self.history / ('original' + self.path.suffix)
        if not original.exists():
            original.write_bytes(raw)
        number = len(self.changes()) + 1
        (states / str(number)).write_bytes(raw)
        (states / str(number - KEPT)).unlink(missing_ok=True)
        _put(self.path, data)
        entry = {'number': number, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                 'before': current, 'after': self.revision(), 'note': str(note)[:500], **told}
        with (self.history / 'log.jsonl').open('a') as log:
            log.write(json.dumps(entry) + '\n')
        return entry

    def followed(self) -> bool:
        """Whether every change so far was written into the file's own text."""
        return all(c.get('whole') is False for c in self.changes())

    def undo(self, base_revision: str) -> dict:
        """Undo the last change, when the file is still as that change left it."""
        changes = [c for c in self.changes() if not c.get('undone') and 'undoes' not in c]
        if not changes:
            raise EditError('There is no change to undo')
        last = changes[-1]
        if last['after'] != base_revision:
            raise StaleError('The file changed after the last change; undo would lose that')
        note = f'Undo change {last["number"]}'
        state = self.history / 'before' / str(last['number'])
        data = state.read_bytes() if state.exists() else b''
        if hashlib.sha256(data).hexdigest() == last['before']:
            with self.lock:
                if self.revision() != base_revision:
                    raise StaleError('The file changed after the last change; undo would lose that')
                entry = self._record(base_revision, self.path.read_bytes(), data, note, whole=False, add=last['remove'], remove=last['add'])
            result = {'revision': entry['after'], 'number': entry['number'], 'added': len(last['remove']), 'removed': len(last['add']), 'whole': False}
        elif any('blank' in (s.get(part) or {}) for s in last['add'] + last['remove'] for part in ('subject', 'object', 'graph')):
            raise EditError('The file as it was before this change is no longer kept, and the change concerns a thing with no name, so it cannot be undone')
        else:
            result = self.apply(base_revision, last['remove'], last['add'], note=note)
        log = self.history / 'log.jsonl'
        entries = self.changes()
        for entry in entries:
            if entry['number'] == last['number']:
                entry['undone'] = True
            if entry['number'] == result['number']:
                entry['undoes'] = last['number']
        log.write_text(''.join(json.dumps(e) + '\n' for e in entries))
        return dict(result, undid=last['number'])


def _show(triple) -> str:
    return f'{triple.subject} {triple.predicate} {triple.object}'
