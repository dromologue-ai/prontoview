"""The VOWL 2 notation (change 056): which element of the Visual Notation for OWL Ontologies a term is drawn as.

VOWL 2 (Negru, Lohmann and Haag, 2014; described in Lohmann, Negru, Haag and Ertl, "Visualizing ontologies with VOWL",
Semantic Web 7(4), 2016) draws a class as a circle and a link as a labelled line between two classes, with one colour for
each kind of element. ProntoView names the element of every term it draws, and the page gives it the notation's colour
and shape. builder/standards/manifest.yaml lists the notation with the other standards ProntoView works to; the client's
copy of these rules is `elementOf` in client/src/local.ts, so a draft is drawn as a source is.

The elements, with the fill the notation gives each:

- class (`owl:Class`), light blue #aaccff; an rdfs class (`rdfs:Class` alone), lilac #cc99cc;
- external, a class the source names but does not describe, dark blue #3366cc;
- thing (`owl:Thing`), white with a dashed border; deprecated (`owl:deprecated true`), grey #cccccc;
- datatype (an XML Schema datatype or an `rdfs:Datatype`), yellow #ffcc33 in a rectangle; literal (`rdfs:Literal`), the
  same with a dashed border;
- object-property (`owl:ObjectProperty` and the characteristics only an object property has), light blue #aaccff in a
  rectangle; datatype-property (`owl:DatatypeProperty`), green #99cc66; rdf-property (`rdf:Property` alone), lilac
  #cc99cc; annotation-property, which VOWL does not draw, is named so the page can tell it apart.

VOWL has no element for a SKOS concept or scheme, nor for a SHACL shape. They are named concept, scheme and shape (change
060), so the vocabulary and rules perspectives can draw them: a concept as a pale lilac circle, a scheme as a darker
box with a heavy border, a shape as a rounded box with a dotted border. A term that is none of these, such as an item of data, has no element and
keeps the page's own look. The union, intersection and complement elements of an anonymous class are named by
diagram.py, which reads the class expressions.
"""
from __future__ import annotations

from .index import OWL, RDF, RDFS, SH, SKOS

XSD = 'http://www.w3.org/2001/XMLSchema#'
THING, LITERAL = OWL + 'Thing', RDFS + 'Literal'
DATATYPES = (RDF + 'langString', RDF + 'PlainLiteral', RDF + 'XMLLiteral', RDF + 'HTML', RDF + 'JSON')
OBJECT_ONLY = frozenset(OWL + t for t in ('ObjectProperty', 'InverseFunctionalProperty', 'TransitiveProperty', 'SymmetricProperty',
                                          'AsymmetricProperty', 'ReflexiveProperty', 'IrreflexiveProperty'))
# Every type that makes a term a link (a property), for the Links section of the hierarchy.
PROPERTY_TYPES = OBJECT_ONLY | {OWL + 'DatatypeProperty', OWL + 'FunctionalProperty', OWL + 'AnnotationProperty', RDF + 'Property'}
PROPERTY_ELEMENTS = frozenset({'object-property', 'datatype-property', 'rdf-property', 'annotation-property'})


def element(iri: str, types: set[str] | frozenset[str], described: bool, deprecated: bool = False) -> str | None:
    """The VOWL element a term is drawn as, from its IRI, its types, whether the source says anything about it and
    whether it is deprecated; None for a term VOWL has no element for."""
    if iri == THING:
        return 'thing'
    if iri == LITERAL:
        return 'literal'
    if iri.startswith(XSD) or iri in DATATYPES or RDFS + 'Datatype' in types:
        return 'datatype'
    kind = None
    if OWL + 'DatatypeProperty' in types:
        kind = 'datatype-property'
    elif types & OBJECT_ONLY or OWL + 'FunctionalProperty' in types:
        kind = 'object-property'
    elif OWL + 'AnnotationProperty' in types:
        kind = 'annotation-property'
    elif RDF + 'Property' in types:
        kind = 'rdf-property'
    elif OWL + 'Class' in types:
        kind = 'class'
    elif RDFS + 'Class' in types:
        kind = 'rdfs-class'
    elif SH + 'NodeShape' in types or SH + 'PropertyShape' in types:
        kind = 'shape'
    elif SKOS + 'ConceptScheme' in types:
        kind = 'scheme'
    elif SKOS + 'Concept' in types or SKOS + 'Collection' in types:
        kind = 'concept'
    elif not described:
        return 'external'
    if deprecated and kind:
        return 'deprecated'
    return kind


def types_of(index, ids) -> dict[int, set[str]]:
    """Every rdf:type of each term, by its id in the index."""
    ids = [i for i in ids if i is not None]
    found: dict[int, set[str]] = {i: set() for i in ids}
    type_id = index.term_id(RDF + 'type')
    if type_id is None or not ids:
        return found
    for start in range(0, len(ids), 900):
        chunk = ids[start:start + 900]
        for s, o in index.db.execute(f'SELECT e.s, t.iri FROM edges e JOIN terms t ON t.id = e.o WHERE e.p = ? '
                                     f'AND e.s IN ({",".join("?" * len(chunk))})', (type_id, *chunk)):
            found[s].add(o)
    return found


def elements(index, iris) -> dict[str, str | None]:
    """The VOWL element of each term, by its IRI."""
    iris = list(dict.fromkeys(i for i in iris if i))
    ids = {iri: index.term_id(iri) for iri in iris}
    rows = {}
    known = [i for i in ids.values() if i is not None]
    for start in range(0, len(known), 900):
        chunk = known[start:start + 900]
        for tid, out, deprecated in index.db.execute(f'SELECT id, out_degree, deprecated FROM terms WHERE id IN ({",".join("?" * len(chunk))})', chunk):
            rows[tid] = (out > 0, bool(deprecated))
    types = types_of(index, known)
    return {iri: element(iri, frozenset(types.get(tid, ())) if tid is not None else frozenset(),
                         *(rows.get(tid, (False, False)) if tid is not None else (False, False)))
            for iri, tid in ids.items()}
