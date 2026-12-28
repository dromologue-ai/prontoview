"""The index ProntoView keeps for each source it opens.

A source's statements go into an embedded on-disk Oxigraph store, which answers SPARQL and holds every literal. Beside
it, one SQLite file holds what navigation needs at speed: every named term with its label, kind, namespace and degree;
every link between two named terms; the hierarchy edges with child and parent counts; the shapes that target each
class; and a full-text index over labels, synonyms, local names and definitions. The index is built once per source
digest and reused while the source is unchanged.
"""
from __future__ import annotations

from collections import defaultdict
import gzip
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import threading
import time

import pyoxigraph as ox

RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
RDFS = 'http://www.w3.org/2000/01/rdf-schema#'
OWL = 'http://www.w3.org/2002/07/owl#'
SKOS = 'http://www.w3.org/2004/02/skos/core#'
SH = 'http://www.w3.org/ns/shacl#'
DCT = 'http://purl.org/dc/terms/'
PROV = 'http://www.w3.org/ns/prov#'
TYPE = RDF + 'type'

FOAF_NAME, SCHEMA_NAMES = 'http://xmlns.com/foaf/0.1/name', ('https://schema.org/name', 'http://schema.org/name')
LABELS = (SKOS + 'prefLabel', RDFS + 'label', 'http://purl.org/dc/elements/1.1/title', DCT + 'title', FOAF_NAME, *SCHEMA_NAMES)
SYNONYMS = (SKOS + 'altLabel', SKOS + 'hiddenLabel', 'http://www.geneontology.org/formats/oboInOwl#hasExactSynonym',
            'http://www.geneontology.org/formats/oboInOwl#hasRelatedSynonym', SKOS + 'notation')
# The standard roles. A vocabulary declaration adds its own properties to the definition, hierarchy and provenance roles
# (change 036); ProntoView names no implementer's terms itself.
DEFINITIONS = (SKOS + 'definition', 'http://purl.obolibrary.org/obo/IAO_0000115', RDFS + 'comment', DCT + 'description')
# Hierarchy edges: (predicate, True when the subject is the child).
ARC = 'https://dromologue.ai/ns/archetypes#'
IN_GROUP = ARC + 'inGroup'
HIERARCHY = ((RDFS + 'subClassOf', True), (RDFS + 'subPropertyOf', True), (SKOS + 'broader', True),
             (SKOS + 'narrower', False))
# The taxonomy (change 049): a concept scheme holds its top concepts, a collection its members, and a concept the classes
# that fall into it (the builder kit's arc:inGroup). These are hierarchy edges too, so the tree, the map and the focus
# show terms, concepts and classes as one taxonomy.
TAXONOMY = ((SKOS + 'topConceptOf', True), (SKOS + 'hasTopConcept', False), (SKOS + 'member', False), (IN_GROUP, True))
# Skill-O 1.1 lets a class name its concept with dcterms:subject as well. Since dcterms:subject also gives the subject of
# a document or any other item, it is read as a place in the taxonomy only where the term it describes is a class.
SUBJECT = DCT + 'subject'
GROUPING = (IN_GROUP, SUBJECT)
CLASS_TYPES = (OWL + 'Class', RDFS + 'Class')
# A bounded context (Skill-O): which terms apply where. It is part of the ontology, never a record (change 094).
SO = 'https://skill-ontology.ai/ns#'
CONTEXT, INCLUDES = SO + 'Context', SO + 'includes'
# What the provenance view shows: the PROV vocabulary and the Dublin Core source terms, with any a declaration adds.
PROVENANCE = (PROV, DCT + 'source', DCT + 'created', DCT + 'creator', DCT + 'modified', OWL + 'versionInfo')
FORMATS = {'.ttl': ox.RdfFormat.TURTLE, '.nt': ox.RdfFormat.N_TRIPLES, '.nq': ox.RdfFormat.N_QUADS, '.trig': ox.RdfFormat.TRIG,
           '.rdf': ox.RdfFormat.RDF_XML, '.owl': ox.RdfFormat.RDF_XML, '.xml': ox.RdfFormat.RDF_XML,
           '.jsonld': ox.RdfFormat.JSON_LD, '.json': ox.RdfFormat.JSON_LD, '.n3': ox.RdfFormat.N3}
