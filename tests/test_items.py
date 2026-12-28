"""Editing the data mapped onto an ontology, through the data's own owner (spec 002 I-01 to I-09, change 030).

A fixture ontology with shapes for two classes (required text, a date, an allowed list, a reference to an item of the
other class, at most one value, and one warning), data mapped onto it, and a stand-in data authoring service with three
modes: apply, propose and refuse. Each requirement is shown to catch a planted defect."""
from __future__ import annotations

import functools
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import anyio
import jsonschema
import pytest

from prontoview import editing, items, mcp_server
from prontoview.cli import main
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import SECURITY_HEADERS, Session, make_server
from test_mcp import data as mcp_data, harness, params
from test_page import HERE, node_playwright
from test_site import host

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / 'docs/data-authoring.schema.json').read_text())
T, D = 'https://example.org/team#', 'https://example.org/data/'
ONTOLOGY = '''@prefix : <https://example.org/team#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
<https://example.org/team> a owl:Ontology ; rdfs:label "Team" .
:Person a owl:Class ; rdfs:label "Person" .
:Project a owl:Class ; rdfs:label "Project" .
:PersonShape a sh:NodeShape ; sh:targetClass :Person ;
  sh:property :PersonShape-name, :PersonShape-born, :PersonShape-role, :PersonShape-worksOn, :PersonShape-email .
:PersonShape-name sh:path :name ; sh:name "Name" ; sh:order 1 ; sh:datatype xsd:string ; sh:minCount 1 ; sh:maxCount 1 .
:PersonShape-born sh:path :born ; sh:name "Born" ; sh:order 2 ; sh:datatype xsd:date ; sh:maxCount 1 .
:PersonShape-role sh:path :role ; sh:name "Role" ; sh:order 3 ; sh:in ( "lead" "member" ) ; sh:maxCount 1 .
:PersonShape-worksOn sh:path :worksOn ; sh:name "Works on" ; sh:order 4 ; sh:class :Project .
:PersonShape-email sh:path :email ; sh:name "Email" ; sh:order 5 ; sh:pattern "@" ; sh:severity sh:Warning .
:ProjectShape a sh:NodeShape ; sh:targetClass :Project ;
  sh:property :ProjectShape-title, :ProjectShape-started, :ProjectShape-lead .
:ProjectShape-title sh:path :title ; sh:name "Title" ; sh:datatype xsd:string ; sh:minCount 1 ; sh:maxCount 1 .
:ProjectShape-started sh:path :started ; sh:name "Started" ; sh:datatype xsd:date .
:ProjectShape-lead sh:path :lead ; sh:name "Lead" ; sh:class :Person ; sh:maxCount 1 .
'''
DATA = '''@prefix : <https://example.org/team#> .
@prefix d: <https://example.org/data/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
d:ada a :Person ; rdfs:label "Ada" ; :name "Ada" ; :born "1990-04-01"^^xsd:date ; :role "lead" ; :worksOn d:apollo ; rdfs:comment "Joined in spring" .
d:bea a :Person ; rdfs:label "Bea" ; :name "Bea" ; :role "member" .
d:apollo a :Project ; rdfs:label "Apollo" ; :title "Apollo" ; :started "2026-01-05"^^xsd:date ; :lead d:ada .
d:hermes a :Project ; rdfs:label "Hermes" ; :title "Hermes" .
'''
QUADS = '''<https://example.org/data/ada> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <https://example.org/team#Person> <https://example.org/graphs/people> .
<https://example.org/data/ada> <https://example.org/team#name> "Ada" <https://example.org/graphs/people> .
<https://example.org/data/ada> <https://example.org/team#role> "lead" <https://example.org/graphs/people> .
<https://example.org/data/apollo> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <https://example.org/team#Project> <https://example.org/graphs/work> .
<https://example.org/data/apollo> <https://example.org/team#title> "Apollo" <https://example.org/graphs/work> .
'''
ADA, APOLLO = D + 'ada', D + 'apollo'
# The page's form and MCP's edit_item send the same change: Ada becomes a member, with a note.
DEMOTE = {T + 'role': ['member']}


