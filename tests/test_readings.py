"""Readings a source declares about itself: questions and how their answers are drawn, facets and start points,
pictures and documents beside the source, a crowded relation grouped by class, and two data sources compared
(spec 013 Q-01 to Q-08, spec 005 V-21 to V-24, spec 006 V-25 to V-27; changes 040 to 044).

The fixture is a small, fictional organisation: an ontology with three facets, questions in SHACL-AF form, and data
whose items link to pictures and documents beside it. Each requirement is shown to catch a planted defect."""
from __future__ import annotations

import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import threading

import pytest

from prontoview import readings
from prontoview.cli import main
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session, make_server

O, D = 'https://example.org/org#', 'https://example.org/data/'
ONTOLOGY = '''@prefix : <https://example.org/org#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix void: <http://rdfs.org/ns/void#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
<https://example.org/org> a owl:Ontology ; rdfs:label "Organisation" ; void:exampleResource :Team, <https://example.org/data/platform> ;
  sh:declare [ sh:prefix "org" ; sh:namespace "https://example.org/org#"^^xsd:anyURI ] .
:Facets a skos:ConceptScheme ; rdfs:label "Facets" .
:People a skos:Concept ; skos:inScheme :Facets ; rdfs:label "People" ; sh:order 1 ; skos:definition "Who does the work." .
:Work a skos:Concept ; skos:inScheme :Facets ; rdfs:label "Work" ; sh:order 2 .
:Money a skos:Concept ; skos:inScheme :Facets ; rdfs:label "Money" ; sh:order 3 .
:Person a owl:Class ; rdfs:label "Person" ; dcterms:subject :People .
:Team a owl:Class ; rdfs:label "Team" ; dcterms:subject :People ; rdfs:seeAlso :Q-heat .
:Service a owl:Class ; rdfs:label "Service" ; dcterms:subject :Work .
:Step a owl:Class ; rdfs:label "Step" ; dcterms:subject :Work .
:CostCentre a owl:Class ; rdfs:label "Cost centre" ; dcterms:subject :Money .
:Q-members a sh:SPARQLSelectExecutable ; rdfs:label "Who is in each team?" ; dcterms:subject :Team ;
  rdfs:comment "Every person, with the team they belong to." ; sh:prefixes <https://example.org/org> ;
  sh:select """SELECT ?team ?person WHERE { ?person org:memberOf ?team } ORDER BY ?team ?person""" .
:Q-heat a sh:SPARQLSelectExecutable ; rdfs:label "How much does each team spend on each service?" ; dcterms:type "heat map" ;
  sh:select """PREFIX org: <https://example.org/org#> SELECT ?team ?service ?spend WHERE { ?u a org:Use ; org:by ?team ; org:of ?service ; org:spend ?spend } ORDER BY ?team ?service""" .
:Q-flow a sh:SPARQLSelectExecutable ; rdfs:label "How does a request flow?" ; dcterms:type "diagram" ; dcterms:subject :Step ;
  sh:select """PREFIX org: <https://example.org/org#> SELECT ?from ?to WHERE { ?from org:next ?to }""" .
:Q-reach a sh:SPARQLSelectExecutable ; rdfs:label "A question that reaches out" ;
  sh:select """SELECT * WHERE { SERVICE <https://example.com/sparql> { ?s ?p ?o } }""" .
:Q-change a sh:SPARQLSelectExecutable ; rdfs:label "A question that changes things" ;
  sh:select """DELETE WHERE { ?s ?p ?o }""" .
:Q-ask a sh:SPARQLSelectExecutable ; rdfs:label "A question that only asks" ; sh:select """ASK { ?s ?p ?o }""" .
:Q-quoted a sh:SPARQLSelectExecutable ; rdfs:label "Which services are called SERVICE?" ;
  sh:select """SELECT ?s WHERE { ?s <http://www.w3.org/2000/01/rdf-schema#label> "SERVICE desk" }""" .
'''
DATA = '''@prefix org: <https://example.org/org#> .
@prefix d: <https://example.org/data/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix schema: <https://schema.org/> .
d:platform a org:Team ; rdfs:label "Platform" ; foaf:depiction <pictures/platform.png> ; foaf:page <docs/charter.pdf>, <https://example.com/platform> ;
  schema:image <pictures/missing.png>, <../outside.png> .
d:payments a org:Team ; rdfs:label "Payments" .
d:ada a org:Person ; rdfs:label "Ada" ; org:memberOf d:platform .
d:bea a org:Person ; rdfs:label "Bea" ; org:memberOf d:payments .
d:hosting a org:Service ; rdfs:label "Hosting" .
d:search a org:Service ; rdfs:label "Search desk" .
d:u1 a org:Use ; rdfs:label "Use 1" ; org:by d:platform ; org:of d:hosting ; org:spend 120 .
d:u2 a org:Use ; rdfs:label "Use 2" ; org:by d:platform ; org:of d:search ; org:spend 30 .
d:u3 a org:Use ; rdfs:label "Use 3" ; org:by d:payments ; org:of d:hosting ; org:spend 75 .
d:ask a org:Step ; rdfs:label "Ask" ; org:next d:triage .
d:triage a org:Step ; rdfs:label "Triage" ; org:next d:build .
d:build a org:Step ; rdfs:label "Build" .
'''
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')


