"""The ontology builder: the archetypes of modelling in colour, their usual rules, the open vocabulary terms offered for
each, the review marks of a draft, and the full check of an ontology against the stored standards.

The archetypes, their colours, usual attributes, links and plug-in points are the work of Peter Coad, Eric Lefebvre and
Jeff De Luca, "Java Modeling in Color with UML: Enterprise Components and Process" (Prentice Hall, 1999), chapter 1.

Everything here reads one kit, kept in builder/ beside this package and installed inside it. The kit's home is this
repository (change 034): builder/ and the ontology skills in skills/ are kept here, and KIT-LOCK.json records
each file; `drift()` compares the kit with its lock, and the tests fail when the two differ, so the page, the MCP tools and the skill work to the
same archetypes, rules and standards (spec 002 B-01 to B-06).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from functools import lru_cache
from pathlib import Path

import pyoxigraph as ox

from .index import node_of

HERE = Path(__file__).resolve().parent
ARC = 'https://dromologue.ai/ns/archetypes#'
RV = 'https://dromologue.ai/ns/review#'
SKOS = 'http://www.w3.org/2004/02/skos/core#'
RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
RDFS = 'http://www.w3.org/2000/01/rdf-schema#'
OWL = 'http://www.w3.org/2002/07/owl#'
SH = 'http://www.w3.org/ns/shacl#'
CREDIT = ('The archetypes are from Peter Coad, Eric Lefebvre and Jeff De Luca, Java Modeling in Color with UML: '
          'Enterprise Components and Process, Prentice Hall, 1999, chapter 1.')
# Each archetype's colour as the book gives it, its usual rules, and the order the book's checklist asks about it.
ARCHETYPES = (
    ('MomentInterval', 'pink', 'MomentIntervalUsual'),
    ('MomentIntervalDetail', 'pink', 'MomentIntervalDetailUsual'),
    ('Role', 'yellow', 'RoleUsual'),
    ('Description', 'blue', 'DescriptionUsual'),
    ('Party', 'green', 'PartyPlaceThingUsual'),
    ('Place', 'green', 'PartyPlaceThingUsual'),
    ('Thing', 'green', 'PartyPlaceThingUsual'),
    ('PartyPlaceThing', 'green', 'PartyPlaceThingUsual'),
)
# The colour archetypes of the Dromologue method, which the six ontology skills write with dmo:archetype, each read as the
# kit's archetype of the same meaning (change 094).
DMO = 'https://ontology.dromologue.ai/method#'
METHOD = {DMO + 'MomentInterval': ARC + 'MomentInterval', DMO + 'Role': ARC + 'Role', DMO + 'Description': ARC + 'Description',
          DMO + 'Thing': ARC + 'PartyPlaceThing'}
USUAL = {ARC + name: ARC + usual for name, _, usual in ARCHETYPES}


def home() -> Path:
    """The kit: inside the installed package, or at the top of a checkout."""
    for base in (HERE / 'builder', HERE.parent.parent / 'builder'):
        if (base / 'KIT-LOCK.json').exists():
            return base
    raise FileNotFoundError('The builder kit is missing: reinstall ProntoView')


def skills_home() -> list[Path]:
    """The folder of skills ProntoView ships, beside the kit: the six ontology skills, copied whole from their source and
    held under the kit's lock (change 074), and ProntoView's own prontoview-ontology-wizard."""
    return [home().parent / 'skills']


# The ontology skills ProntoView ships (change 074), each copied whole and held under the kit's lock.
ONTOLOGY_SKILLS = ('create-an-agent-skill', 'create-an-ontology', 'create-an-ontology-from-documents', 'extend-an-ontology',
                   'map-an-ontology-to-data', 'test-an-ontology')
# Each locked folder and where it sits: the kit's own inside the kit's folder; the shipped skills in the top-level
# skills/ folder beside it, where a person downloading ProntoView sees them.
LOCKED = (('kit', ''), ('standards', ''), *((f'skills/{name}', '..') for name in ONTOLOGY_SKILLS))


def drift(base: Path | None = None) -> list[str]:
    """Each file of the kit that differs from KIT-LOCK.json, in words; empty when the copy is whole."""
    base = base or home()
    want = json.loads((base / 'KIT-LOCK.json').read_text(encoding='utf-8'))['files']
    have = {}
    for top, up in LOCKED:
        folder = (base / up / top) if up else (base / top)
        for p in sorted(folder.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:
                have[f'{top}/{p.relative_to(folder).as_posix()}'] = hashlib.sha256(p.read_bytes()).hexdigest()
    for name in ('ontology_check.py', 'standards.py'):
        if (base / name).exists():
            have[name] = hashlib.sha256((base / name).read_bytes()).hexdigest()
    out = []
    for k in sorted(set(want) | set(have)):
        if k not in have:
            out.append(f'{k}: missing from the kit')
        elif k not in want:
            out.append(f'{k}: not in KIT-LOCK.json')
        elif want[k] != have[k]:
            out.append(f'{k}: differs from KIT-LOCK.json')
    return out


@lru_cache(maxsize=1)
def kit_store() -> ox.Store:
    """The archetype ontology and the archetypes' usual rules, so a shape's sh:node arc:...Usual can be checked."""
    store = ox.Store()
    for name in ('archetypes.ttl', 'archetype-shapes.ttl'):
        store.load((home() / 'kit' / name).read_bytes(), ox.RdfFormat.TURTLE)
    return store


def _literal(store, s: str, p: str) -> str | None:
    for q in store.quads_for_pattern(ox.NamedNode(s), ox.NamedNode(p), None, None):
        if isinstance(q.object, ox.Literal):
            return q.object.value
    return None


@lru_cache(maxsize=1)
def archetypes() -> list[dict]:
    """The archetypes in the order of the book's checklist: name, colour, definition and usual rules."""
    store = kit_store()
    return [{'iri': ARC + name, 'label': _literal(store, ARC + name, SKOS + 'prefLabel') or name, 'colour': colour,
             'definition': _literal(store, ARC + name, SKOS + 'definition') or '', 'usual': ARC + usual,
             'usual_label': _literal(store, ARC + usual, RDFS + 'label') or usual}
            for name, colour, usual in ARCHETYPES]


