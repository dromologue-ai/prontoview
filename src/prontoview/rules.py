"""Defining a SHACL rule on a class, for the MCP server: the same statements the page's Add a rule form makes
(client/src/main.ts, ruleForm), so a harness and a person define a rule alike. Each rule is a named property shape on
the class's shape, and a list of allowed values is made of named cells, so every statement can be seen and undone."""
from __future__ import annotations

import re

SH = 'http://www.w3.org/ns/shacl#'
RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'
XSD = 'http://www.w3.org/2001/XMLSchema#'
KINDS = ('any', 'text', 'number', 'whole', 'date', 'boolean', 'web', 'link', 'list')
DATATYPE_OF = {'text': 'string', 'number': 'decimal', 'whole': 'integer', 'date': 'date', 'boolean': 'boolean', 'web': 'anyURI'}


def slug(text: str) -> str:
    return re.sub(r'[\W_]+', '-', text).strip('-') or 'rule'


def short(iri: str) -> str:
    cut = max(iri.rfind('#'), iri.rfind('/'))
    return iri[cut + 1:] if 0 <= cut < len(iri) - 1 else iri


def rule_statements(term: dict, base: str, path: str, label: str = '', required: bool = False, single: bool = False,
                    kind: str = 'any', of_class: str = '', values: list[str] = (), pattern: str = '', message: str = '') -> list[dict]:
    """The statements for one rule. `term` is the class or shape as views.detail gives it, with its rules."""
    if kind not in KINDS:
        raise ValueError(f'kind must be one of {", ".join(KINDS)}')
    if not path.strip():
        raise ValueError('Name the property the rule is about')
    path, label = path.strip(), label.strip()
    found = term.get('rules') or {'shapes': [], 'statements': []}
    is_shape = SH + 'NodeShape' in term['types']
    subjects = {st['s'].get('iri') for st in found['statements']}
    out = []

    def say(s: str, p: str, o: dict):
        out.append({'subject': {'iri': s}, 'predicate': {'iri': p}, 'object': o})

    shape = term['iri'] if is_shape else next((s for s in found['shapes'] if s.startswith(base)), '')
    if not shape:
        shape = f'{base}{slug(term.get("label") or short(term["iri"]))}Shape'
        say(shape, RDF + 'type', {'iri': SH + 'NodeShape'})
        say(shape, SH + 'targetClass', {'iri': term['iri']})
    stem = f'{shape}-{slug(label or short(path))}'
    rule, n = stem, 2
    while rule in subjects:
        rule, n = f'{stem}-{n}', n + 1
    say(shape, SH + 'property', {'iri': rule})
    say(rule, RDF + 'type', {'iri': SH + 'PropertyShape'})
    say(rule, SH + 'path', {'iri': path})
    if label:
        say(rule, SH + 'name', {'value': label, 'language': 'en'})
    if required:
        say(rule, SH + 'minCount', {'value': '1', 'datatype': XSD + 'integer'})
    if single:
        say(rule, SH + 'maxCount', {'value': '1', 'datatype': XSD + 'integer'})
    if kind in DATATYPE_OF:
        say(rule, SH + 'datatype', {'iri': XSD + DATATYPE_OF[kind]})
    if kind == 'link':
        say(rule, SH + 'nodeKind', {'iri': SH + 'IRI'})
        if of_class.strip():
            say(rule, SH + 'class', {'iri': of_class.strip()})
    if kind == 'list':
        kept = [v.strip() for v in values if v.strip()]
        for i, value in enumerate(kept):
            cell = f'{rule}-in-{i + 1}'
            if i == 0:
                say(rule, SH + 'in', {'iri': cell})
            say(cell, RDF + 'first', {'value': value})
            say(cell, RDF + 'rest', {'iri': RDF + 'nil' if i == len(kept) - 1 else f'{rule}-in-{i + 2}'})
    if pattern.strip():
        say(rule, SH + 'pattern', {'value': pattern.strip()})
    if message.strip():
        say(rule, SH + 'message', {'value': message.strip(), 'language': 'en'})
    return out
