"""The large conformance fixture, written from the recipe the contract's kit holds (change 034).

The kit records the recipe, the SHA-256 of the N-Triples it gives and the facts a viewer must show for it. ProntoView
owns the contract, so it writes the fixture itself: the same lines in the same order, compressed with fixed headers
so the file's bytes depend only on its content. Implementers of the contract, such as Pronto, take the file from a
ProntoView release or write it with `prontoview large`.
"""
from __future__ import annotations

import gzip
import hashlib
from pathlib import Path

from . import contract as contract_module

PRONTO = 'https://dromologue.ai/ns/pronto#'
RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'
OWL = 'http://www.w3.org/2002/07/owl#'
KINDS = ('boolean', 'number', 'text')


def lines(recipe: dict, version_iri: str):
    """The large fixture as N-Triples, one line at a time, in a fixed order."""
    base, p = recipe['base'], PRONTO
    yield f'<{base}> <{RDF_TYPE}> <{OWL}Ontology> .\n'
    yield f'<{base}> <{OWL}imports> <{version_iri}> .\n'
    for kind in KINDS:
        yield f'<{base}type-{kind}> <{RDF_TYPE}> <{p}AnswerType> .\n'
        yield f'<{base}type-{kind}> <{LABEL}> "{kind}" .\n'
    for d in range(recipe['disciplines']):
        discipline = f'{base}d{d:03d}'
        yield f'<{discipline}> <{RDF_TYPE}> <{p}Discipline> .\n'
        yield f'<{discipline}> <{LABEL}> "Discipline {d}" .\n'
        for q in range(recipe['practices']):
            practice = f'{discipline}-p{q:03d}'
            yield f'<{discipline}> <{p}containsPractice> <{practice}> .\n'
            yield f'<{practice}> <{RDF_TYPE}> <{p}Practice> .\n'
            yield f'<{practice}> <{LABEL}> "Practice {d}.{q}" .\n'
            yield f'<{practice}> <{p}definition> "Generated practice {q} of discipline {d}." .\n'
            for t in range(recipe['tests']):
                test = f'{practice}-t{t}'
                yield f'<{practice}> <{p}hasTest> <{test}> .\n'
                yield f'<{test}> <{RDF_TYPE}> <{p}TestDefinition> .\n'
                yield f'<{test}> <{LABEL}> "Test {d}.{q}.{t}" .\n'
                yield f'<{test}> <{p}questionText> "Is generated test {t} of practice {d}.{q} met?" .\n'
                yield f'<{test}> <{p}hasAnswerType> <{base}type-{KINDS[t % 3]}> .\n'


def version_iri(pinned) -> str:
    return pinned.manifest['vocabulary']['version_iri']


def write(out: Path, pinned=None) -> dict:
    """Write large.nt.gz into out and check its digest against the kit's record."""
    pinned = pinned or contract_module.load()
    expected = pinned.expectations['large']
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / expected.get('file', 'large.nt.gz')
    digest = hashlib.sha256()
    with open(path, 'wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as packed:
        for line in lines(expected['recipe'], version_iri(pinned)):
            data = line.encode()
            digest.update(data)
            packed.write(data)
    if digest.hexdigest() != expected['sha256']:
        path.unlink()
        raise ValueError('The large fixture written from the kit\'s recipe does not match the digest the kit records')
    return {'large': path.name, 'path': str(path), 'sha256': digest.hexdigest(), 'bytes': path.stat().st_size}