class StandIn:
    """A stand-in data authoring service: it keeps every request's bytes and answers as its mode says. In apply mode it
    writes the change to the data file, as the real owner of an export would."""

    def __init__(self, data_file: Path | None = None):
        self.mode, self.received, self.data_file = 'propose', [], data_file
        stand_in = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args): pass

            def answer(self, status, body):
                raw = json.dumps(body).encode() if not isinstance(body, bytes) else body
                self.send_response(status); self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw))); self.end_headers(); self.wfile.write(raw)

            def do_GET(self):  # the browser test sets the mode here
                stand_in.mode = self.path.rsplit('=', 1)[-1]
                self.answer(200, {'mode': stand_in.mode, 'received': len(stand_in.received)})

            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                stand_in.received.append(body)
                change = json.loads(body)
                n = len(stand_in.received)
                if stand_in.mode == 'apply':
                    done = editing.EditableFile(stand_in.data_file, stand_in.data_file.parent / 'service-history').apply(
                        change['revision'], change['add'], change['remove'], change['note'])
                    return self.answer(200, {'outcome': 'applied', 'revision': done['revision'], 'message': f'Applied as change {n}'})
                if stand_in.mode == 'propose':
                    return self.answer(200, {'outcome': 'proposed', 'reference': f'CR-{n}', 'approver': 'Dana Reyes',
                                             'message': 'Sent to Dana for approval'})
                if stand_in.mode == 'refuse':
                    return self.answer(409, {'outcome': 'refused', 'reason': 'People records are frozen until Monday'})
                if stand_in.mode == 'markup':
                    return self.answer(200, {'outcome': 'refused', 'reason': '<img src=x onerror=alert(1)> is not allowed'})
                return self.answer(200, {'ok': True})  # an answer the interface does not allow

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/changes'

    def close(self):
        self.server.shutdown(); self.server.server_close()


@pytest.fixture
def team(tmp_path):
    (tmp_path / 'team.ttl').write_text(ONTOLOGY)
    (tmp_path / 'people.ttl').write_text(DATA)
    return tmp_path


@pytest.fixture
def service(team):
    stand_in = StandIn(team / 'people.ttl')
    yield stand_in
    stand_in.close()


def session(team, service=None, edit=False, data='people.ttl', **more):
    about = {'people': {'ontology': 'team', **({'authoring': service.url} if service else {})}}
    return Session({'team': team / 'team.ttl', 'people': team / data}, team / 'cache', edit=edit, about=about, **more)


def shape_of(field):
    return {k: field[k] for k in ('label', 'kind', 'required', 'single', 'class')} | {
        'choices': [c['key'] for c in field['choices']] if field['choices'] else None}


PERSON = [{'label': 'Name', 'kind': 'text', 'required': True, 'single': True, 'class': None, 'choices': None},
          {'label': 'Born', 'kind': 'date', 'required': False, 'single': True, 'class': None, 'choices': None},
          {'label': 'Role', 'kind': 'choice', 'required': False, 'single': True, 'class': None, 'choices': ['lead', 'member']},
          {'label': 'Works on', 'kind': 'link', 'required': False, 'single': False, 'class': T + 'Project', 'choices': None},
          {'label': 'Email', 'kind': 'text', 'required': False, 'single': False, 'class': None, 'choices': None}]
PROJECT = [{'label': 'Lead', 'kind': 'link', 'required': False, 'single': True, 'class': T + 'Person', 'choices': None},
           {'label': 'Started', 'kind': 'date', 'required': False, 'single': False, 'class': None, 'choices': None},
           {'label': 'Title', 'kind': 'text', 'required': True, 'single': True, 'class': None, 'choices': None}]


