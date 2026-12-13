"""The ontology builder: the archetypes of modelling in colour, their usual rules, the open vocabulary terms offered for
each, the review marks of a draft, and the full check of an ontology against the stored standards.

The archetypes, their colours, usual attributes, links and plug-in points are the work of Peter Coad, Eric Lefebvre and
Jeff De Luca, "Java Modeling in Color with UML: Enterprise Components and Process" (Prentice Hall, 1999), chapter 1.

Everything here reads one kit, kept in builder/ beside this package and installed inside it. The kit's home is this
repository (change 034): builder/ and the build-an-ontology skill in skills/ are edited here, and KIT-LOCK.json records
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
USUAL = {ARC + name: ARC + usual for name, _, usual in ARCHETYPES}


def home() -> Path:
    """The kit: inside the installed package, or at the top of a checkout."""
    for base in (HERE / 'builder', HERE.parent.parent / 'builder'):
        if (base / 'KIT-LOCK.json').exists():
            return base
    raise FileNotFoundError('The builder kit is missing: reinstall ProntoView')


def skills_home() -> list[Path]:
    """The folder of skills ProntoView ships, beside the kit: build-an-ontology, copied whole from its source with the
    kit and under its lock, and ProntoView's own prontoview-ontology-wizard."""
    return [home().parent / 'skills']


# Each locked folder and where it sits: the kit's own inside the kit's folder; the shipped skill in the top-level
# skills/ folder beside it, where a person downloading ProntoView sees it.
LOCKED = (('kit', ''), ('standards', ''), ('skills/build-an-ontology', '..'))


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
    """The archetype a class names with arc:archetype, with its colour."""
    for q in store.quads_for_pattern(ox.NamedNode(iri), ox.NamedNode(ARC + 'archetype'), None, None):
        for a in archetypes():
            if isinstance(q.object, ox.NamedNode) and q.object.value == a['iri']:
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