INDEX_VERSION = 10

# The two layers of a source (design: layers). The ontology is the structure and the rules: classes, properties, shapes,
# headers, concept schemes and their concepts, and every term the data uses as a type or a property. The data is
# everything else that has statements: the items that instantiate the ontology. When a data file is mapped onto an
# ontology, every term the ontology's own files describe is in the ontology layer as well.
SCHEMA_TYPES = frozenset({OWL + 'Class', RDFS + 'Class', RDF + 'Property', OWL + 'ObjectProperty', OWL + 'DatatypeProperty',
                          OWL + 'AnnotationProperty', OWL + 'FunctionalProperty', OWL + 'InverseFunctionalProperty',
                          OWL + 'TransitiveProperty', OWL + 'SymmetricProperty', OWL + 'AsymmetricProperty', OWL + 'ReflexiveProperty',
                          OWL + 'IrreflexiveProperty', OWL + 'Ontology', OWL + 'Restriction', RDFS + 'Datatype', OWL + 'DataRange',
                          SH + 'NodeShape', SH + 'PropertyShape', SKOS + 'ConceptScheme', SKOS + 'Concept', SKOS + 'Collection', CONTEXT})
SCHEMA_PREDICATES = frozenset({RDFS + 'subClassOf', RDFS + 'subPropertyOf', RDFS + 'domain', RDFS + 'range',
                               OWL + 'equivalentClass', OWL + 'equivalentProperty', OWL + 'inverseOf', OWL + 'disjointWith',
                               OWL + 'imports', OWL + 'versionIRI', OWL + 'propertyChainAxiom', OWL + 'unionOf', OWL + 'oneOf',
                               SKOS + 'inScheme', SKOS + 'topConceptOf', SKOS + 'hasTopConcept'})


def node_of(iri: str):
    """The node a term's address names: an IRI, or a thing with no name in the file (a blank node), written _:b1."""
    return ox.BlankNode(iri[2:]) if iri.startswith('_:') else ox.NamedNode(iri)


def address(term) -> str | None:
    """How a node is written as a term's address, the other way round from node_of(); nothing for a literal."""
    return None if isinstance(term, ox.Literal) else str(term) if isinstance(term, ox.BlankNode) else term.value


_DIGITS = re.compile(r'(\d+)')


def natural_key(label: str) -> str:
    """A sort key that puts Test 2 before Test 10: case folded, with each run of digits padded to a fixed width."""
    return _DIGITS.sub(lambda m: m.group(1).zfill(12), label.casefold())


