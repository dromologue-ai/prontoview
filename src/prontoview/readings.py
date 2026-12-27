"""Readings a source declares about itself, in open vocabularies (changes 040 to 044).

- Questions (spec 013 Q-01 to Q-03): a SHACL-AF SPARQL select executable, any node with `sh:select`, carries a question
  the source can answer. Its words are its label (`rdfs:label`, `skos:prefLabel` or `sh:name`), its comment says more,
  and `dcterms:subject` or `sh:targetClass` names what it is about. ProntoView runs it read-only over the source and
  shows the answer.
- Presentations (Q-04 to Q-06): a question's `dcterms:type` says how its answer is drawn: "table" (the default),
  "heat map" (rows, columns and a number) or "diagram" (from, to and an optional label). A class or property links to a
  question with `rdfs:seeAlso`, and the question is offered with the term.
- Facets and start points (Q-07, Q-08): a class placed under a concept with `dcterms:subject` is listed under that
  concept, its facet; a header (`owl:Ontology`, `skos:ConceptScheme` or `void:Dataset`) names where to start with
  `void:exampleResource`.
- Pictures and documents (V-22 to V-24): a term's `foaf:depiction`, `foaf:img` or `schema:image` is a picture, and its
  `foaf:page`, `schema:subjectOf` or `dcat:downloadURL` a document. A file beside the source is read and shown; an
  address on the web is offered as a link and never fetched.
- Comparing two data sources (V-25 to V-27): two sources mapped onto one ontology, item by item.

Every answer is plain data; source text is returned as text and never as markup.
"""
from __future__ import annotations

import base64
import mimetypes
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pyoxigraph as ox

from .index import DCT, LABELS, OWL, RDFS, SH, SKOS, TYPE, local_name, source_files

VOID = 'http://rdfs.org/ns/void#'
FOAF = 'http://xmlns.com/foaf/0.1/'
SCHEMA = 'https://schema.org/'
SCHEMA_HTTP = 'http://schema.org/'
DCAT = 'http://www.w3.org/ns/dcat#'

QUESTION_ROWS = 1_000         # the most rows one answer gives
QUESTION_LIMIT = 500          # the most questions a source lists
DRAWINGS = ('table', 'heat map', 'diagram')
PICTURES = (FOAF + 'depiction', FOAF + 'img', SCHEMA + 'image', SCHEMA_HTTP + 'image')
DOCUMENTS = (FOAF + 'page', SCHEMA + 'subjectOf', SCHEMA_HTTP + 'subjectOf', DCAT + 'downloadURL')
PICTURE_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp',
                 '.svg': 'image/svg+xml'}
DOCUMENT_TYPES = {'.pdf': 'application/pdf', '.txt': 'text/plain', '.md': 'text/markdown', '.csv': 'text/csv',
                  '.html': 'text/html', '.htm': 'text/html', '.json': 'application/json'}
FILE_LIMIT = 8 * 1024 * 1024  # the most bytes of one linked file that are read
COMPARE_PAGE = 200            # the most changed items one answer lists


class QuestionError(ValueError):
    """A question ProntoView will not run, with the reason in plain words."""


def _text(store, node, predicates) -> str | None:
    for p in predicates:
        for q in store.quads_for_pattern(node, ox.NamedNode(p), None, None):
            if isinstance(q.object, ox.Literal):
                return q.object.value
    return None


def _label(index, iri: str) -> str:
    row = index.db.execute('SELECT label FROM terms WHERE iri = ?', (iri,)).fetchone()
    return row[0] if row else local_name(iri)


def _named(store, node, predicate: str) -> list[str]:
    return [q.object.value for q in store.quads_for_pattern(node, ox.NamedNode(predicate), None, None) if isinstance(q.object, ox.NamedNode)]


# --- questions and presentations -------------------------------------------------------------------------------------

def _drawing(store, node) -> str:
    said = (_text(store, node, (DCT + 'type',)) or 'table').strip().lower()
    return said if said in DRAWINGS else 'table'


def question_list(index) -> dict:
    """Every question the source declares, in label order, with what it is about and how its answer is drawn."""
    store = index.store
    found = {}
    for q in store.quads_for_pattern(None, ox.NamedNode(SH + 'select'), None, None):
        if isinstance(q.subject, ox.NamedNode) and isinstance(q.object, ox.Literal) and q.subject.value not in found:
            node = q.subject
            words = _text(store, node, (RDFS + 'label', SKOS + 'prefLabel', SH + 'name')) or local_name(node.value)
            about = _named(store, node, DCT + 'subject') + _named(store, node, SH + 'targetClass')
            linked = [x.subject.value for x in store.quads_for_pattern(None, ox.NamedNode(RDFS + 'seeAlso'), node, None)
                      if isinstance(x.subject, ox.NamedNode)]
            found[node.value] = {'iri': node.value, 'words': words,
                                 'comment': _text(store, node, (RDFS + 'comment', SKOS + 'definition', SH + 'description')),
                                 'drawing': _drawing(store, node),
                                 'about': [{'iri': a, 'label': _label(index, a)} for a in dict.fromkeys(about + linked)]}
            if len(found) >= QUESTION_LIMIT:
                break
    items = sorted(found.values(), key=lambda x: (x['words'].lower(), x['iri']))
    return {'total': len(items), 'items': items}