def test_the_form_has_exactly_the_fields_the_shapes_state(team, service):
    s = session(team, service)
    form = s.item_form('people', ADA)
    assert [shape_of(f) for f in form['fields']] == PERSON
    assert {f['label']: [v['key'] for v in f['values']] for f in form['fields']} == {
        'Name': ['Ada'], 'Born': ['1990-04-01'], 'Role': ['lead'], 'Works on': [APOLLO], 'Email': []}
    # A property no shape describes is a plain statement, apart from the fields; the type is neither.
    assert [o['predicate_label'] for o in form['other']] == ['comment', 'label']
    assert form['owner'] == 'service' and form['revision'] == editing.revision(team / 'people.ttl') and form['pending'] == []
    # Add an item does the same for each class, empty.
    assert [shape_of(f) for f in s.item_form('people', of_class=T + 'Project')['fields']] == PROJECT
    assert [shape_of(f) for f in s.item_form('people', of_class=T + 'Person')['fields']] == PERSON
    assert all(not f['values'] for f in s.item_form('people', of_class=T + 'Person')['fields'])
    assert s.item_form('people', of_class=T + 'Person')['namespace'] == D
    # MCP gives the same form.
    tools = mcp_server.Tools(s)
    assert json.loads(tools.call('item_form', {'source': 'people', 'iri': ADA})['content'][0]['text'])['fields'] == form['fields']


def test_a_field_the_shapes_do_not_state_is_refused(team, service):
    s = session(team, service)
    revision = s.revision_of('people')
    with pytest.raises(editing.EditError, match='The rules state no field for https://example.org/team#nickname'):
        s.item_change('people', ADA, revision, {T + 'nickname': ['Ad']})
    # A plain statement may not stand in for a field, nor change the item's class.
    with pytest.raises(editing.EditError, match='has a field of its own'):
        s.item_change('people', ADA, revision, {}, add=[{'subject': {'iri': ADA}, 'predicate': {'iri': T + 'role'}, 'object': {'value': 'member'}}])
    with pytest.raises(editing.EditError, match='about the item itself'):
        s.item_change('people', ADA, revision, {}, add=[{'subject': {'iri': APOLLO}, 'predicate': {'iri': T + 'x'}, 'object': {'value': 'y'}}])
    assert service.received == []


@pytest.mark.parametrize('values, words', [
    ({T + 'name': []}, 'name: is required'),                                    # a required value removed
    ({T + 'role': ['boss']}, 'role: "boss" is not one of "lead", "member"'),    # a value outside the list
    ({T + 'born': ['1990-04-01', '1991-01-01']}, 'born: has 2 values, only one allowed'),
    ({T + 'worksOn': [D + 'bea']}, 'worksOn: Bea is not a Project'),
])
def test_a_change_that_breaks_a_rule_is_blocked_in_the_page_and_over_mcp_and_never_sent(team, service, values, words):
    s = session(team, service)
    before = (team / 'people.ttl').read_bytes()
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        status, answer = post(server, s, 'item', {'source': 'people', 'iri': ADA, 'base_revision': s.revision_of('people'), 'values': values})
    finally:
        server.shutdown(); server.server_close()
    assert status == 422 and answer['outcome'] == 'blocked' and not answer['accepted']
    assert words in [p['message'] for p in answer['problems']]
    result = mcp_server.Tools(s).call('edit_item', {'source': 'people', 'iri': ADA, 'base_revision': s.revision_of('people'), 'values': values})
    assert result['isError'] and words in result['content'][0]['text'] and 'not sent' in result['content'][0]['text']
    assert service.received == [] and (team / 'people.ttl').read_bytes() == before and s.pending('people') == []


def test_a_warning_is_shown_and_does_not_block(team, service):
    s = session(team, service)
    out = s.item_change('people', ADA, s.revision_of('people'), {T + 'email': ['ada at example']})
    assert out['outcome'] == 'proposed' and [w['message'] for w in out['warnings']] == ['email: "ada at example" does not match @']
    assert len(service.received) == 1