def crowd() -> str:
    """A team with many members of three classes and some of none, so the relation is crowded."""
    lines = ['@prefix org: <https://example.org/org#> .', '@prefix d: <https://example.org/data/> .',
             '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .', 'd:hub a org:Team ; rdfs:label "Hub" .']
    for n in range(14):
        lines.append(f'd:p{n:02d} a org:Person ; rdfs:label "Person {n:02d}" ; org:near d:hub .')
    for n in range(4):
        lines.append(f'd:s{n} a org:Service ; rdfs:label "Service {n}" ; org:near d:hub .')
    for n in range(3):
        lines.append(f'd:x{n} rdfs:label "Thing {n}" ; org:near d:hub .')
    for n in range(12):
        lines.append(f'd:c{n:02d} a org:CostCentre ; rdfs:label "Centre {n:02d}" ; org:near d:other .')
    lines.append('d:other a org:Team ; rdfs:label "Other" .')
    return '\n'.join(lines) + '\n'


@pytest.fixture
def org(tmp_path):
    (tmp_path / 'org.ttl').write_text(ONTOLOGY)
    (tmp_path / 'records.ttl').write_text(DATA)
    (tmp_path / 'pictures').mkdir()
    (tmp_path / 'pictures' / 'platform.png').write_bytes(PNG)
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'docs' / 'charter.pdf').write_bytes(b'%PDF-1.4 a charter')
    (tmp_path / 'secret.txt').write_text('not linked from anything')
    (tmp_path.parent / 'outside.png').write_bytes(PNG)
    return tmp_path


def session(org, **more):
    return Session({'org': org / 'org.ttl', 'records': org / 'records.ttl'}, org / 'cache', about={'records': {'ontology': 'org'}}, **more)


# --- questions and presentations (Q-01 to Q-06) ----------------------------------------------------------------------

def test_the_questions_a_source_declares_are_listed_with_what_they_are_about(org):
    told = session(org).answer('questions', {'source': 'records'})
    words = [q['words'] for q in told['items']]
    assert 'Who is in each team?' in words and 'How does a request flow?' in words and told['total'] == 7
    members = next(q for q in told['items'] if q['words'] == 'Who is in each team?')
    assert members['about'] == [{'iri': O + 'Team', 'label': 'Team'}] and members['drawing'] == 'table'
    assert members['comment'] == 'Every person, with the team they belong to.'
    heat = next(q for q in told['items'] if q['iri'] == O + 'Q-heat')
    assert heat['drawing'] == 'heat map' and heat['about'] == [{'iri': O + 'Team', 'label': 'Team'}]  # linked with rdfs:seeAlso