_WORDS = re.compile(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+|[^\W\d_]+', re.UNICODE)


def term_key(label: str) -> str:
    """The words of a label, case folded, so that a class "BookingLine", a property "booking_line" and a concept
    "Booking line" are one term of the taxonomy inferred from a source that declares none (change 049)."""
    return ' '.join(w.casefold() for w in _WORDS.findall(label or '')) or (label or '').casefold()


def namespace_of(iri: str) -> str:
    for mark in ('#', '/', ':'):
        cut = iri.rfind(mark)
        if cut > 0 and cut < len(iri) - 1:
            return iri[:cut + 1]
    return iri


def local_name(iri: str) -> str:
    return iri[len(namespace_of(iri)):] or iri


def source_files(source) -> list[Path]:
    if isinstance(source, (list, tuple)):
        return [Path(p) for p in source]
    source = Path(source)
    if source.is_file():
        return [source]
    # A person's own marks beside a source (change 053) are JSON, and never read as JSON-LD statements of the source.
    return sorted(p for p in source.rglob('*') if p.is_file() and _format(p) is not None and '.index' not in p.parts
                  and not p.name.lower().endswith('.prontoview.json'))


def _format(path: Path):
    suffixes = [s.lower() for s in path.suffixes]
    if suffixes and suffixes[-1] == '.gz':
        suffixes = suffixes[:-1]
    return FORMATS.get(suffixes[-1]) if suffixes else None


def digest_of(files: list[Path], ontology: list[Path] = (), roles: dict | None = None) -> str:
    total = hashlib.sha256(f'prontoview-index {INDEX_VERSION}\n'.encode())
    if roles:
        total.update(('roles ' + json.dumps(roles, sort_keys=True) + '\n').encode())
    for path in ontology:
        total.update(f'ontology {Path(path).resolve()}\n'.encode())
    for path in files:
        part = hashlib.sha256()
        with open(path, 'rb') as handle:
            for block in iter(lambda: handle.read(1 << 20), b''):
                part.update(block)
        total.update(f'{path.name} {part.hexdigest()}\n'.encode())
    return total.hexdigest()


# A compressed source may unpack to at most this many bytes (change 033), so a small hostile file cannot unpack without
# end. The default leaves room for ten times the million-statement benchmark; PRONTOVIEW_MAX_UNPACKED raises it.
MAX_UNPACKED = 4 << 30


class SourceTooLarge(ValueError):
    """A compressed source that unpacks to more than the limit."""


class _Capped(io.RawIOBase):
    """A compressed file read through a cap on how much it may unpack to."""

    def __init__(self, path: Path, limit: int):
        self.inner, self.limit, self.read_so_far, self.name = gzip.open(path, 'rb'), limit, 0, str(path)

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        count = self.inner.readinto(buffer)
        self.read_so_far += count
        if self.read_so_far > self.limit:
            raise SourceTooLarge(f'{Path(self.name).name} unpacks to more than {self.limit} bytes; '
                                 'set PRONTOVIEW_MAX_UNPACKED to open it')
        return count

    def close(self):
        self.inner.close()
        super().close()


def max_unpacked() -> int:
    given = os.environ.get('PRONTOVIEW_MAX_UNPACKED', '')
    return int(given) if given.isdigit() and int(given) > 0 else MAX_UNPACKED


def _open_input(path: Path):
    if path.suffix.lower() == '.gz':
        return io.BufferedReader(_Capped(path, max_unpacked()), 1 << 20)
    return open(path, 'rb')


SCHEMA = """
CREATE TABLE terms (id INTEGER PRIMARY KEY, iri TEXT NOT NULL UNIQUE, label TEXT NOT NULL, has_label INTEGER NOT NULL, rank INTEGER,
  kind TEXT, namespace TEXT NOT NULL, out_degree INTEGER NOT NULL, in_degree INTEGER NOT NULL,
  children INTEGER NOT NULL DEFAULT 0, parents INTEGER NOT NULL DEFAULT 0, size INTEGER NOT NULL DEFAULT 1, definition TEXT, synonyms TEXT, deprecated INTEGER NOT NULL DEFAULT 0,
  layer TEXT NOT NULL DEFAULT 'ontology', term_key TEXT);
CREATE TABLE links (s INTEGER NOT NULL, p INTEGER NOT NULL, o INTEGER NOT NULL);
CREATE TABLE tree (parent INTEGER NOT NULL, child INTEGER NOT NULL, via INTEGER NOT NULL);
CREATE TABLE shapes (shape INTEGER NOT NULL, target INTEGER NOT NULL);
CREATE TABLE info (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE VIRTUAL TABLE search USING fts5(label, synonyms, local, definition, tokenize='unicode61 remove_diacritics 2');
"""
TREE_INDEXES = """
CREATE INDEX tree_parent ON tree (parent);
CREATE INDEX tree_child ON tree (child);
"""
INDEXES = """
CREATE TABLE edges AS SELECT l.s AS s, l.p AS p, l.o AS o, ts.rank AS s_rank, tob.rank AS o_rank
  FROM links l JOIN terms ts ON ts.id = l.s JOIN terms tob ON tob.id = l.o;
DROP TABLE links;
CREATE INDEX edges_out ON edges (s, p, o_rank);
CREATE INDEX edges_in ON edges (o, p, s_rank);
CREATE INDEX shapes_target ON shapes (target);
CREATE UNIQUE INDEX terms_rank ON terms (rank);
CREATE INDEX terms_layer ON terms (layer, rank);
CREATE INDEX terms_key ON terms (layer, term_key);
"""


class Index:
    """One opened source: its statements in Oxigraph and its navigation tables in SQLite."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.store = ox.Store.read_only(str(self.folder / 'store'))
        self._local = threading.local()
        self.info = {key: json.loads(value) for key, value in self.db.execute('SELECT key, value FROM info')}

    @property
    def db(self) -> sqlite3.Connection:
        """One read-only connection for each thread, since the server answers requests on several threads at once."""
        connection = getattr(self._local, 'db', None)
        if connection is None:
            connection = sqlite3.connect(f'file:{self.folder / "terms.sqlite"}?mode=ro', uri=True)
            connection.execute('PRAGMA query_only = 1')
            self._local.db = connection
        return connection

    def close(self):
        connection = getattr(self._local, 'db', None)
        if connection is not None:
            connection.close()
            self._local.db = None

    # Small helpers used by the views.
    def term_id(self, iri: str):
        row = self.db.execute('SELECT id FROM terms WHERE iri = ?', (iri,)).fetchone()
        return row[0] if row else None


def default_cache() -> Path:
    """Where indexes and edit histories are kept: PRONTOVIEW_CACHE, or ~/.cache/prontoview."""
    return Path(os.environ.get('PRONTOVIEW_CACHE', Path.home() / '.cache/prontoview'))


def open_source(source, cache: Path | None = None, shapes: list[tuple[str, bytes]] = (), progress=None, ontology=None,
                roles: dict | None = None) -> Index:
    """Open a source, building its index if there is none for this exact content. `ontology`, when given, is the
    ontology a data source is mapped onto: its files are opened with the data, and what they describe is the ontology.
    `roles`, when given, are the definition, hierarchy and provenance properties a vocabulary declaration adds."""
    files = source_files(source)
    if not files:
        raise ValueError(f'No RDF files found at {source}')
    ontology_files = [p for p in source_files(ontology) if p.resolve() not in {f.resolve() for f in files}] if ontology else []
    digest = digest_of(files + ontology_files, ontology_files, roles)
    cache = Path(cache) if cache else default_cache()
    folder = cache / digest
    if not (folder / 'ready.json').exists():
        build(files + ontology_files, folder, digest, shapes, progress, ontology_files, roles)
    return Index(folder)


def _subjects(path: Path) -> set[str]:
    with _open_input(path) as handle:
        return {q.subject.value for q in ox.parse(handle, _format(path), base_iri=path.resolve().as_uri())
                if isinstance(q.subject, ox.NamedNode)}


# A file up to this size is read so that its things with no name (blank nodes) are called what an edit of the file calls
# them: by their place in the order of first use. In a larger one they get names of their own and are not shown as terms.
NAMED_BYTES = 32 << 20
UNNAMED_LIMIT = 200_000     # the most statements about things with no name that are read into the terms


def _load(store, path: Path, before: str) -> bool:
    """Put a file's statements in the store; whether its blank nodes have names that a second reading would give again."""
    from . import editing
    base = path.resolve().as_uri()
    if path.suffix.lower() == '.gz' or path.stat().st_size > NAMED_BYTES:
        with _open_input(path) as handle:
            store.bulk_load(handle, _format(path), base_iri=base)
        return False
    names = {}
    with _open_input(path) as handle:
        store.bulk_extend(editing.renamed(ox.parse(handle, _format(path), base_iri=base), names, before))
    return True


def build(files: list[Path], folder: Path, digest: str, shapes=(), progress=None, ontology=(), roles: dict | None = None) -> dict:
    started = time.perf_counter()
    folder.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='.building-', dir=folder.parent))
    try:
        store = ox.Store(str(work / 'store'))
        unnamed = True
        for number, path in enumerate(files):
            unnamed = _load(store, path, f'f{number + 1}' if number else '') and unnamed
        shape_store = ox.Store()
        for name, data in shapes:
            shape_store.load(data, ox.RdfFormat.TURTLE)
        defined = set()
        for path in ontology:
            defined |= _subjects(path)
        loaded = time.perf_counter()
        stats = _tables(store, shape_store, work / 'terms.sqlite', digest, [p.name for p in files], defined,
                        [p.name for p in ontology], roles or {}, unnamed)
        store.flush()
        store.optimize()
        del store
        stats.update(load_seconds=round(loaded - started, 2), build_seconds=round(time.perf_counter() - started, 2))
        (work / 'ready.json').write_text(json.dumps(stats))
        if folder.exists():
            shutil.rmtree(folder)
        os.replace(work, folder)
        return stats
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise


