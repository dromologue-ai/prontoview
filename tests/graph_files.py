"""The same small graph in every format ProntoView opens and edits (spec 017), each file laid out by hand with things a
rewriting would lose, and a maker of random files for the tests that edit them at random."""
import json
import random

EX = 'https://example.org/harbour/'
T = 'https://example.org/terms#'
FOAF_NAME = 'http://xmlns.com/foaf/0.1/name'
ADA, BOB, SHIP = EX + 'ada', EX + 'bob', EX + 'ship'

ONTOLOGY = f'''@prefix t: <{T}> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
<https://example.org/terms> a owl:Ontology ; rdfs:label "Harbour terms" .
t:Person a owl:Class ; rdfs:label "Person" .
t:Ship a owl:Class ; rdfs:label "Ship" .
t:sails a owl:ObjectProperty ; rdfs:label "sails" ; rdfs:domain t:Person ; rdfs:range t:Ship .
t:knows a owl:ObjectProperty ; rdfs:label "knows" .
t:address a owl:ObjectProperty ; rdfs:label "address" .
t:town a owl:DatatypeProperty ; rdfs:label "town" .
t:tonnes a owl:DatatypeProperty ; rdfs:label "tonnes" .
t:PersonRule a sh:NodeShape ; sh:targetClass t:Person ;
  sh:property [ sh:path <{FOAF_NAME}> ; sh:minCount 1 ; sh:message "A person needs a name" ] .
'''

TURTLE = f'''# Who sails what. This remark must stay.
@prefix ex: <{EX}> .
@prefix t:  <{T}> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .

<> <http://purl.org/dc/terms/conformsTo> <https://example.org/terms> .

ex:ada   a t:Person ;          # spaced as its writer likes it
    foaf:name 'Ada'@en-GB ;
    t:address [ t:town "Leith" ] ;
    t:sails ex:ship .

ex:bob a t:Person ; foaf:name "Bob" ; t:knows ex:ada .
ex:ship a t:Ship ; foaf:name "Swan" ; t:tonnes 1.50 , 0012 .
'''

TRIG = f'''# Two graphs, one for people.
@prefix ex: <{EX}> .
@prefix t:  <{T}> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .

ex:about <http://purl.org/dc/terms/conformsTo> <https://example.org/terms> .

GRAPH ex:people {{
  ex:ada a t:Person ; foaf:name 'Ada'@en-GB ; t:address [ t:town "Leith" ] ;   # sails, too
      t:sails ex:ship .
  ex:bob a t:Person ; foaf:name "Bob" ; t:knows ex:ada .
}}

ex:ships {{ ex:ship a t:Ship ; foaf:name "Swan" ; t:tonnes 1.50 , 0012 }}
'''

_LINES = [
    ('about', '<http://purl.org/dc/terms/conformsTo>', '<https://example.org/terms>', None),
    ('ada', 'a', f'<{T}Person>', 'people'), ('ada', f'<{FOAF_NAME}>', '"Ada"@en-GB', 'people'),
    ('ada', f'<{T}address>', '_:home', 'people'), ('_:home', f'<{T}town>', '"Leith"', 'people'),
    ('ada', f'<{T}sails>', f'<{SHIP}>', 'people'), ('bob', 'a', f'<{T}Person>', 'people'),
    ('bob', f'<{FOAF_NAME}>', '"Bob"', 'people'), ('bob', f'<{T}knows>', f'<{ADA}>', 'people'),
    ('ship', 'a', f'<{T}Ship>', 'ships'), ('ship', f'<{FOAF_NAME}>', '"Swan"', 'ships'),
    ('ship', f'<{T}tonnes>', '"1.50"^^<http://www.w3.org/2001/XMLSchema#decimal>', 'ships'),
    ('ship', f'<{T}tonnes>', '"0012"^^<http://www.w3.org/2001/XMLSchema#integer>', 'ships')]
_TYPE = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'


def _lines(graphs: bool) -> str:
    node = lambda s: s if s.startswith('_:') else f'<{EX}{s}>'  # noqa: E731
    return '# one statement to a line\n' + ''.join(
        f'{node(s)} {_TYPE if p == "a" else p} {o}{f" <{EX}{g}>" if graphs and g else ""} .\n' for s, p, o, g in _LINES)


JSONLD = '''{
  "@context": {
    "t": "https://example.org/terms#", "name": "http://xmlns.com/foaf/0.1/name",
    "sails": { "@id": "t:sails", "@type": "@id" },
    "tonnes": "t:tonnes", "id": "@id", "a": "@type"
  },
  "@graph": [
    { "id": "https://example.org/harbour/about", "http://purl.org/dc/terms/conformsTo": { "id": "https://example.org/terms" } },
    { "id": "https://example.org/harbour/people", "@graph": [
        { "id": "https://example.org/harbour/ada", "a": "t:Person",
          "name": {"@value": "Ada", "@language": "en-GB"}, "t:address": {"t:town": "Leith"},
          "sails": "https://example.org/harbour/ship" },
        { "id": "https://example.org/harbour/bob", "a": ["t:Person"], "name": "Bob",
          "t:knows": { "id": "https://example.org/harbour/ada" } }
    ] },
    { "id": "https://example.org/harbour/ships", "@graph": {
        "id": "https://example.org/harbour/ship", "a": "t:Ship", "name": "Swan", "tonnes": [ 1.50, 12 ] } }
  ]
}
'''