@lru_cache(maxsize=1)
def open_terms() -> dict:
    return json.loads((home() / 'kit' / 'open-terms.json').read_text(encoding='utf-8'))


def offered(archetype: str) -> list[dict]:
    """The open terms offered for one archetype, and those offered for any, each with its full IRI."""
    ot = open_terms()
    name = archetype.removeprefix(ARC)
    if name in ('Place', 'Thing', 'PartyPlaceThing') and name not in ot['archetypes']:
        name = 'Party'
    out = []
    for t in ot['archetypes'].get(name, []) + ot['archetypes'].get('Any', []):
        prefix, local = t['term'].split(':', 1)
        out.append({**t, 'iri': ot['vocabularies'][prefix] + local})
    return out


def kit() -> dict:
    """What the page's builder needs: the archetypes, the open terms for each and the statements of the usual rules."""
    statements = []
    for q in sorted(kit_store().quads_for_pattern(None, None, None, None), key=str):
        statements.append({'s': _part(q.subject), 'p': q.predicate.value, 'o': _part(q.object)})
    return {'archetypes': archetypes(), 'offered': {a['iri']: offered(a['iri']) for a in archetypes()},
            'statements': statements, 'credit': CREDIT, 'version': open_terms().get('version')}


def _part(term) -> dict:
    if isinstance(term, ox.NamedNode):
        return {'iri': term.value}
    if isinstance(term, ox.BlankNode):
        return {'blank': 'kit-' + term.value}
    if term.language:
        return {'value': term.value, 'language': term.language}
    return {'value': term.value, 'datatype': term.datatype.value} if term.datatype else {'value': term.value}