def _tables(store, shape_store, path: Path, digest: str, names: list[str], defined=frozenset(), ontology_names=(), roles=None,
            unnamed: bool = False) -> dict:
    roles = roles or {}
    ids: dict[str, int] = {}
    schema = set()      # ids of terms in the ontology layer
    predicates = set()  # ids of terms used as a predicate
    out_degree, in_degree = defaultdict(int), defaultdict(int)
    labels, label_rank, synonyms, definitions, kinds = {}, {}, defaultdict(list), {}, {}
    deprecated = set()
    db = sqlite3.connect(path)
    db.executescript('PRAGMA journal_mode = OFF; PRAGMA synchronous = OFF;' + SCHEMA)
    hierarchy = dict(HIERARCHY + TAXONOMY, **{p: bool(child) for p, child in roles.get('hierarchy', [])})
    label_order = {p: i for i, p in enumerate(LABELS)}
    definition_order = {p: i for i, p in enumerate(tuple(DEFINITIONS) + tuple(roles.get('definition', [])))}
    links, tree, subjects = [], [], []
    class_ids = set()
    triples = 0
    about: dict[str, list] = defaultdict(list)     # what is said of each thing with no name
    leads: list[tuple[int, int, str]] = []          # the statements about named terms that lead to one
    held = 0

    def ident(iri):
        found = ids.get(iri)
        if found is None:
            found = ids[iri] = len(ids) + 1
        return found

    def say(sid, predicate, obj):
        """A label, definition or other name that a literal gives a term."""
        if predicate in label_order:
            rank = label_order[predicate] * 2 + (0 if obj.language in (None, 'en') or (obj.language or '').startswith('en') else 1)
            if rank < label_rank.get(sid, 99):
                labels[sid], label_rank[sid] = obj.value, rank
            else:
                synonyms[sid].append(obj.value)
        elif predicate in definition_order:
            current = definitions.get(sid)
            if current is None or definition_order[predicate] < current[0]:
                definitions[sid] = (definition_order[predicate], obj.value)
        elif predicate in SYNONYMS:
            synonyms[sid].append(obj.value)
        elif predicate == OWL + 'deprecated' and obj.value in ('true', '1'):
            deprecated.add(sid)

    def called(iri, tid):
        """What a term with no label is called: the last part of its address, or for a thing with no name what it is."""
        if not iri.startswith('_:'):
            return local_name(iri)
        kind = ids.get(kinds.get(tid))
        return f"{(labels.get(kind) or local_name(kinds[tid])) if tid in kinds else 'Thing'} (no name, {iri[2:]})"

    def flush():
        db.executemany('INSERT INTO links VALUES (?, ?, ?)', links)
        db.executemany('INSERT INTO tree VALUES (?, ?, ?)', tree)
        links.clear(); tree.clear()

    for quad in store.quads_for_pattern(None, None, None, None):
        triples += 1
        subject, predicate, obj = quad.subject, quad.predicate.value, quad.object
        if not isinstance(subject, ox.NamedNode):
            if unnamed and held < UNNAMED_LIMIT:
                held += 1
                about[str(subject)].append(quad)
            continue
        sid = ident(subject.value)
        out_degree[sid] += 1
        predicates.add(ident(predicate))
        schema.add(ident(predicate))
        structural = predicate in SCHEMA_PREDICATES or predicate.startswith(SH)
        if structural:
            schema.add(sid)
        if isinstance(obj, ox.NamedNode):
            o = obj.value
            oid, pid = ident(o), ident(predicate)
            in_degree[oid] += 1
            links.append((sid, pid, oid))
            if structural:
                schema.add(oid)
            if predicate == TYPE:
                schema.add(oid)
                if o in CLASS_TYPES:
                    class_ids.add(sid)
                if o in SCHEMA_TYPES:
                    schema.add(sid)
                if sid not in kinds:
                    kinds[sid] = o
            if predicate in hierarchy:
                tree.append((oid, sid, pid) if hierarchy[predicate] else (sid, oid, pid))
            elif predicate == SUBJECT:
                subjects.append((oid, sid, pid))
            if len(links) >= 200_000:
                flush()
        elif isinstance(obj, ox.Literal):
            say(sid, predicate, obj)
        elif unnamed:
            leads.append((sid, ident(predicate), str(obj)))
    names_of = {tid: iri for iri, tid in ids.items()} if leads else {}
    is_item = {sid: sid not in schema and names_of[sid] not in defined for sid, _, _ in leads}
    things = {} if held >= UNNAMED_LIMIT else _things(about, [(is_item[sid], name) for sid, _, name in leads])
    for name in things:
        ident(name)

    def follow(sid, pid, name):
        """A link to a thing with no name, or to each member of a list, so that both can be followed."""
        ends = [name] if name in things else [e for e in (address(m) for m in _members(about, name)) if e and (e in things or not e.startswith('_:'))]
        for end in ends:
            oid = ident(end)
            in_degree[oid] += 1
            links.append((sid, pid, oid))
    for sid, pid, name in leads:
        if is_item[sid]:
            follow(sid, pid, name)
    for name, quads in things.items():
        sid = ident(name)
        for quad in quads:
            predicate, obj = quad.predicate.value, quad.object
            pid = ident(predicate)
            out_degree[sid] += 1
            schema.add(pid)
            predicates.add(pid)
            if isinstance(obj, ox.Literal):
                say(sid, predicate, obj)
            elif isinstance(obj, ox.BlankNode):
                follow(sid, pid, str(obj))
            else:
                oid = ident(obj.value)
                in_degree[oid] += 1
                links.append((sid, pid, oid))
                if predicate == TYPE:
                    schema.add(oid)
                    kinds.setdefault(sid, obj.value)
    flush()
    db.executemany('INSERT INTO tree VALUES (?, ?, ?)', [edge for edge in subjects if edge[1] in class_ids])
    db.executescript(TREE_INDEXES)
    children = dict(db.execute('SELECT parent, count(DISTINCT child) FROM tree GROUP BY parent'))
    parents = dict(db.execute('SELECT child, count(DISTINCT parent) FROM tree GROUP BY child'))
    rows = []
    for iri, tid in ids.items():
        label = labels.get(tid)
        layer = 'ontology' if tid in schema or iri in defined else 'data'
        rows.append((tid, iri, label if label is not None else called(iri, tid), int(label is not None),
                     kinds.get(tid), namespace_of(iri), out_degree.get(tid, 0), in_degree.get(tid, 0),
                     children.get(tid, 0), parents.get(tid, 0), definitions.get(tid, (0, None))[1],
                     '\n'.join(synonyms.get(tid, ())) or None, int(tid in deprecated), layer,
                     term_key(label if label is not None else called(iri, tid))))
    sizes = _subtree_sizes(db)
    rows = [r[:10] + (sizes.get(r[0], 1),) + r[10:] for r in rows]
    db.executemany('INSERT INTO terms VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', rows)
    db.executemany('INSERT INTO search (rowid, label, synonyms, local, definition) VALUES (?, ?, ?, ?, ?)',
                   ((r[0], r[2], r[12] or '', local_name(r[1]), r[11] or '') for r in rows if r[6]))
    shape_rows = []
    for shape_graph in (store, shape_store):
        for quad in shape_graph.quads_for_pattern(None, ox.NamedNode(SH + 'targetClass'), None, None):
            if isinstance(quad.subject, ox.NamedNode) and isinstance(quad.object, ox.NamedNode):
                shape_rows.append((ident_or_add(db, ids, quad.subject.value), ident_or_add(db, ids, quad.object.value)))
    db.executemany('INSERT INTO shapes VALUES (?, ?)', sorted(set(shape_rows)))
    # One global order by label, so a relation group of any size is read in label order straight from an index.
    order = sorted(db.execute('SELECT id, label, iri FROM terms'), key=lambda row: (natural_key(row[1]), row[2]))
    db.executemany('UPDATE terms SET rank = ? WHERE id = ?', ((position, row[0]) for position, row in enumerate(order)))
    db.executescript(INDEXES)
    namespaces = [list(r) for r in db.execute(
        "SELECT namespace, count(*) FROM terms WHERE out_degree > 0 AND iri NOT LIKE '\\_:%' ESCAPE '\\' GROUP BY namespace ORDER BY count(*) DESC LIMIT 50")]
    stats = {'digest': digest, 'files': names, 'triples': triples, 'terms': len(ids),
             'subjects': sum(1 for r in rows if r[6]), 'namespaces': namespaces, 'index_version': INDEX_VERSION,
             'layers': {'ontology': sum(1 for r in rows if r[6] and r[14] == 'ontology' and r[4] not in (OWL + 'Ontology', SKOS + 'ConceptScheme')),
                        'data': sum(1 for r in rows if r[6] and r[14] == 'data')},
             'ontology_files': list(ontology_names), 'roles': roles}
    stats['graphs'] = sorted(address(g) for g in itertools.islice(store.named_graphs(), 200))
    stats['names'] = _names(store, defined)
    stats['untyped'] = sum(1 for r in rows if r[6] and r[14] == 'data' and r[4] is None)
    stats['data_classes'], stats['data_properties'] = _data_use(db, store, ids, predicates, {r[0] for r in rows if r[14] == 'data'})
    db.executemany('INSERT INTO info VALUES (?, ?)', ((k, json.dumps(v)) for k, v in stats.items()))
    db.execute('ANALYZE')
    db.commit()
    db.close()
    return stats