def post(server, s, path, body):
    request = Request(f'http://127.0.0.1:{server.server_port}/api/{path}', data=json.dumps(body).encode(), method='POST',
                      headers={'Content-Type': 'application/json', 'X-ProntoView-Token': s.token,
                               'Origin': f'http://127.0.0.1:{server.server_port}', 'Host': f'127.0.0.1:{server.server_port}'})
    try:
        with urlopen(request) as response:
            return response.status, json.load(response)
    except HTTPError as exc:
        return exc.code, json.loads(exc.read())


def test_the_page_and_mcp_send_the_same_bytes_and_they_meet_the_schema(team, service):
    s = session(team, service)
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        status, page = post(server, s, 'item', {'source': 'people', 'iri': ADA, 'base_revision': s.revision_of('people'),
                                                'values': DEMOTE, 'note': 'Ada hands the lead to Bea'})
    finally:
        server.shutdown(); server.server_close()
    assert status == 200 and page['outcome'] == 'proposed'

    async def steps(client):
        return mcp_data(await client.call_tool('edit_item', {'source': 'people.ttl', 'iri': ADA, 'base_revision': editing.revision(team / 'people.ttl'),
                                                             'values': DEMOTE, 'note': 'Ada hands the lead to Bea'}))
    answer = anyio.run(harness, params(str(team / 'team.ttl'), str(team / 'people.ttl'), '--map', 'people.ttl=team.ttl',
                                       '--authoring', f'people.ttl={service.url}', '--cache', str(team / 'cache2')), steps)
    assert answer['outcome'] == 'proposed' and answer['answer'] == {'outcome': 'proposed', 'reference': 'CR-2', 'approver': 'Dana Reyes',
                                                                    'message': 'Sent to Dana for approval'}
    first, second = service.received
    # The source's name differs (the command line names a source by its file), so compare with that one difference.
    assert second == first.replace(b'"source":"people"', b'"source":"people.ttl"')
    request = json.loads(first)
    jsonschema.validate(request, {**SCHEMA, '$ref': '#/$defs/request'})
    assert request == {'interface': 'prontoview-data-authoring/1', 'source': 'people', 'revision': editing.revision(team / 'people.ttl'),
                       'item': ADA, 'new': False, 'note': 'Ada hands the lead to Bea',
                       'add': [{'subject': {'iri': ADA}, 'predicate': {'iri': T + 'role'}, 'object': {'value': 'member'}}],
                       'remove': [{'subject': {'iri': ADA}, 'predicate': {'iri': T + 'role'}, 'object': {'value': 'lead'}}]}
    assert first == items.encode(request)  # sorted keys, no spaces
    # A planted defect: a request missing its revision does not meet the schema.
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({k: v for k, v in request.items() if k != 'revision'}, {**SCHEMA, '$ref': '#/$defs/request'})
    for good in ({'outcome': 'applied', 'revision': 'r2'}, {'outcome': 'proposed', 'reference': 'CR-1', 'approver': 'Dana'},
                 {'outcome': 'refused', 'reason': 'No'}):
        jsonschema.validate(good, {**SCHEMA, '$ref': '#/$defs/answer'})
        assert items.read_answer(good)[0] == good
    for bad in ({'outcome': 'applied'}, {'outcome': 'proposed', 'reference': 'CR-1'}, {'outcome': 'maybe'}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, {**SCHEMA, '$ref': '#/$defs/answer'})
        assert items.read_answer(bad)[0] is None


def test_apply_reopens_at_the_new_revision(team, service):
    service.mode = 'apply'
    s = session(team, service)
    before = s.revision_of('people')
    out = s.item_change('people', ADA, before, DEMOTE, note='Demote')
    assert out['outcome'] == 'applied' and out['from'] == 'service' and out['message'] == 'Applied as change 1'
    assert out['revision'] == editing.revision(team / 'people.ttl') != before
    form = s.item_form('people', ADA)
    assert form['revision'] == out['revision'] and [v['key'] for v in form['fields'][2]['values']] == ['member']
    assert not (team / 'cache' / 'edits').exists()  # ProntoView wrote no file and kept no history of its own