def archetype_of(store, iri: str) -> dict | None:
    """The archetype a class names with arc:archetype, or with the ontology skills' dmo:archetype, with its colour."""
    for predicate in (ARC + 'archetype', DMO + 'archetype'):
        for q in store.quads_for_pattern(node_of(iri), ox.NamedNode(predicate), None, None):
            named = METHOD.get(q.object.value, q.object.value) if isinstance(q.object, ox.NamedNode) else None
            for a in archetypes():
                if named == a['iri']:
                    return {'iri': a['iri'], 'label': a['label'], 'colour': a['colour']}
    return None


def thing_statements(namespace: str, name: str, label: str, definition: str, archetype: str) -> list[dict]:
    """A new class that follows an archetype, as statements: the class, its label and definition, its archetype, and a
    shape that attaches the archetype's usual rules at warning severity. The archetype is named, never made a superclass."""
    if archetype not in USUAL:
        raise ValueError('archetype must be one of ' + ', '.join(a['iri'] for a in archetypes()))
    if not name or not all(ch.isalnum() or ch in '-_' for ch in name):
        raise ValueError('name must be letters, digits, - and _')
    cls, shape = namespace + name, namespace + name + 'Usual'
    iri = lambda v: {'iri': v}  # noqa: E731
    text = lambda v: {'value': v}  # noqa: E731
    made = [(cls, RDF_TYPE, iri(OWL + 'Class')), (cls, RDFS + 'label', text(label or name)),
            (cls, ARC + 'archetype', iri(archetype)),
            (shape, RDF_TYPE, iri(SH + 'NodeShape')), (shape, SH + 'targetClass', iri(cls)),
            (shape, SH + 'severity', iri(SH + 'Warning')), (shape, SH + 'node', iri(USUAL[archetype])),
            (shape, RDFS + 'label', text(f'Usual rules of {label or name}'))]
    if definition:
        made.append((cls, SKOS + 'definition', text(definition)))
    return [{'subject': {'iri': s}, 'predicate': {'iri': p}, 'object': o} for s, p, o in made]


def proposals(store) -> list[dict]:
    """Every term of a draft still marked as proposed, with its confidence, evidence and any open term offered."""
    out = []
    for q in store.quads_for_pattern(None, ox.NamedNode(RV + 'status'), ox.NamedNode(RV + 'Proposed'), None):
        s = q.subject
        if not isinstance(s, ox.NamedNode):
            continue
        get = lambda p: _literal(store, s.value, RV + p)  # noqa: E731
        offer = [x.object.value for x in store.quads_for_pattern(s, ox.NamedNode(RV + 'offer'), None, None)
                 if isinstance(x.object, ox.NamedNode)]
        out.append({'iri': s.value, 'label': _literal(store, s.value, RDFS + 'label') or s.value,
                    'confidence': get('confidence'), 'quote': get('quote'), 'document': get('document'),
                    'location': get('location'), 'evidence': get('evidence'), 'offer': offer,
                    'archetype': archetype_of(store, s.value)})
    return sorted(out, key=lambda p: p['label'].lower())


def decision_statements(store, iri: str, decision: str) -> tuple[list[dict], list[dict]]:
    """What accepting or rejecting a proposal changes, as (add, remove). Accepting takes the review marks away and keeps
    the term; rejecting takes the term away with every statement about it and its usual-rules shape."""
    if decision not in ('accept', 'reject'):
        raise ValueError('decision must be accept or reject')
    node = ox.NamedNode(iri)
    about = list(store.quads_for_pattern(node, None, None, None))
    if not any(q.predicate.value == RV + 'status' for q in about):
        raise ValueError(f'{iri} is not a proposal')
    if decision == 'accept':
        gone = [q for q in about if q.predicate.value.startswith(RV)]
    else:
        gone = about + [q for shape in store.quads_for_pattern(None, ox.NamedNode(SH + 'targetClass'), node, None)
                        if shape.subject.value.endswith('Usual')
                        for q in store.quads_for_pattern(shape.subject, None, None, None)]
    remove = [{'subject': _part(q.subject), 'predicate': {'iri': q.predicate.value}, 'object': _part(q.object)}
              for q in gone if isinstance(q.subject, ox.NamedNode) and not isinstance(q.object, ox.BlankNode)]
    return [], remove