# How a file names the ontology or the rules its data is written to: OWL's imports, Dublin Core's conformsTo, SHACL's shapesGraph.
NAMES = (OWL + 'imports', DCT + 'conformsTo', SH + 'shapesGraph')


def _names(store, defined) -> list[str]:
    found = []
    for p in NAMES:
        for n, q in enumerate(store.quads_for_pattern(None, ox.NamedNode(p), None, None)):
            if n >= 200:
                break
            if isinstance(q.object, ox.NamedNode) and address(q.subject) not in defined:
                found.append(q.object.value)
    return list(dict.fromkeys(found))[:20]


def _members(about: dict, head: str) -> list:
    """The members of the RDF list that starts at a blank node; none when it is not a list."""
    out, seen = [], set()
    while head in about and head not in seen:
        seen.add(head)
        cell = {q.predicate.value: q.object for q in about[head]}
        if RDF + 'first' not in cell:
            break
        out.append(cell[RDF + 'first'])
        head = str(cell.get(RDF + 'rest'))
    return out


def _things(about: dict, leads: list[tuple[bool, str]]) -> dict:
    """The blank nodes that are data: things a file describes without giving them an address. Those that make up an
    ontology, such as its restrictions, its rules and its lists, are not, nor is what is only said of a class, a property
    or another term of the ontology. A thing is data when an item leads to it (the leads say which do), or nothing does."""
    def structure(quad) -> bool:
        p, o = quad.predicate.value, quad.object
        return (p in SCHEMA_PREDICATES or p.startswith((SH, OWL)) and p != OWL + 'sameAs'
                or p == TYPE and isinstance(o, ox.NamedNode) and (o.value in SCHEMA_TYPES or o.value.startswith((OWL, RDFS, SH))))
    led = {name for _, name in leads} | {str(q.object) for quads in about.values() for q in quads if isinstance(q.object, ox.BlankNode)}
    queue = [name for data, name in leads if data] + [name for name in about if name not in led]
    found, seen = {}, set()
    while queue:
        name = queue.pop()
        quads = about.get(name)
        if quads is None or name in seen:
            continue
        seen.add(name)
        if not any(q.predicate.value == RDF + 'first' for q in quads):
            if any(structure(q) for q in quads):
                continue
            found[name] = quads
        queue += [str(q.object) for q in quads if isinstance(q.object, ox.BlankNode)]
    return {name: about[name] for name in about if name in found}