def test_propose_lists_the_change_as_pending_and_changes_nothing(team, service):
    s = session(team, service)
    before = (team / 'people.ttl').read_bytes()
    out = s.item_change('people', ADA, s.revision_of('people'), DEMOTE, note='Demote')
    assert out['outcome'] == 'proposed' and out['reference'] == 'CR-1' and out['approver'] == 'Dana Reyes'
    assert (team / 'people.ttl').read_bytes() == before
    form = s.item_form('people', ADA)
    assert [v['key'] for v in form['fields'][2]['values']] == ['lead']  # what is shown is unchanged
    assert [(p['reference'], p['approver'], p['note']) for p in form['pending']] == [('CR-1', 'Dana Reyes', 'Demote')]
    assert s.item_form('people', D + 'bea')['pending'] == []
    # Kept across a restart, until the person settles it.
    assert session(team, service).pending('people', ADA)[0]['reference'] == 'CR-1'
    assert s.forget_pending('people', 'CR-1') == {'forgotten': 'CR-1', 'pending': 0}
    with pytest.raises(editing.EditError):
        s.forget_pending('people', 'CR-1')


def test_refuse_leaves_no_trace(team, service):
    service.mode = 'refuse'
    s = session(team, service)
    before = (team / 'people.ttl').read_bytes()
    out = s.item_change('people', ADA, s.revision_of('people'), DEMOTE)
    assert out['outcome'] == 'refused' and out['from'] == 'service' and out['reason'] == 'People records are frozen until Monday'
    assert (team / 'people.ttl').read_bytes() == before and s.pending('people') == [] and not (team / 'cache' / 'pending').exists()
    assert not (team / 'cache' / 'edits').exists()


@pytest.mark.parametrize('mode', ['junk', 'gone'])
def test_an_answer_the_interface_does_not_allow_is_prontoviews_refusal(team, service, mode):
    service.mode = mode
    s = session(team, service)
    if mode == 'gone':
        service.close()
    out = s.item_change('people', ADA, s.revision_of('people'), DEMOTE)
    assert out['outcome'] == 'refused' and out['from'] == 'prontoview' and out['answer'] is None
    assert ('no outcome ProntoView knows' if mode == 'junk' else 'cannot be reached') in out['reason']
    assert s.pending('people') == []


def test_a_named_service_means_no_file_is_written_even_with_edit(team, service):
    s = session(team, service, edit=True)
    before = (team / 'people.ttl').read_bytes()
    assert s.item_owner('people') == ('service', None) and 'people' in s.files
    assert s.item_change('people', ADA, s.revision_of('people'), DEMOTE)['outcome'] == 'proposed'
    assert (team / 'people.ttl').read_bytes() == before and len(service.received) == 1


def test_with_no_service_ones_own_turtle_file_is_changed_and_undone(team):
    s = session(team, edit=True)
    assert s.item_owner('people') == ('file', None)
    before = s.revision_of('people')
    out = s.item_change('people', ADA, before, DEMOTE, note='Demote')
    assert out['outcome'] == 'applied' and out['from'] == 'prontoview'
    assert ':role "member"' in (team / 'people.ttl').read_text() and s.changes('people')['changes'][-1]['note'] == 'Demote'
    made = s.item_change('people', D + 'cyd', out['revision'], {T + 'name': ['Cyd'], T + 'role': ['member']}, of_class=T + 'Person')
    assert made['outcome'] == 'applied' and made['change']['new'] is True
    assert s.item_form('people', D + 'cyd')['classes'] == [{'iri': T + 'Person', 'label': 'Person'}]
    with pytest.raises(editing.EditError, match='already used'):
        s.item_change('people', D + 'cyd', made['revision'], {T + 'name': ['Cyd']}, of_class=T + 'Person')
    s.undo('people', made['revision'])
    assert 'cyd' not in (team / 'people.ttl').read_text()
    # A stale revision is refused and nothing changes.
    with pytest.raises(editing.StaleError):
        s.item_change('people', ADA, before, {T + 'role': ['lead']})
    # Without --edit and with no service, the items cannot be edited at all.
    assert session(team).item_owner('people') == (None, None)
    with pytest.raises(PermissionError):
        session(team).item_change('people', ADA, before, DEMOTE)


