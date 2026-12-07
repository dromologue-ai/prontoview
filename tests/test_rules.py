"""SHACL rules (change 015): every shape a source declares is listed, each term carries the rules that bear on it, the
page says each rule in plain words, and a rule is defined on a class of a file of one's own and removed again."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading

import pyoxigraph as ox
import pytest

from prontoview.mcp_server import Tools
from prontoview.server import Session, make_server
from test_page import node_playwright

HERE = Path(__file__).resolve().parent
ESBUILD = HERE.parent / 'client/node_modules/.bin/esbuild'
EX = 'https://example.org/fleet#'
SHAPES = f"""@prefix ex: <{EX}> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:Vessel a owl:Class ; rdfs:label "Vessel"@en .
ex:Person a owl:Class ; rdfs:label "Person"@en .
ex:owner rdfs:label "owner"@en .
ex:VesselShape a sh:NodeShape ; sh:targetClass ex:Vessel ; rdfs:comment "What every vessel must say."@en ;
  sh:property [ sh:path ex:name ; sh:name "Name" ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:string ; sh:order 1 ] ;
  sh:property [ sh:path ex:owner ; sh:class ex:Person ; sh:minCount 1 ; sh:message "Every vessel has an owner."@en ; sh:order 2 ] ;
  sh:property [ sh:path ex:flag ; sh:in ( "UK" "NO" ) ; sh:order 3 ] ;
  sh:property [ sh:path ex:code ; sh:pattern "^[A-Z]{{3}}$" ; sh:severity sh:Warning ; sh:order 4 ] ;
  sh:property [ sh:path [ sh:inversePath ex:crews ] ; sh:maxCount 0 ; sh:order 5 ] ;
  sh:property [ sh:path ex:tonnage ; sh:minInclusive 10 ; sh:fooBar "kept" ; sh:order 6 ] ;
  sh:or ( [ sh:class ex:Person ] [ sh:not [ sh:hasValue ex:Ghost ] ] ) .