# Vocabularies any ontology may use without defining them.
COMMON = (RDF, RDFS, OWL, SKOS, SH, DCT, PROV, 'http://purl.org/dc/elements/1.1/', 'http://www.w3.org/2001/XMLSchema#',
          'http://xmlns.com/foaf/0.1/', 'http://schema.org/', 'https://schema.org/', 'http://rdfs.org/ns/void#',
          # The builder kit's archetypes and review terms, which ProntoView ships and every wizard ontology imports.
          'https://dromologue.ai/ns/archetypes#', 'https://dromologue.ai/ns/review#')


def _data_use(db, store, ids, predicates, data_ids, scan: int = 20_000) -> tuple[list, list]:
    """What the data uses, worked out once when the index is built, so the overview reads it at once: each class its
    items belong to with how many (the first 200), and each property outside the common vocabularies that an item uses.
    A property is looked for among its first statements only, so one used only deep in a huge source may be missed."""
    type_id = ids.get(TYPE)
    classes = [list(r) for r in db.execute(
        "SELECT e.o, count(DISTINCT e.s) FROM edges e JOIN terms t ON t.id = e.s JOIN terms k ON k.id = e.o "
        "WHERE e.p = ? AND t.layer = 'data' GROUP BY e.o ORDER BY count(DISTINCT e.s) DESC, min(k.rank) LIMIT 200", (type_id,))] if type_id and data_ids else []
    used = []
    if data_ids:
        names = {v: k for k, v in ids.items() if v in predicates}
        for pid, iri in sorted(names.items()):
            if any(iri.startswith(c) for c in COMMON):
                continue
            for n, quad in enumerate(store.quads_for_pattern(None, ox.NamedNode(iri), None, None)):
                if n >= scan:
                    break
                if ids.get(address(quad.subject)) in data_ids:
                    used.append(pid)
                    break
    return classes, used