def test_nquads_are_never_flattened_and_a_service_receives_each_statements_graph(team, service):
    (team / 'people.nq').write_text(QUADS)
    before = (team / 'people.nq').read_bytes()
    s = session(team, edit=True, data='people.nq')
    assert s.item_owner('people') == ('file', None)
    assert s.item_change('people', ADA, s.revision_of('people'), DEMOTE)['outcome'] == 'applied'
    after = (team / 'people.nq').read_bytes()
    gone, come = set(before.splitlines()) - set(after.splitlines()), set(after.splitlines()) - set(before.splitlines())
    assert len(gone) == len(come) == 1 and all(b'<https://example.org/graphs/people> .' in line for line in gone | come)
    (team / 'people.nq').write_bytes(before)
    s = session(team, service, edit=True, data='people.nq')
    assert s.item_change('people', ADA, s.revision_of('people'), DEMOTE)['outcome'] == 'proposed'
    sent = json.loads(service.received[0])
    people = {'iri': 'https://example.org/graphs/people'}
    assert [st['graph'] for st in sent['add'] + sent['remove']] == [people, people]
    jsonschema.validate(sent, {**SCHEMA, '$ref': '#/$defs/request'})
    s.item_change('people', D + 'zed', s.revision_of('people'), {T + 'title': ['Zeus']}, of_class=T + 'Project')
    assert {st['graph']['iri'] for st in json.loads(service.received[1])['add']} == {'https://example.org/graphs/work'}
    assert (team / 'people.nq').read_bytes() == before


