"""What a person changed in a graph, as a list of statements added and removed, and the mark of a graph that has been cut
down to what one reader may see (spec 017 GF-14 to GF-16).

Whoever holds a whole graph takes the list and applies it. A graph that was cut down is never put in the whole one's
place: what the reader could not see would be lost. The list is written as SPARQL 1.1 Update, a W3C recommendation, so any
store that keeps to the standard can apply it. The mark is written in the graph itself with two open vocabularies:

    <whole> void:subset <part> .
    <part> a void:Dataset ; dcterms:audience <reader> .
"""
from __future__ import annotations

import json
import uuid

import pyoxigraph as ox

from . import editing

VOID = 'http://rdfs.org/ns/void#'
DATASET, SUBSET = VOID + 'Dataset', VOID + 'subset'
DCT = 'http://purl.org/dc/terms/'
AUDIENCE, TITLE, CONFORMS = DCT + 'audience', DCT + 'title', DCT + 'conformsTo'


def marks(quads) -> list[dict]:
    """The marks among some statements: the whole each part was cut from, the part, whom it was cut for, and the
    statements that say so. A part with no reader named is a description of a dataset and no mark."""
    wholes, readers = {}, {}
    for q in quads:
        if q.predicate.value == SUBSET:
            wholes.setdefault(q.object, []).append(q)
        elif q.predicate.value == AUDIENCE:
            readers.setdefault(q.subject, []).append(q)
    return [{'part': part, 'whole': said[0].subject, 'readers': [q.object for q in readers[part]], 'statements': said + readers[part]}
            for part, said in wholes.items() if part in readers]


def marks_of(store) -> list[dict]:
    """The marks in a store, read without going through the rest of it."""
    named = lambda p: store.quads_for_pattern(None, ox.NamedNode(p), None, None)  # noqa: E731
    return marks([*named(SUBSET), *named(AUDIENCE)])


def mark_statements(whole: str, reader: str, part: str = '') -> list[dict]:
    """The statements that mark a graph as a part of `whole`, cut down for `reader`: an address, or a name in words."""
    whole, reader, part = str(whole or '').strip(), ' '.join(str(reader or '').split()), str(part or '').strip()
    if not reader:
        raise editing.EditError('Say who the graph was cut down for: a name, or a full address')
    part = part or f'urn:uuid:{uuid.uuid4()}'
    for address, what in ((whole, 'the whole graph'), (part, 'this part of it')):
        if not _address(address):
            raise editing.EditError(f'Give {what} a full address, such as https://example.org/graphs/fleet')
    if whole == part:
        raise editing.EditError('The whole graph and the part of it need addresses of their own')
    who = reader if _address(reader) else f'urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, whole + chr(10) + reader)}'
    say = lambda s, p, o: {'subject': {'iri': s}, 'predicate': {'iri': p}, 'object': o, 'graph': None}  # noqa: E731
    return [say(whole, SUBSET, {'iri': part}), say(part, editing.RDF_TYPE, {'iri': DATASET}), say(part, AUDIENCE, {'iri': who})] \
        + ([] if who == reader else [say(who, editing.RDFS_LABEL, {'value': reader})])


def _address(text: str) -> bool:
    try:
        ox.NamedNode(text)
    except ValueError:
        return False
    head = text.split(':', 1)[0]
    return ':' in text and ' ' not in text and (text[len(head):].startswith('://') or head.lower() in ('urn', 'mailto', 'tag', 'did', 'doi', 'tel'))


def keep_marks(quads, removing) -> None:
    """Refuse a change that takes a mark away: a part that no longer says it is one could be taken for the whole."""
    gone = set(removing)
    for mark in marks(quads):
        if gone & set(mark['statements']):
            raise editing.EditError('This graph is a part of a larger one, and the statements that say so stay in it')


class CannotHandOver(editing.EditError):
    """Changes that a list of statements cannot carry."""


def unnamed(told: dict) -> bool:
    """Whether a statement concerns a thing with no name."""
    return any('blank' in (told.get(place) or {}) or str((told.get(place) or {}).get('iri', '')).startswith('_:') for place in ('subject', 'object', 'graph'))


def net(changes: list[dict]) -> tuple[list[dict], list[dict]]:
    """What a file's history comes to: the statements added and removed in the end, with what was undone, or put in and
    taken out again, left out."""
    added: dict[str, dict] = {}
    removed: dict[str, dict] = {}
    for change in changes:
        if change.get('undone') or 'undoes' in change:
            continue
        for told, mine, other in [(s, removed, added) for s in change['remove']] + [(s, added, removed) for s in change['add']]:
            key = json.dumps(told, sort_keys=True)
            if other.pop(key, None) is None:
                mine[key] = told
    return list(added.values()), list(removed.values())


def _quad(told: dict) -> ox.Quad:
    return ox.Quad(*editing.statement(told), editing.graph_of(told) if told.get('graph') else ox.DefaultGraph())


def _block(quads: list[ox.Quad], into: ox.NamedNode | None = None) -> str:
    """Statements between braces as SPARQL writes them, each graph's together; all in the graph `into` when it is given."""
    graphs: dict = {}
    for q in quads:
        graphs.setdefault(into or q.graph_name, []).append(f'{q.subject} {q.predicate} {q.object} .')
    lines = []
    for graph, said in graphs.items():
        named = not isinstance(graph, ox.DefaultGraph)
        lines += ([f'  GRAPH {graph} {{'] if named else []) + [('    ' if named else '  ') + s for s in said] + (['  }'] if named else [])
    return '{\n' + '\n'.join(lines) + '\n}'


def quads_of(add: list[dict], remove: list[dict]) -> tuple[list[ox.Quad], list[ox.Quad]]:
    if any(unnamed(s) for s in add + remove):
        raise CannotHandOver('A change here concerns a thing with no name. Nobody else can tell which one is meant, so the changes '
                             'cannot be handed over as a list. Undo that change, or give the thing an address')
    return [_quad(s) for s in add], [_quad(s) for s in remove]


def as_kept(quads) -> set:
    """Statements as a database may keep them: many write a number or a date its shortest way, so 1.50 comes back as 1.5."""
    store = ox.Store()
    store.extend(quads)
    return set(store)


def update(add: list[dict], remove: list[dict], notes: list[str] = ()) -> str:
    """The changes as SPARQL 1.1 Update. Run a second time, it changes nothing more."""
    adding, removing = quads_of(add, remove)
    parts = ([f'DELETE DATA {_block(removing)}'] if removing else []) + ([f'INSERT DATA {_block(adding)}'] if adding else [])
    text = ''.join('# ' + ' '.join(str(n).split()) + '\n' for n in notes) + ' ;\n'.join(parts) + '\n'
    # The text is run on what it removes before it is given out: exactly what it adds must be left.
    trial = ox.Store()
    trial.extend(removing)
    trial.update(text)
    if set(trial) != as_kept(adding):
        raise CannotHandOver('The list of changes does not say what was changed, so it was not given out')
    return text


def guarded(add: list[ox.Quad], remove: list[ox.Quad], graph: str) -> str:
    """One SPARQL 1.1 Update that makes the whole change, or none of it where the graph no longer holds what it removes."""
    into = ox.NamedNode(graph) if graph else None
    where = _block(remove, into) if remove else '{ }'
    return (f'DELETE {_block(remove, into)}\n' if remove else '') + (f'INSERT {_block(add, into)}\n' if add else '') + f'WHERE {where}\n'