class RemoteContextError(RuntimeError, ValueError):
    """A JSON-LD file whose context would be fetched over the network (change 033)."""


def remote_contexts(path: Path) -> list[str]:
    """What a JSON-LD file would fetch to be read: every @context or @import given as an address rather than inline.
    The validator's reader (rdflib) fetches these, so ProntoView refuses such a file before reading it; nothing a file
    says makes ProntoView reach another machine. Files of other formats fetch nothing and give an empty list."""
    if path.suffix.lower() not in ('.jsonld', '.json'):
        return []
    try:
        document = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, OSError):
        return []  # the validator reports it as unreadable
    found: list[str] = []

    def context(value):
        for item in value if isinstance(value, list) else [value]:
            if isinstance(item, str):
                found.append(item)
            elif isinstance(item, dict):
                if isinstance(item.get('@import'), str):
                    found.append(item['@import'])
                walk(item)

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == '@context':
                    context(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(document)
    return found


def validate(files: list[Path], robot: str | None = None, questions: Path | None = None) -> dict:
    """Every check of the skill's validator on the files: syntax, standard terms, SHACL, the builder's own rules, records
    broken on purpose, round trips and, with Java and ROBOT, OWL 2 DL and a reasoner. Needs the validate extra."""
    try:
        import pyshacl  # noqa: F401
        import rdflib  # noqa: F401
    except ImportError as exc:
        raise RuntimeError('prontoview validate needs rdflib and pySHACL: pip install "prontoview[validate]"') from exc
    for f in files:
        remote = remote_contexts(Path(f))
        if remote:
            raise RemoteContextError(f'{Path(f).name} names a JSON-LD context to fetch from elsewhere ({remote[0]}); '
                                     'ProntoView reaches no other machine, so give the context inline')
    spec = importlib.util.spec_from_file_location('prontoview_ontology_check', home() / 'ontology_check.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    report = module.check([Path(f) for f in files], home() / 'standards', home() / 'kit', robot,
                          str(questions) if questions else None)
    return report.as_json()


# Reading a hierarchy a team already has (change 049): a taxonomy, a class tree, or an outline typed or pasted as
# indented lines. Each entry is asked the kit's questions (kit/classify.json): is it a class, a kind of item the records
# hold one by one, or a concept, a name that sorts or gathers things; and, for a class, which archetype it follows. The
# builder proposes an answer for each from the shape of the hierarchy and the words of the label, and writes a draft in
# which every entry is marked as proposed, so the person decides each in the review queue or in conversation.
HIERARCHY_LIMIT = 2_000
DCT = 'http://purl.org/dc/terms/'


@lru_cache(maxsize=1)
def classify_kit() -> dict:
    return json.loads((home() / 'kit' / 'classify.json').read_text(encoding='utf-8'))


def _outline(text: str) -> list[tuple[str, str | None, str | None]]:
    """(key, label, parent key) for each line of an indented outline. A line's parent is the nearest line above it that is
    indented less. Bullets and numbering at the start of a line are dropped."""
    import re
    entries, stack = [], []   # stack of (indent, key)
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        expanded = raw.replace('\t', '    ')
        indent = len(expanded) - len(expanded.lstrip())
        label = re.sub(r'^(?:[-*+\u2022]|\d+[.)])\s+', '', expanded.strip()).strip()
        if not label:
            continue
        while stack and stack[-1][0] >= indent:
            stack.pop()
        key = f'line-{number}'
        entries.append((key, label, stack[-1][1] if stack else None))
        stack.append((indent, key))
    return entries


def _graph_hierarchy(store: ox.Store) -> tuple[list[tuple[str, str, str | None]], dict[str, str]]:
    """(key, label, parent) for each term of an RDF hierarchy, by subclass, broader, narrower and top-concept links, and
    the kind each term already declares (class or concept), so a declared kind is kept."""
    edges = []   # (child, parent)
    # A link (a property) sits with the class it starts from, its rdfs:domain, never on its own (change 051).
    for p, child_is_subject in ((RDFS + 'subClassOf', True), (SKOS + 'broader', True), (SKOS + 'narrower', False),
                                (SKOS + 'topConceptOf', True), (SKOS + 'hasTopConcept', False), (ARC + 'inGroup', True),
                                (RDFS + 'domain', True)):
        for q in store.quads_for_pattern(None, ox.NamedNode(p), None, None):
            if isinstance(q.subject, ox.NamedNode) and isinstance(q.object, ox.NamedNode) and q.subject != q.object:
                edges.append((q.subject.value, q.object.value) if child_is_subject else (q.object.value, q.subject.value))
    declared = {}
    for kind, name in ((OWL + 'Class', 'class'), (RDFS + 'Class', 'class'), (SKOS + 'Concept', 'concept'), (SKOS + 'ConceptScheme', 'scheme'),
                       (OWL + 'ObjectProperty', 'link'), (OWL + 'DatatypeProperty', 'link'), (RDF_TYPE.rsplit('#', 1)[0] + '#Property', 'link')):
        for q in store.quads_for_pattern(None, ox.NamedNode(RDF_TYPE), ox.NamedNode(kind), None):
            if isinstance(q.subject, ox.NamedNode):
                declared.setdefault(q.subject.value, name)
    terms = list(dict.fromkeys([t for e in edges for t in reversed(e)] + [t for t, k in declared.items() if k != 'scheme']))
    parent = {}
    for child, up in edges:
        parent.setdefault(child, up)
    label = lambda t: _literal(store, t, SKOS + 'prefLabel') or _literal(store, t, RDFS + 'label') or t.rstrip('/#').rsplit('/', 1)[-1].rsplit('#', 1)[-1]  # noqa: E731
    return [(t, label(t), parent.get(t)) for t in terms], declared


def _words(label: str) -> list[str]:
    import re
    return [w.casefold() for w in re.findall(r'[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+|[^\W\d_]+', label)]


def _reads_as_link(words: list[str]) -> bool:
    """A name such as "booked by" or "has venue": a link between things, by the kit's link cues."""
    cues = classify_kit().get('link_cues', {})
    return len(words) > 1 and (words[0] in cues.get('starts', ()) or words[-1] in cues.get('ends', ()))


def _guess(label: str, children: int, parent_label: str | None, child_labels: list[str], declared: str | None) -> dict:
    """The builder's first answer for one entry: class or concept, the archetype of a class, how sure, and why."""
    cues = classify_kit()['cues']
    words = _words(label)
    stems = {w[:-1] if w.endswith('s') and len(w) > 3 else w for w in words}
    links = [c for c in child_labels if _reads_as_link(_words(c))]
    child_labels = [c for c in child_labels if c not in links]
    children = len(child_labels)
    if declared in ('class', 'concept', 'link'):
        kind, confidence, why = declared, 'high', f'the hierarchy already declares it a {declared}'
    elif not children and not links and _reads_as_link(words):
        kind, confidence, why = 'link', 'medium', 'its name reads as a link between things, not as a thing or a group of them'
    elif links and not children:
        kind, confidence, why = 'class', 'medium', 'links start from it, as they start from a class'
    elif stems & set(classify_kit()['concept_cues']):
        kind, confidence, why = 'concept', 'medium', 'its name is a word for a kind or a grouping'
    elif children and all(_words(c)[-1:] == words[-1:] for c in child_labels if _words(c)):
        kind, confidence, why = 'class', 'medium', 'every entry under it is a narrower one of the same name, as subclasses are'
    elif children:
        kind, confidence, why = 'concept', 'medium', 'it gathers other entries, as an area of a taxonomy does'
    else:
        kind, confidence, why = 'class', 'low', 'it gathers nothing, so it may be a kind of item the records hold'
    archetype = None
    if kind == 'class':
        archetype = 'Thing'
        for name in ('MomentIntervalDetail', 'MomentInterval', 'Role', 'Description', 'Party', 'Place'):
            if stems & set(cues[name]) and (name != 'MomentIntervalDetail' or len(words) > 1):
                archetype = name
                break
        else:
            if words and (words[-1].endswith('ing') or words[-1].endswith('ment') or words[-1].endswith('tion')):
                archetype = 'MomentInterval'
    return {'kind': kind, 'archetype': ARC + archetype if archetype else None, 'confidence': confidence, 'why': why}


def _questions(kind: str, label: str, parent: str | None) -> list[dict]:
    kit = classify_kit()
    fill = lambda q: {'id': q['id'], 'ask': q['ask'].format(label=label, parent=parent or ''), **({'archetype': ARC + q['archetype']} if 'archetype' in q else {})}  # noqa: E731
    asked = [fill(q) for q in kit['first']] + [fill(q) for q in kit['class']] + [fill(q) for q in kit['concept']]
    if kind == 'link':
        asked += [fill(q) for q in kit.get('link', [])]
    if parent:
        asked += [fill(q) for q in kit['under']]
    return asked


def _local(label: str, taken: set[str]) -> str:
    base = ''.join(w[:1].upper() + w[1:] for w in _words(label)) or 'Entry'
    if not base[0].isalpha():
        base = 'E' + base
    name, n = base, 2
    while name in taken:
        name, n = f'{base}{n}', n + 1
    taken.add(name)
    return name


def classify_hierarchy(text: str, namespace: str = 'https://example.org/draft#', title: str = 'Draft from a hierarchy') -> dict:
    """Read a hierarchy, given as Turtle or as an indented outline, and return each entry with the builder's proposal
    (class or concept, and a class's archetype), the questions to ask the person about it, and a draft ontology in Turtle
    in which every entry is marked as proposed for review. Nothing is fetched or run; text is only ever read as data."""
    if not namespace.endswith(('#', '/')):
        raise ValueError('The namespace must end with # or /')
    declared: dict[str, str] = {}
    try:
        store = ox.Store()
        store.load(text.encode('utf-8'), ox.RdfFormat.TURTLE)
        entries, declared = _graph_hierarchy(store)
        source = 'rdf'
    except (SyntaxError, ValueError, OSError):
        entries, source = _outline(text), 'outline'
    if not entries:
        raise ValueError('There is no hierarchy here: give an indented outline, one entry to a line, or Turtle with '
                         'subclass or broader links')
    if len(entries) > HIERARCHY_LIMIT:
        raise ValueError(f'The hierarchy has {len(entries)} entries; at most {HIERARCHY_LIMIT} are read at once')
    labels = {k: l for k, l, _ in entries}
    kids: dict[str, list[str]] = {}
    for key, _, up in entries:
        if up is not None:
            kids.setdefault(up, []).append(key)
    taken: set[str] = set()
    names = {k: _local(l, taken) for k, l, _ in entries}
    nodes = []
    for key, label, up in entries:
        parent_label = labels.get(up) if up else None
        path, step, seen = [], up, set()
        while step and step not in seen and len(path) < 20:
            seen.add(step); path.insert(0, labels.get(step, step)); step = next((p for k, _, p in entries if k == step), None)
        guess = _guess(label, len(kids.get(key, [])), parent_label, [labels[c] for c in kids.get(key, [])], declared.get(key))
        nodes.append({'key': key, 'name': names[key], 'label': label, 'parent': names.get(up) if up in names else None,
                      'path': path, 'children': len(kids.get(key, [])), 'proposal': guess,
                      'questions': _questions(guess['kind'], label, parent_label)})
    by_name = {n['name']: n for n in nodes}
    return {'source': source, 'entries': len(nodes), 'nodes': nodes, 'credit': CREDIT,
            'draft': _draft(nodes, by_name, namespace, title)}


def _text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)   # a Turtle string literal: JSON's escapes are Turtle's