FILES = {'harbour.ttl': TURTLE, 'harbour.trig': TRIG, 'harbour.nt': _lines(False), 'harbour.nq': _lines(True), 'harbour.jsonld': JSONLD}


# Random files. Each is valid, nests things without names and lists, and has more than one way of saying the same.

def _object(r, deep):
    k = r.random()
    if deep and k < .3:
        return '[' + _said(r, deep - 1) + ']'
    if deep and k < .5:
        return '(' + ' '.join(_object(r, deep - 1) for _ in range(r.randint(0, 3))) + ')'
    return r.choice(['"a%d"', '"b%d"@en', '%d', '<x:%d>', '_:n%d', '"c%d"^^<x:t>', 'ex:l%d']) % r.randint(0, 99)


def _said(r, deep, least=0):
    pairs = [f'<p:{r.randint(0, 9)}> ' + ' , '.join(_object(r, deep) for _ in range(r.randint(1, 3))) for _ in range(r.randint(least, 3))]
    return ' ; '.join(pairs) + (r.choice(['', ' ;']) if least else '')


def _statement(r):
    k = r.random()
    subject = '[' + _said(r, 2, 1) + ']' if k < .2 else '(' + _object(r, 1) + ')' if k < .3 else f'<s:{r.randint(0, 5)}>'
    return f'{subject} {_said(r, 3, 1)} .\n'


def random_turtle(seed: int, graphs: bool) -> str:
    r = random.Random(seed)
    return '# a remark\n@prefix ex: <e:> .\n' + ''.join(
        f'<g:{r.randint(0, 2)}> {{ {_statement(r)} {_statement(r)} }}\n' if graphs and r.random() < .5 else _statement(r) for _ in range(3))


CONTEXT = {'@vocab': 'http://v/', 'ex': 'http://ex/', 'name': FOAF_NAME, 'knows': {'@id': 'http://xmlns.com/foaf/0.1/knows', '@type': '@id'},
           'born': {'@id': 'ex:born', '@type': 'http://www.w3.org/2001/XMLSchema#date'}, 'label': {'@id': 'ex:label', '@container': '@language'},
           'id': '@id', 'type': '@type', 'tags': {'@id': 'ex:tags', '@container': '@list'}, 'sets': {'@id': 'ex:sets', '@container': '@set'}}


def _member(r, key, deep):
    if key == 'label':
        return {'en': f'e{r.randint(0, 9)}', 'de': ['x', f'y{r.randint(0, 9)}']}
    if key == 'tags':
        return [f't{r.randint(0, 5)}' for _ in range(r.randint(0, 3))]
    if key == 'born':
        return f'19{r.randint(10, 99)}-01-01'
    if deep and r.random() < .4:
        return _thing(r, deep - 1, r.random() < .6)
    if key == 'knows':
        return f'http://n/{r.randint(0, 6)}'
    return r.choice([1, 2.5, True, f's{r.randint(0, 9)}', {'@value': f'v{r.randint(0, 9)}', '@language': 'fr'}, {'@id': f'http://n/{r.randint(0, 6)}'},
                     {'@list': [1, 'a']}, {'@value': '5', '@type': 'ex:unit'}])


def _thing(r, deep, called):
    out = {r.choice(['id', '@id']): r.choice(['http://n/%d', '_:n%d']) % r.randint(0, 6)} if called else {}
    if r.random() < .6:
        out['type'] = r.choice(['Person', ['Person', 'ex:Dog']])
    for key in r.sample(['name', 'knows', 'born', 'label', 'tags', 'sets', 'ex:p', 'age', 'http://full/q'], r.randint(1, 5)):
        single = r.random() < .6 or key in ('label', 'tags')
        out[key] = _member(r, key, deep) if single else [_member(r, key, deep) for _ in range(r.randint(1, 3))]
    return out


def random_jsonld(seed: int) -> str:
    r = random.Random(seed)
    things = lambda n: [_thing(r, 2, r.random() < .85) for _ in range(n)]  # noqa: E731
    shape = r.random()
    if shape < .25:
        doc = {'@context': CONTEXT, **_thing(r, 2, True)}
    elif shape < .6:
        doc = {'@context': CONTEXT, '@graph': things(3)}
    elif shape < .8:
        doc = {'@context': CONTEXT, '@graph': things(2) + [{'id': 'http://g/1', '@graph': things(2)}, {'id': 'http://g/2', 'name': 'G', '@graph': things(1)}]}
    else:
        doc = [{'@context': CONTEXT, **one} for one in things(3)]
    return json.dumps(doc, indent=r.choice([None, 2, 4]), ensure_ascii=False)