def questions_about(index, iri: str) -> list[dict]:
    """The questions a term is linked to (rdfs:seeAlso) or that are about it (dcterms:subject, sh:targetClass), and
    for an item those about any class it belongs to."""
    wanted = {iri} | {q.object.value for q in index.store.quads_for_pattern(ox.NamedNode(iri), ox.NamedNode(TYPE), None, None)
                      if isinstance(q.object, ox.NamedNode)}
    return [{'iri': q['iri'], 'words': q['words'], 'drawing': q['drawing']}
            for q in question_list(index)['items'] if any(a['iri'] in wanted for a in q['about'])]


_STRING = r'"""(?:[^"\\]|\\.|"(?!""))*"""|\'\'\'(?:[^\'\\]|\\.|\'(?!\'\'))*\'\'\'|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\''
_IRI = r'<[^<>"{}|^`\\\s]*>'
_COMMENT = r'#[^\n]*'


def _bare(query: str) -> str:
    """The query with its strings, addresses and comments taken out, so a keyword is found only where it is one."""
    def blank(found):
        text = found.group(0)
        if text[0] in '?$':
            return '?v'
        if text[0] not in '<#"\'':
            return 'p:'
        return '<>' if text.startswith('<') else ' ' if text.startswith('#') else '""'
    return re.sub(f'{_STRING}|{_IRI}|{_COMMENT}|[?$]\\w+|[A-Za-z_][\\w-]*:[\\w.-]*', blank, query)


def _prefixes(store, node) -> str:
    """SHACL's prefix declarations for a query: each sh:declare of the nodes its sh:prefixes names."""
    lines = []
    for holder in store.quads_for_pattern(node, ox.NamedNode(SH + 'prefixes'), None, None):
        for declared in store.quads_for_pattern(holder.object, ox.NamedNode(SH + 'declare'), None, None):
            prefix = _text(store, declared.object, (SH + 'prefix',))
            namespace = _text(store, declared.object, (SH + 'namespace',))
            if prefix is not None and namespace and re.fullmatch(r'[A-Za-z][\w-]*|', prefix) and re.fullmatch(r'[^<>"{}|^`\\\s]+', namespace):
                lines.append(f'PREFIX {prefix}: <{namespace}>')
    return '\n'.join(dict.fromkeys(lines))


def check_query(text: str) -> str:
    """The query, when it is one ProntoView runs: a SELECT that reaches no other service and changes nothing."""
    bare = _bare(text)
    if re.search(r'\bSERVICE\b', bare, re.IGNORECASE):
        raise QuestionError('A question may not ask another service, so this one is not run')
    if re.search(r'\b(INSERT|DELETE|LOAD|CLEAR|CREATE|DROP|COPY|MOVE|ADD)\b', bare, re.IGNORECASE):
        raise QuestionError('A question may only read, so this one is not run')
    head = re.sub(r'(?is)^\s*((BASE\s*<>|PREFIX\s+[\w-]*:\s*<>)\s*)*', '', bare)
    if not re.match(r'(?i)SELECT\b', head):
        raise QuestionError('Only a SELECT question is run')
    return text


def _cell(index, term) -> dict | None:
    if term is None:
        return None
    if isinstance(term, ox.NamedNode):
        return {'iri': term.value, 'label': _label(index, term.value)}
    if isinstance(term, ox.Literal):
        out = {'value': term.value}
        if term.language:
            out['language'] = term.language
        elif term.datatype and term.datatype.value != 'http://www.w3.org/2001/XMLSchema#string':
            out['datatype'] = term.datatype.value
        return out
    return {'value': str(term)}