def _draft(nodes: list[dict], by_name: dict, namespace: str, title: str) -> str:
    """The draft ontology: a concept scheme for the concepts, each class with its proposed archetype and usual rules, the
    links the hierarchy gives (narrower concept, subclass, or a class falling into its concept), every entry marked as
    proposed with the builder's confidence and the place in the hierarchy it came from."""
    ns = namespace
    lines = [f'@prefix : <{ns}> .', '@prefix arc: <https://dromologue.ai/ns/archetypes#> .', '@prefix rv: <https://dromologue.ai/ns/review#> .',
             '@prefix owl: <http://www.w3.org/2002/07/owl#> .', '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .',
             '@prefix skos: <http://www.w3.org/2004/02/skos/core#> .', '@prefix sh: <http://www.w3.org/ns/shacl#> .',
             '@prefix dcterms: <http://purl.org/dc/terms/> .', '',
             f'<{ns}> a owl:Ontology ; rdfs:label {_text(title)} ; owl:imports <{ARC.rstrip("#")}> ;',
             '  dcterms:license <https://creativecommons.org/licenses/by/4.0/> ; owl:versionInfo "0.1.0" .', '',
             f':Taxonomy a skos:ConceptScheme ; skos:prefLabel {_text(title + " taxonomy")}@en .', '']
    for n in nodes:
        p, up = n['proposal'], by_name.get(n['parent']) if n['parent'] else None
        where = 'At the top of the hierarchy' if not n['path'] else 'In the hierarchy under ' + ' > '.join(n['path'])
        marks = (f'  rv:status rv:Proposed ; rv:confidence {_text(p["confidence"])} ;\n'
                 f'  rv:evidence {_text(where + "; proposed a " + p["kind"] + " because " + p["why"] + ".")} .')
        if p['kind'] == 'link':
            # A link runs from the nearest class above it; its range is a question for the person.
            start, seen = up, set()
            while start and start['proposal']['kind'] != 'class' and start['name'] not in seen:
                seen.add(start['name']); start = by_name.get(start['parent']) if start['parent'] else None
            domain = f' rdfs:domain :{start["name"]} ;' if start else ''
            lines.append(f':{n["name"]} a owl:ObjectProperty ;{domain}\n  rdfs:label {_text(n["label"])} ;\n{marks}')
            lines.append('')
            continue
        if p['kind'] == 'concept':
            link = ''
            if up and up['proposal']['kind'] == 'concept':
                link = f' skos:broader :{up["name"]} ;'
            elif not up:
                link = ' skos:topConceptOf :Taxonomy ;'
            lines.append(f':{n["name"]} a skos:Concept ; skos:inScheme :Taxonomy ;{link}\n'
                         f'  skos:prefLabel {_text(n["label"])}@en ; rdfs:label {_text(n["label"])} ;\n{marks}')
        else:
            link = ''
            if up and up['proposal']['kind'] == 'concept':
                link = f' arc:inGroup :{up["name"]} ;'
            elif up and up['proposal']['kind'] == 'class':
                link = f' rdfs:subClassOf :{up["name"]} ;'
            arche = p['archetype'].removeprefix(ARC)
            lines.append(f':{n["name"]} a owl:Class ; arc:archetype arc:{arche} ;{link}\n'
                         f'  rdfs:label {_text(n["label"])} ;\n{marks}')
            lines.append(f':{n["name"]}Usual a sh:NodeShape ; sh:targetClass :{n["name"]} ; sh:severity sh:Warning ; '
                         f'sh:node <{USUAL[p["archetype"]]}> ; rdfs:label {_text("Usual rules of " + n["label"])} .')
        lines.append('')
    return '\n'.join(lines)