def test_hosted_and_published_views_offer_no_edit_and_never_call_a_service(team, service):
    viewer = ReadOnlyViewer({'team': team / 'team.ttl', 'people': team / 'people.ttl'}, team / 'cache',
                            about={'people': {'ontology': 'team', 'authoring': service.url}})
    sources = viewer.answer('api/session', {})[1]['sources']
    assert all(not s['items_editable'] and s['owner'] is None for s in sources)
    assert viewer.answer('api/item', {'source': 'people', 'iri': ADA})[0] == 404
    with pytest.raises(PermissionError):
        viewer.session.item_change('people', ADA, viewer.session.revision_of('people'), DEMOTE)
    assert viewer.session.services == {}
    out = team / 'site'
    assert main(['publish', str(out), '--source', f'team={team / "team.ttl"}', '--source', f'people={team / "people.ttl"}',
                 '--map', 'people=team']) == 0
    told = (out / 'sources.json').read_text()
    assert 'authoring' not in told and 'items_editable' not in told
    assert service.received == []
    # The content security policy is the one S-03 states, unchanged by this feature.
    assert SECURITY_HEADERS['Content-Security-Policy'] == (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
        "font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


@pytest.mark.parametrize('address', ['http://example.org/changes', 'https://user:secret@example.org/x', 'ftp://127.0.0.1/x', 'javascript:alert(1)'])
def test_a_service_address_that_is_not_safe_is_refused(team, address):
    with pytest.raises(ValueError):
        Session({'team': team / 'team.ttl', 'people': team / 'people.ttl'}, team / 'cache',
                about={'people': {'ontology': 'team', 'authoring': address}})


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_page_edits_an_item_through_its_owner(team, service, tmp_path):
    s = session(team, service)
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    hosted = host(ReadOnlyViewer({'team': team / 'team.ttl', 'people': team / 'people.ttl'}, team / 'cache-hosted',
                                 about={'people': {'ontology': 'team', 'authoring': service.url}}), 'pw')
    site = tmp_path / 'site'
    main(['publish', str(site), '--source', f'team={team / "team.ttl"}', '--source', f'people={team / "people.ttl"}', '--map', 'people=team'])
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(site))
    handler.log_message = lambda *a: None
    published = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=published.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={s.token}'
        run = subprocess.run(['node', str(HERE / 'browser/items.cjs'), url, service.url,
                              f'http://127.0.0.1:{hosted.server_port}/pronto/viewer/', f'http://127.0.0.1:{published.server_port}/',
                              os.environ.get('PRONTOVIEW_ITEMS_SHOT', '')],
                             capture_output=True, text=True, timeout=480, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        for running in (server, hosted, published):
            running.shutdown(); running.server_close()
    assert seen['errors'] == [], seen['errors']
    assert seen['fields'] == ['Name (required)', 'Born', 'Role', 'Works on', 'Email']
    assert seen['addFields'] == ['Lead', 'Started', 'Title (required)']
    # The planted bad values were blocked beside their fields, announced, and never sent.
    assert seen['blocked']['alert'].startswith('Not sent: the change breaks') and 'name: is required' in seen['blocked']['beside']
    assert seen['blocked']['invalid'] and seen['blocked']['focused'] == 'alert'
    assert 'role: "boss" is not one of "lead", "member"' in seen['outside']
    assert seen['receivedAfterBlocked'] == 0
    # Propose: listed as pending with its approver; what is shown is unchanged.
    assert 'Dana Reyes must approve it' in seen['proposed'] and 'to be approved by Dana Reyes' in seen['pending']
    assert seen['roleAfterPropose'] == 'lead'
    # The page's request is byte for byte the request MCP makes for the same edit.
    # The page changed the data since, so the same edit is made over MCP on the data as the page first read it.
    page_bytes = service.received[0]
    again = tmp_path / 'again'
    again.mkdir()
    (again / 'team.ttl').write_text(ONTOLOGY); (again / 'people.ttl').write_text(DATA)
    service.mode = 'propose'
    result = mcp_server.Tools(session(again, service)).call('edit_item', {'source': 'people', 'iri': ADA, 'values': DEMOTE,
                                                                          'base_revision': editing.revision(again / 'people.ttl'),
                                                                          'note': 'Ada hands the lead to Bea'})
    assert not result['isError'], result
    assert service.received[-1] == page_bytes
    # Refuse: the reason in the service's words, as text; nothing changes.
    assert seen['refused'] == 'Refused by the data\'s owner: <img src=x onerror=alert(1)> is not allowed' and seen['images'] == 0
    # Apply: reopened at the new revision, with the new value shown.
    assert seen['applied'].startswith('Applied by the data\'s owner as revision') and seen['roleAfterApply'] == 'member'
    assert ':role "member"' in (team / 'people.ttl').read_text().split('d:bea')[0]
    assert seen['added'].startswith('Applied') and 'd:zeus' in (team / 'people.ttl').read_text()
    # The hosted build and a published view offer no edit.
    assert seen['hosted'] == {'edit': 0, 'add': 0, 'forms': 0} and seen['published'] == {'edit': 0, 'add': 0, 'forms': 0}


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_an_item_is_edited_from_its_page_in_the_data_reading(team):
    s = Session({'team': team / 'team.ttl', 'people': team / 'people.ttl'}, team / 'cache', edit=True,
                about={'people': {'ontology': 'team', 'open': 'data'}})
    server = make_server(s)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['node', str(HERE / 'browser/dataedit.cjs'), f'http://127.0.0.1:{server.server_port}/?token={s.token}', ADA],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    assert ['Role', 'lead'] in seen['before']['facts'] and ['Role', 'member'] in seen['after']['facts'], seen
    assert seen['after']['reading'] and seen['after']['notice'] and seen['after']['heading'] == seen['before']['heading']