def answer(index, iri: str) -> dict:
    """Run one declared question over the source, read-only, and give its answer as rows of cells."""
    store = index.store
    node = ox.NamedNode(iri)
    text = _text(store, node, (SH + 'select',))
    if text is None:
        raise KeyError(iri)
    head = {'iri': iri, 'words': _text(store, node, (RDFS + 'label', SKOS + 'prefLabel', SH + 'name')) or local_name(iri),
            'comment': _text(store, node, (RDFS + 'comment', SKOS + 'definition', SH + 'description')), 'drawing': _drawing(store, node)}
    try:
        query = check_query(text)
        prefixes = _prefixes(store, node)
        results = store.query((prefixes + '\n' if prefixes else '') + query, use_default_graph_as_union=True)
    except QuestionError as exc:
        return dict(head, columns=[], rows=[], complete=True, refusal=str(exc))
    except SyntaxError as exc:
        return dict(head, columns=[], rows=[], complete=True, refusal=f'The question is not valid SPARQL: {exc}')
    if not isinstance(results, ox.QuerySolutions):
        return dict(head, columns=[], rows=[], complete=True, refusal='Only a SELECT question is run')
    columns = [v.value for v in results.variables]
    rows = []
    for solution in results:
        if len(rows) >= QUESTION_ROWS:
            return dict(head, columns=columns, rows=rows, complete=False)
        rows.append([_cell(index, solution[c]) for c in columns])
    return dict(head, columns=columns, rows=rows, complete=True)


# --- facets and start points ----------------------------------------------------------------------------------------

def facets(index) -> dict:
    """The facets of a source: each concept a class is placed under with dcterms:subject, with its classes and, where
    the data is mapped onto it, how many items each has. And the start points its headers name."""
    store = index.store
    # Counted here rather than read from the index's summary, which keeps only the 200 largest classes.
    type_id = index.term_id(TYPE)
    counts = {iri: n for iri, n in index.db.execute(
        "SELECT k.iri, count(DISTINCT e.s) FROM edges e JOIN terms t ON t.id = e.s JOIN terms k ON k.id = e.o "
        "WHERE e.p = ? AND t.layer = 'data' GROUP BY e.o", (type_id,))}
    classes = {OWL + 'Class', RDFS + 'Class'}
    grouped: dict[str, list[str]] = {}
    for q in store.quads_for_pattern(None, ox.NamedNode(DCT + 'subject'), None, None):
        if not (isinstance(q.subject, ox.NamedNode) and isinstance(q.object, ox.NamedNode)):
            continue
        kinds = set(_named(store, q.subject, TYPE))
        if kinds & classes:
            grouped.setdefault(q.object.value, [])
            if q.subject.value not in grouped[q.object.value]:
                grouped[q.object.value].append(q.subject.value)
    order = lambda iri: (_number(_text(store, ox.NamedNode(iri), (SH + 'order',))), _label(index, iri).lower())  # noqa: E731
    out = []
    for facet in sorted(grouped, key=order):
        members = sorted(grouped[facet], key=lambda c: _label(index, c).lower())
        out.append({'iri': facet, 'label': _label(index, facet),
                    'definition': _text(store, ox.NamedNode(facet), (SKOS + 'definition', RDFS + 'comment')),
                    'classes': [{'iri': c, 'label': _label(index, c), 'items': counts.get(c, 0)} for c in members]})
    placed = {c for members in grouped.values() for c in members}
    others = sorted((c for c in counts if c not in placed and not c.startswith((OWL, RDFS, SKOS))), key=lambda c: (_label(index, c).lower(), c))
    starts = []
    for header in (OWL + 'Ontology', SKOS + 'ConceptScheme', VOID + 'Dataset'):
        for q in store.quads_for_pattern(None, ox.NamedNode(TYPE), ox.NamedNode(header), None):
            for s in _named(store, q.subject, VOID + 'exampleResource'):
                if s not in starts and next(iter(store.quads_for_pattern(ox.NamedNode(s), None, None, None)), None) is not None:
                    starts.append(s)
    return {'facets': out, 'start': [{'iri': s, 'label': _label(index, s)} for s in starts],
            # The classes that hold data and lie under no facet, so the data reading can still lead to them (spec 015 D-03).
            'others': [{'iri': c, 'label': _label(index, c), 'items': counts[c]} for c in others]}


def _number(text):
    try:
        return float(text) if text is not None else float('inf')
    except ValueError:
        return float('inf')


# --- pictures and documents -----------------------------------------------------------------------------------------

def _roots(files) -> list[Path]:
    return sorted({Path(f).resolve().parent for f in files})


def _local_path(address: str, roots: list[Path]) -> Path | None:
    """The file a file: address names, when it lies inside a folder the source is read from; else None."""
    url = urlsplit(address)
    if url.scheme != 'file' or url.netloc not in ('', 'localhost'):
        return None
    path = Path(unquote(url.path)).resolve()
    return path if any(root == path.parent or root in path.parents for root in roots) else None


def _kind_of(predicate: str, address: str) -> tuple[str, str | None]:
    suffix = Path(urlsplit(address).path).suffix.lower()
    if predicate in PICTURES:
        return 'picture', PICTURE_TYPES.get(suffix)
    return 'document', DOCUMENT_TYPES.get(suffix) or PICTURE_TYPES.get(suffix)