def _subtree_sizes(db) -> dict[int, int]:
    """How many terms lie under each term in the hierarchy, itself included, for the map. A term with several parents
    is counted under each; a cycle is cut where it closes."""
    below: dict[int, list[int]] = defaultdict(list)
    for parent, child in db.execute('SELECT DISTINCT parent, child FROM tree'):
        below[parent].append(child)
    sizes: dict[int, int] = {}
    for start in list(below):
        if start in sizes:
            continue
        stack, open_ = [(start, iter(below[start]))], {start}
        while stack:
            node, pending = stack[-1]
            child = next(pending, None)
            if child is None:
                stack.pop(); open_.discard(node)
                sizes[node] = 1 + sum(sizes.get(c, 1) for c in below.get(node, ()) if c not in open_)
            elif child not in sizes and child not in open_ and child in below:
                open_.add(child); stack.append((child, iter(below[child])))
    return sizes


def ident_or_add(db, ids, iri):
    """The id of a term named only by the shapes, added to the terms with no statements of its own."""
    found = ids.get(iri)
    if found is None:
        found = ids[iri] = len(ids) + 1
        db.execute('INSERT INTO terms (id, iri, label, has_label, namespace, out_degree, in_degree) VALUES (?, ?, ?, 0, ?, 0, 0)',
                   (found, iri, local_name(iri), namespace_of(iri)))
    return found
