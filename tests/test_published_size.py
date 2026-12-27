"""A published site takes a measured larger size (spec 011 V-17, change 045).

`prontoview publish` allows 200,000 statements across a site's sources. This test writes a fictional ontology and data
of that size, publishes them, opens the site in a real browser and measures the first view, a search, a new focus, the
table and the check against the rules. Each is held to its budget, so the size is a measured claim, never a guess."""
from __future__ import annotations

import functools
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

from prontoview.publish import LIMIT, PublishError, publish
from test_page import HERE, node_playwright

# Budgets in milliseconds, set with room for a shared continuous-integration runner; measured at about a fifth of each
# on a laptop (first view 1.7 s, search 0.3 s, focus 0.1 s, table 0.6 s, check 0.6 s at 200,000 statements).
BUDGETS = {'first': 10_000, 'search': 2_000, 'focus': 1_500, 'table': 4_000, 'check': 4_000,
           # The data reading of the same site (spec 015, change 082).
           'dataTable': 4_000, 'dataSort': 2_000, 'itemPage': 2_000}


def write_fixture(folder: Path, statements: int) -> tuple[Path, Path]:
    """A fictional ontology of forty classes, each with a rule, and items of data six statements each."""
    onto = ['@prefix : <https://example.org/big#> .', '@prefix owl: <http://www.w3.org/2002/07/owl#> .',
            '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .', '@prefix sh: <http://www.w3.org/ns/shacl#> .',
            '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .', '<https://example.org/big> a owl:Ontology ; rdfs:label "Big" .',
            ':C0 a owl:Class ; rdfs:label "Class 0" .']
    for c in range(1, 40):
        onto.append(f':C{c} a owl:Class ; rdfs:label "Class {c}" ; rdfs:subClassOf :C{c // 4} .')
    for c in range(40):
        onto.append(f':S{c} a sh:NodeShape ; sh:targetClass :C{c} ; sh:property [ sh:path :name ; sh:datatype xsd:string ; sh:minCount 1 ] .')
    onto.append(':name a owl:DatatypeProperty ; rdfs:label "name" .\n:near a owl:ObjectProperty ; rdfs:label "near" .')
    ontology = folder / 'big-ontology.ttl'
    ontology.write_text('\n'.join(onto) + '\n')
    items = (statements - 200) // 6
    data = ['@prefix : <https://example.org/big#> .', '@prefix d: <https://example.org/bigdata/> .',
            '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .']
    for i in range(items):
        data.append(f'd:i{i} a :C{i % 40} ; rdfs:label "Item {i}" ; :name "Item {i}" ; :size {i % 97} ; :near d:i{(i * 7) % items} ; '
                    f'rdfs:comment "Item number {i}, of class {i % 40}." .')
    path = folder / 'big-data.ttl'
    path.write_text('\n'.join(data) + '\n')
    return ontology, path


def test_the_limit_is_the_measured_size_and_one_statement_more_is_refused(tmp_path, monkeypatch):
    assert LIMIT == 200_000
    ontology, data = write_fixture(tmp_path, 1_200)
    import prontoview.publish as published
    monkeypatch.setattr(published, 'LIMIT', 1_000)
    with pytest.raises(PublishError, match='publish no more than 1000'):
        publish(tmp_path / 'site', [f'big={ontology}', f'data={data}'], maps=['data=big'])


def over_budget(seen: dict, budgets: dict) -> list[str]:
    return [f'{step} took {seen[step]} ms, over its budget of {limit} ms' for step, limit in budgets.items() if seen[step] > limit]


def test_a_budget_that_is_not_met_is_reported():
    seen = {'first': 12_000, 'search': 100, 'focus': 100, 'table': 100, 'check': 100, 'dataTable': 100, 'dataSort': 100, 'itemPage': 100}
    assert over_budget(seen, BUDGETS) == ['first took 12000 ms, over its budget of 10000 ms']


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_site_of_the_largest_size_opens_within_its_budgets(tmp_path):
    ontology, data = write_fixture(tmp_path, LIMIT - 400)
    out = tmp_path / 'site'
    publish(out, [f'big={ontology}', f'data={data}'], maps=['data=big'], opens=['data=data'])
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    handler.log_message = lambda *a: None
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['node', str(HERE / 'browser/size.cjs'), f'http://127.0.0.1:{server.server_port}/#source=data&reading=ontology'],
                             capture_output=True, text=True, timeout=600, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    print('published size, measured:', json.dumps(seen))
    assert seen['errors'] == []
    assert over_budget(seen, BUDGETS) == [], seen