def linked(index, iri: str, files) -> list[dict]:
    """A term's pictures and documents: each address, what it is, and whether ProntoView can show it from beside the
    source (`local`), only offer it as a link to the web (`web`), or not show at all because it is missing, outside the
    source's folders or of a kind ProntoView does not show (`unavailable`)."""
    roots = _roots(files)
    out = []
    for q in index.store.quads_for_pattern(ox.NamedNode(iri), None, None, None):
        p = q.predicate.value
        if p not in PICTURES + DOCUMENTS or not isinstance(q.object, (ox.NamedNode, ox.Literal)):
            continue
        address = q.object.value
        kind, media = _kind_of(p, address)
        scheme = urlsplit(address).scheme
        entry = {'predicate': p, 'predicate_label': local_name(p), 'address': address, 'kind': kind, 'type': media,
                 'name': Path(unquote(urlsplit(address).path)).name or address}
        if scheme in ('http', 'https'):
            entry['where'] = 'web'
        elif media and (path := _local_path(address, roots)) is not None and path.is_file():
            entry['where'] = 'local'
        else:
            entry['where'] = 'unavailable'
        out.append(entry)
    return sorted(out, key=lambda e: (e['kind'] != 'picture', e['name']))


def read_file(index, iri: str, address: str, files) -> dict:
    """The bytes of one picture or document a term links to, when it lies beside the source and is of a kind ProntoView
    shows. Anything else is refused: no file is read unless a term of this source names it."""
    held = [e for e in linked(index, iri, files) if e['address'] == address]
    if not held:
        raise KeyError(address)
    entry = held[0]
    if entry['where'] != 'local':
        raise PermissionError('ProntoView shows only files that lie beside the source; open this one from its address')
    path = _local_path(address, _roots(files))
    if path is None or not path.is_file():
        raise KeyError(address)
    size = path.stat().st_size
    if size > FILE_LIMIT:
        raise ValueError(f'{entry["name"]} is larger than ProntoView shows ({FILE_LIMIT // (1024 * 1024)} MB)')
    data = path.read_bytes()
    return {'address': address, 'name': entry['name'], 'kind': entry['kind'], 'type': entry['type'] or mimetypes.guess_type(path.name)[0],
            'size': size, 'data': base64.b64encode(data).decode('ascii')}


# --- comparing two data sources -------------------------------------------------------------------------------------

def _statements(index, iri: str) -> set[tuple]:
    out = set()
    for q in index.store.quads_for_pattern(ox.NamedNode(iri), None, None, None):
        if isinstance(q.object, ox.BlankNode):
            continue
        out.add((q.predicate.value, 'iri' if isinstance(q.object, ox.NamedNode) else 'value', q.object.value,
                 getattr(q.object, 'language', None) or None,
                 q.object.datatype.value if isinstance(q.object, ox.Literal) and q.object.datatype else None))
    return out


def _items(index) -> dict[str, str]:
    return dict(index.db.execute("SELECT iri, label FROM terms WHERE layer = 'data' AND out_degree > 0 ORDER BY rank"))


def _shown(index, other, statement) -> dict:
    p, kind, value, language, datatype = statement
    out = {'predicate': p, 'predicate_label': _label(index, p)}
    if kind == 'iri':
        out.update(iri=value, label=_label(index, value) if index.term_id(value) is not None else _label(other, value))
    else:
        out.update(value=value, language=language, datatype=datatype)
    return out


def compare(first, second, offset: int = 0, limit: int = COMPARE_PAGE) -> dict:
    """Two data sources mapped onto one ontology, item by item: the items only in each, and for the items in both, the
    statements each has that the other has not. Items in label order; the changed ones a page at a time."""
    a, b = _items(first), _items(second)
    only_a = [{'iri': i, 'label': a[i]} for i in a if i not in b]
    only_b = [{'iri': i, 'label': b[i]} for i in b if i not in a]
    changed = []
    for iri in a:
        if iri not in b:
            continue
        mine, theirs = _statements(first, iri), _statements(second, iri)
        if mine != theirs:
            changed.append((iri, mine - theirs, theirs - mine))
    offset, limit = max(0, int(offset)), max(1, min(int(limit), COMPARE_PAGE))
    shown = [{'iri': iri, 'label': a[iri], 'first': [_shown(first, second, s) for s in sorted(gone)],
              'second': [_shown(second, first, s) for s in sorted(added)]} for iri, gone, added in changed[offset:offset + limit]]
    return {'items': {'first': len(a), 'second': len(b)}, 'same': sum(1 for i in a if i in b) - len(changed),
            'only_first': only_a[:COMPARE_PAGE], 'only_first_total': len(only_a),
            'only_second': only_b[:COMPARE_PAGE], 'only_second_total': len(only_b),
            'changed': shown, 'changed_total': len(changed), 'offset': offset}


def files_of(source) -> list[Path]:
    return source_files(source)