"""
SENTENCES = [
    'Name: is required, exactly one value; is text',
    'owner: is required; is a Person',
    'flag: is one of “UK”, “NO”',
    'code: matches the pattern ^[A-Z]{3}$',
    'the things whose crews it is: must not be given',
    'tonnage: is at least 10; fooBar: “kept”',
    'Each one meets at least one of these (is a Person; does not match this: includes Ghost)',
]


@pytest.fixture
def fleet(tmp_path, pinned):
    path = tmp_path / 'fleet.ttl'
    path.write_text(SHAPES)
    return Session({'fleet': path}, tmp_path / 'cache', contract=pinned, edit=True), path


def test_every_shape_is_listed_and_each_term_carries_the_rules_that_bear_on_it(fleet):
    session, _ = fleet
    listed = session.answer('overview', {})['shapes']
    assert listed == {'total': 1, 'items': [{'iri': EX + 'VesselShape', 'label': 'VesselShape', 'targets': [{'iri': EX + 'Vessel', 'label': 'Vessel'}]}]}
    for term in ('Vessel', 'VesselShape'):  # a class shows the shapes that target it; a shape shows itself
        rules = session.answer('term', {'iri': EX + term})['rules']
        assert rules['shapes'] == [EX + 'VesselShape'] and rules['complete']
        subjects = {s['s'].get('iri') or 'blank' for s in rules['statements']}
        assert subjects == {EX + 'VesselShape', 'blank'} and len(rules['statements']) > 30
        assert rules['labels'][EX + 'Person'] == 'Person'
    # A term no shape targets has no rules.
    assert session.answer('term', {'iri': EX + 'Person'})['rules']['shapes'] == []


@pytest.mark.skipif(not ESBUILD.exists() or not shutil.which('node'), reason='needs the client build tools')
def test_each_rule_is_said_in_plain_words_and_none_is_hidden(fleet, tmp_path):
    session, _ = fleet
    bundle = tmp_path / 'rules.cjs'
    subprocess.run([str(ESBUILD), str(HERE.parent / 'client/src/rules.ts'), '--bundle', '--format=cjs', '--platform=node',
                    f'--outfile={bundle}'], check=True, capture_output=True)
    rules = session.answer('term', {'iri': EX + 'Vessel'})['rules']
    script = ("const { RuleReader, sentence } = require(process.argv[1]); const rules = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
              "const [shape] = new RuleReader(rules).shapes();"
              "console.log(JSON.stringify({ title: shape.title, targets: shape.targets.length, notes: shape.notes,"
              " rules: shape.rules.map(sentence), messages: shape.rules.map(r => r.message || null), warnings: shape.rules.map(r => r.warning || null) }));")
    run = subprocess.run(['node', '-e', script, str(bundle)], input=json.dumps(rules), capture_output=True, text=True, check=True)
    said = json.loads(run.stdout)
    assert said['title'] == 'VesselShape' and said['targets'] == 1 and said['notes'] == ['What every vessel must say.']
    # The rules on the thing itself come first, then each property's in the shape's own order.
    assert said['rules'] == [SENTENCES[6]] + SENTENCES[:6]
    assert 'Every vessel has an owner.' in said['messages'] and 'a warning only' in said['warnings']
    # A constraint the reader has no words for is still shown, by its name: 'fooBar' above. None is dropped.
    assert any('fooBar' in s for s in said['rules'])


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_rule_is_defined_on_a_class_in_the_page_shown_in_words_and_removed(pinned, tmp_path):
    path = tmp_path / 'fleet.ttl'
    path.write_text(SHAPES)
    folder = tmp_path / 'published'  # a folder of files is never edited, so this source is read-only
    folder.mkdir()
    (folder / 'fleet.ttl').write_text(SHAPES)
    session = Session({'fleet': path, 'published': folder}, tmp_path / 'cache', contract=pinned, edit=True)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/rules.cjs'), url, os.environ.get('PRONTOVIEW_RULES_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    # The rules of the class, in words, in the detail panel and in the Rules view.
    assert 'owner: is required; is a Person' in seen['before']
    assert seen['listed'] == ['VesselShape']
    # The new rule, made from the form: required, one value, text, with a message.
    assert seen['added'].startswith('Saved') and 'Hull number: is required, exactly one value; is text' in seen['after']
    assert seen['person_added'].startswith('Saved') and seen['listed_after'] == ['PersonShape', 'VesselShape']
    assert seen['removed'].startswith('Saved') and not any('Hull number' in s for s in seen['after_removal'])
    # A read-only source offers no way to define a rule.
    assert seen['read_only_forms'] == 0
    assert seen['errors'] == []
    graph = {(str(t.subject), str(t.predicate), str(t.object)) for t in ox.parse(path.read_bytes(), format=ox.RdfFormat.TURTLE)}
    person_rule = (f'<{EX}PersonShape-name>', '<http://www.w3.org/ns/shacl#in>', f'<{EX}PersonShape-name-in-1>')
    assert person_rule in graph and (f'<{EX}PersonShape>', '<http://www.w3.org/ns/shacl#targetClass>', f'<{EX}Person>') in graph
    assert not any('Hull' in t[0] for t in graph)
    # A harness defines the same rule over MCP and gets the same statements as the page made: the two agree.
    twin = tmp_path / 'twin.ttl'
    twin.write_text(SHAPES)
    again = Session({'twin': twin}, tmp_path / 'cache', contract=pinned, edit=True)
    tools = Tools(again)
    revision = again.changes('twin')['revision']
    answer = tools.call('add_rule', {'base_revision': revision, 'iri': EX + 'Person', 'path': EX + 'name', 'kind': 'list',
                                     'values': ['Captain', 'Owner']})
    assert not answer['isError'], answer
    named = lambda g: {t for t in g if '_:' not in t[0] and '_:' not in t[2]}
    made = {(str(t.subject), str(t.predicate), str(t.object)) for t in ox.parse(twin.read_bytes(), format=ox.RdfFormat.TURTLE)}
    assert named(made) == named(graph)
    said = tools.call('rules', {'iri': EX + 'Person'})['structuredContent']
    assert said['shapes'] == [EX + 'PersonShape'] and tools.call('list_rules', {})['structuredContent']['total'] == 2