def test_a_question_is_answered_over_the_data_with_labels(org):
    told = session(org).answer('question', {'source': 'records', 'iri': O + 'Q-members'})
    assert told['columns'] == ['team', 'person'] and told['complete']
    assert [[c['label'] for c in row] for row in told['rows']] == [['Payments', 'Bea'], ['Platform', 'Ada']]
    heat = session(org).answer('question', {'source': 'records', 'iri': O + 'Q-heat'})
    assert [r[2]['value'] for r in heat['rows']] == ['75', '120', '30'] and heat['drawing'] == 'heat map'


@pytest.mark.parametrize('iri, words', [('Q-reach', 'may not ask another service'), ('Q-change', 'may only read'),
                                        ('Q-ask', 'Only a SELECT question')])
def test_a_question_that_reaches_out_changes_things_or_is_not_a_select_is_not_run(org, iri, words):
    s = session(org)
    before = len(s.index('records').store)
    told = s.answer('question', {'source': 'records', 'iri': O + iri})
    assert words in told['refusal'] and told['rows'] == []
    assert len(s.index('records').store) == before


def test_a_keyword_inside_a_string_or_address_is_not_mistaken_for_one(org):
    told = session(org).answer('question', {'source': 'records', 'iri': O + 'Q-quoted'})
    assert 'refusal' not in told and told['rows'] == []


def test_a_term_offers_the_questions_about_it_and_an_unknown_question_is_not_found(org):
    s = session(org)
    term = s.answer('term', {'source': 'records', 'iri': O + 'Team'})
    assert [q['words'] for q in term['questions']] == ['How much does each team spend on each service?', 'Who is in each team?']
    # An item of a class is offered the questions about its class.
    item = s.answer('term', {'source': 'records', 'iri': D + 'platform'})
    assert [q['words'] for q in item['questions']] == ['How much does each team spend on each service?', 'Who is in each team?']
    assert s.answer('term', {'source': 'records', 'iri': D + 'hosting'})['questions'] == []
    with pytest.raises(KeyError):
        s.answer('question', {'source': 'records', 'iri': O + 'Team'})


def test_an_answer_is_cut_at_its_row_limit_and_says_so(org, monkeypatch):
    monkeypatch.setattr(readings, 'QUESTION_ROWS', 1)
    told = session(org).answer('question', {'source': 'records', 'iri': O + 'Q-members'})
    assert len(told['rows']) == 1 and told['complete'] is False


# --- facets and start points (Q-07, Q-08) ----------------------------------------------------------------------------

def test_facets_list_their_classes_in_order_with_their_items(org):
    told = session(org).answer('facets', {'source': 'records'})
    assert [f['label'] for f in told['facets']] == ['People', 'Work', 'Money']
    people = told['facets'][0]
    assert people['definition'] == 'Who does the work.'
    assert [(c['label'], c['items']) for c in people['classes']] == [('Person', 2), ('Team', 2)]
    assert [s['label'] for s in told['start']] == ['Team', 'Platform']


def test_a_concept_no_class_is_placed_under_is_not_a_facet_and_a_start_point_that_is_not_there_is_dropped(org):
    text = ONTOLOGY.replace(':CostCentre a owl:Class ; rdfs:label "Cost centre" ; dcterms:subject :Money .',
                            ':CostCentre a owl:Class ; rdfs:label "Cost centre" .')
    (org / 'org.ttl').write_text(text.replace('void:exampleResource :Team,', 'void:exampleResource :Gone, :Team,'))
    told = session(org).answer('facets', {'source': 'records'})
    assert [f['label'] for f in told['facets']] == ['People', 'Work']
    assert [s['label'] for s in told['start']] == ['Team', 'Platform']


# --- pictures and documents (V-22 to V-24) ---------------------------------------------------------------------------

def test_a_term_lists_its_pictures_and_documents_and_where_each_can_be_read(org):
    linked = session(org).answer('term', {'source': 'records', 'iri': D + 'platform'})['linked']
    seen = {(e['name'], e['kind'], e['where']) for e in linked}
    assert seen == {('platform.png', 'picture', 'local'), ('missing.png', 'picture', 'unavailable'), ('outside.png', 'picture', 'unavailable'),
                    ('charter.pdf', 'document', 'local'), ('platform', 'document', 'web')}


