"""The large conformance fixture, written from the recipe the contract's kit holds (changes 034 and 036).

The kit records the recipe, the SHA-256 of the N-Triples it gives and the facts a viewer must show for it. The fixture
is written in the kit's example vocabulary, Shelf: sections that hold books, each book with its chapters. ProntoView
owns the contract, so it writes the fixture itself: the same lines in the same order, compressed with fixed headers
so the file's bytes depend only on its content. Implementers of the contract take the file from a ProntoView release
or write it with `prontoview large`.
"""
from __future__ import annotations

import gzip
import hashlib
from pathlib import Path

from . import contract as contract_module

RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'
OWL = 'http://www.w3.org/2002/07/owl#'
FORMATS = ('hardback', 'paperback', 'ebook')


def lines(recipe: dict, vocabulary):
    """The large fixture as N-Triples, one line at a time, in a fixed order."""
    base, s = recipe['base'], vocabulary.namespace
    yield f'<{base}> <{RDF_TYPE}> <{OWL}Ontology> .\n'
    yield f'<{base}> <{OWL}imports> <{vocabulary.version_iri}> .\n'
    for kind in FORMATS:
        yield f'<{base}format-{kind}> <{RDF_TYPE}> <{s}Format> .\n'
        yield f'<{base}format-{kind}> <{LABEL}> "{kind}" .\n'
    for d in range(recipe['sections']):
        section = f'{base}s{d:03d}'
        yield f'<{section}> <{RDF_TYPE}> <{s}Section> .\n'
        yield f'<{section}> <{LABEL}> "Section {d}" .\n'
        for q in range(recipe['books']):
            book = f'{section}-b{q:03d}'
            yield f'<{section}> <{s}holds> <{book}> .\n'
            yield f'<{book}> <{RDF_TYPE}> <{s}Book> .\n'
            yield f'<{book}> <{LABEL}> "Book {d}.{q}" .\n'
            yield f'<{book}> <{s}summary> "Generated book {q} of section {d}." .\n'
            yield f'<{book}> <{s}inFormat> <{base}format-{FORMATS[q % 3]}> .\n'
            for t in range(recipe['chapters']):
                chapter = f'{book}-c{t}'
                yield f'<{book}> <{s}hasChapter> <{chapter}> .\n'
                yield f'<{chapter}> <{RDF_TYPE}> <{s}Chapter> .\n'
                yield f'<{chapter}> <{LABEL}> "Chapter {d}.{q}.{t}" .\n'
                yield f'<{chapter}> <{s}openingLine> "Generated chapter {t} of book {d}.{q} begins here." .\n'


def write(out: Path, pinned=None) -> dict:
    """Write large.nt.gz into out and check its digest against the kit's record."""
    pinned = pinned or contract_module.load()
    expected = pinned.expectations['large']
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / expected.get('file', 'large.nt.gz')
    digest = hashlib.sha256()
    with open(path, 'wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as packed:
        for line in lines(expected['recipe'], pinned.example):
            data = line.encode()
            digest.update(data)
            packed.write(data)
    if digest.hexdigest() != expected['sha256']:
        path.unlink()
        raise ValueError('The large fixture written from the kit\'s recipe does not match the digest the kit records')
    return {'large': path.name, 'path': str(path), 'sha256': digest.hexdigest(), 'bytes': path.stat().st_size}
