"""Hostile files are refused before they cost anything (change 033, spec 004 S-10 and S-11).

A compressed source may unpack only so far, and a JSON-LD file that names a context to fetch from elsewhere is refused
before the validator reads it, so no file makes ProntoView reach another machine."""
from __future__ import annotations

import gzip
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading

import pytest

from prontoview import builder, index

LABEL = 'http://www.w3.org/2000/01/rdf-schema#label'


def _packed(folder, count):
    path = folder / 'big.nt.gz'
    with gzip.open(path, 'wb') as out:
        for i in range(count):
            out.write(f'<https://example.org/t{i}> <{LABEL}> "term {i}" .\n'.encode())
    return path


def test_a_compressed_source_that_unpacks_past_the_limit_is_refused_and_leaves_nothing(tmp_path, monkeypatch):
    source = _packed(tmp_path, 20_000)          # about 1.4 MB unpacked, 60 KB packed
    monkeypatch.setenv('PRONTOVIEW_MAX_UNPACKED', '100000')
    with pytest.raises(index.SourceTooLarge, match='PRONTOVIEW_MAX_UNPACKED'):
        index.open_source(source, tmp_path / 'cache')
    assert not any((tmp_path / 'cache').rglob('terms.sqlite'))
    monkeypatch.setenv('PRONTOVIEW_MAX_UNPACKED', str(10_000_000))
    assert index.open_source(source, tmp_path / 'cache').info['triples'] == 20_000


def test_the_default_limit_leaves_room_for_the_benchmark(monkeypatch):
    monkeypatch.delenv('PRONTOVIEW_MAX_UNPACKED', raising=False)
    assert index.max_unpacked() == index.MAX_UNPACKED >= 1 << 30
    monkeypatch.setenv('PRONTOVIEW_MAX_UNPACKED', 'lots')
    assert index.max_unpacked() == index.MAX_UNPACKED


@pytest.fixture
def listener():
    asked = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            body = json.dumps({'@context': {'label': LABEL}}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/ld+json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{server.server_port}/context.jsonld', asked
    server.shutdown()


def test_a_json_ld_file_with_a_remote_context_is_refused_before_anything_is_fetched(tmp_path, listener):
    address, asked = listener
    file = tmp_path / 'remote.jsonld'
    file.write_text(json.dumps({'@context': address, '@id': 'https://example.org/a', 'label': 'A'}))
    # The planted defect: the validator's own reader fetches the context when handed the file.
    rdflib = pytest.importorskip('rdflib')
    rdflib.Graph().parse(str(file), format='json-ld')
    assert asked, 'rdflib no longer fetches remote contexts; this guard may be retired'
    asked.clear()
    with pytest.raises(builder.RemoteContextError, match='context to fetch'):
        builder.validate([file])
    assert asked == []


@pytest.mark.parametrize('document, found', [
    ({'@context': {'label': LABEL}, '@id': 'https://example.org/a', 'label': 'A'}, []),
    ({'@context': ['https://example.org/c1', {'x': 'https://example.org/x'}]}, ['https://example.org/c1']),
    ({'@graph': [{'@context': {'@import': 'https://example.org/c2'}}]}, ['https://example.org/c2']),
    ({'@id': 'https://example.org/a', 'https://example.org/p': {'@context': 'https://example.org/c3'}}, ['https://example.org/c3']),
])
def test_every_place_a_context_can_be_fetched_from_is_found(tmp_path, document, found):
    file = tmp_path / 'f.jsonld'
    file.write_text(json.dumps(document))
    assert builder.remote_contexts(file) == found
    assert builder.remote_contexts(tmp_path / 'other.ttl') == []