def test_a_file_beside_the_source_is_read_and_nothing_else_is(org):
    s = session(org)
    picture = (org / 'pictures' / 'platform.png').resolve().as_uri()
    told = s.answer('file', {'source': 'records', 'iri': D + 'platform', 'address': picture})
    assert base64.b64decode(told['data']) == PNG and told['type'] == 'image/png' and told['kind'] == 'picture'
    # A file the term does not link to, one outside the source's folder, one on the web, and one that is not there.
    for address, error in (((org / 'secret.txt').resolve().as_uri(), KeyError),
                           ((org.parent / 'outside.png').resolve().as_uri(), PermissionError),
                           ('https://example.com/platform', PermissionError),
                           ((org / 'pictures' / 'missing.png').resolve().as_uri(), PermissionError)):
        with pytest.raises(error):
            s.answer('file', {'source': 'records', 'iri': D + 'platform', 'address': address})
    with pytest.raises(KeyError):  # a term that links to nothing
        s.answer('file', {'source': 'records', 'iri': D + 'ada', 'address': picture})


def test_a_file_too_large_to_show_is_refused(org, monkeypatch):
    monkeypatch.setattr(readings, 'FILE_LIMIT', 10)
    with pytest.raises(ValueError, match='larger than ProntoView shows'):
        session(org).answer('file', {'source': 'records', 'iri': D + 'platform', 'address': (org / 'pictures' / 'platform.png').resolve().as_uri()})


# --- a crowded relation grouped by class (V-21) ----------------------------------------------------------------------

def test_a_crowded_relation_of_several_classes_is_grouped_by_class_first(tmp_path):
    (tmp_path / 'org.ttl').write_text(ONTOLOGY)
    (tmp_path / 'crowd.ttl').write_text(crowd())
    s = Session({'org': tmp_path / 'org.ttl', 'crowd': tmp_path / 'crowd.ttl'}, tmp_path / 'cache', about={'crowd': {'ontology': 'org'}})
    focus = s.answer('focus', {'source': 'crowd', 'iri': D + 'hub'})
    near = next(g for g in focus['in'] if g['predicate'] == O + 'near')
    assert near['count'] == 21 and 'groups' not in near
    assert [(c['label'], c['count'], c['open']) for c in near['classes']] == [('Person', 14, True), ('Service', 4, False), ('No class', 3, False)]
    people = s.answer('groups', {'source': 'crowd', 'iri': D + 'hub', 'predicate': O + 'near', 'direction': 'in', 'class': O + 'Person', 'depth': 0})
    assert people['count'] == 14 and len(people['groups']) == 2
    services = s.answer('groups', {'source': 'crowd', 'iri': D + 'hub', 'predicate': O + 'near', 'direction': 'in', 'class': O + 'Service'})
    assert [m['label'] for m in services['members']] == ['Service 0', 'Service 1', 'Service 2', 'Service 3']
    loose = s.answer('groups', {'source': 'crowd', 'iri': D + 'hub', 'predicate': O + 'near', 'direction': 'in', 'class': '-'})
    assert [m['label'] for m in loose['members']] == ['Thing 0', 'Thing 1', 'Thing 2']
    # A crowded relation whose members are all of one class is split by label range, as before.
    other = next(g for g in s.answer('focus', {'source': 'crowd', 'iri': D + 'other'})['in'] if g['predicate'] == O + 'near')
    assert 'classes' not in other and len(other['groups']) == 2
    with pytest.raises(KeyError):
        s.answer('groups', {'source': 'crowd', 'iri': D + 'hub', 'predicate': O + 'near', 'direction': 'in', 'class': O + 'Nothing'})


# --- two data sources compared, each with its note (V-25 to V-27) ----------------------------------------------------

def test_two_data_sources_on_one_ontology_are_compared_item_by_item(org):
    run = DATA.replace('d:u1 a org:Use ; rdfs:label "Use 1" ; org:by d:platform ; org:of d:hosting ; org:spend 120 .',
                       'd:u1 a org:Use ; rdfs:label "Use 1" ; org:by d:platform ; org:of d:hosting ; org:spend 90 .')
    run = run.replace('d:bea a org:Person ; rdfs:label "Bea" ; org:memberOf d:payments .', '')
    run += '@prefix d2: <https://example.org/data/> .\nd2:cy a <https://example.org/org#Person> ; <http://www.w3.org/2000/01/rdf-schema#label> "Cy" .\n'
    (org / 'run.ttl').write_text(run)
    s = Session({'org': org / 'org.ttl', 'records': org / 'records.ttl', 'run': org / 'run.ttl'}, org / 'cache',
                about={'records': {'ontology': 'org', 'title': 'The record'}, 'run': {'ontology': 'org', 'note': 'simulated'}})
    sources = {x['name']: x for x in s.describe()['sources']}
    assert sources['records']['comparable'] == ['run'] and sources['run']['note'] == 'simulated' and sources['org']['comparable'] == []
    told = s.answer('compare', {'source': 'records', 'other': 'run'})
    assert told['first'] == {'name': 'records', 'title': 'The record', 'note': None}
    assert told['second'] == {'name': 'run', 'title': 'run', 'note': 'simulated'}
    assert [i['label'] for i in told['only_first']] == ['Bea'] and [i['label'] for i in told['only_second']] == ['Cy']
    assert [c['label'] for c in told['changed']] == ['Use 1'] and told['changed_total'] == 1
    assert told['changed'][0]['first'][0]['value'] == '120' and told['changed'][0]['second'][0]['value'] == '90'
    # Every item of the run carries its note; the record's items carry none.
    assert s.answer('term', {'source': 'run', 'iri': D + 'ada'})['note'] == 'simulated'
    assert 'note' not in s.answer('term', {'source': 'records', 'iri': D + 'ada'})
    # Only two data sources mapped onto the same ontology are compared.
    with pytest.raises(ValueError):
        s.answer('compare', {'source': 'records', 'other': 'org'})
    with pytest.raises(KeyError):
        s.answer('compare', {'source': 'records', 'other': 'nowhere'})


def test_the_command_line_gives_a_note_and_a_title(org, capsys):
    with pytest.raises(SystemExit):
        main(['serve', str(org / 'records.ttl'), '--note', 'nowhere=simulated', '--no-browser'])
    assert '--note as NAME=NOTE' in capsys.readouterr().err


# --- the same readings served to a host and by the local server ------------------------------------------------------

def test_a_host_serves_every_reading_and_the_local_server_answers_them(org):
    viewer = ReadOnlyViewer({'org': org / 'org.ttl', 'records': org / 'records.ttl'}, org / 'cache-hosted',
                            about={'records': {'ontology': 'org'}})
    for path, query in (('api/questions', {}), ('api/question', {'iri': O + 'Q-flow'}), ('api/facets', {}),
                        ('api/file', {'iri': D + 'platform', 'address': (org / 'docs' / 'charter.pdf').resolve().as_uri()})):
        status, body = viewer.answer(path, {'source': 'records', **query})
        assert status == 200, (path, body)
    status, body = viewer.answer('api/file', {'source': 'records', 'iri': D + 'platform', 'address': 'https://example.com/platform'})
    assert status == 403
    s = session(org)
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f'http://127.0.0.1:{server.server_port}'
        url = f'{base}/api/question?source=records&iri={O}Q-flow'.replace('#', '%23')
        told = json.loads(urlopen(Request(url, headers={'X-ProntoView-Token': s.token})).read())
        assert sorted([c['label'] for c in r] for r in told['rows']) == [['Ask', 'Triage'], ['Triage', 'Build']]
        with pytest.raises(HTTPError) as refused:
            urlopen(f'{base}/api/facets?source=records')
        assert refused.value.code == 403
    finally:
        server.shutdown(); server.server_close()
