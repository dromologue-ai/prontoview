"""The local server's controls (design: security): loopback only, a session token, same-origin changes, a strict
content security policy, and edits only to Pronto sources and only through the authoring interface."""
import json
import threading
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pytest

from prontoview.server import Authoring, Session, make_server


@pytest.fixture
def running(pinned, tmp_path):
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    session = Session({'example': path}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield session, f'http://127.0.0.1:{server.server_port}'
    server.shutdown(); server.server_close()


def call(url, headers=None, data=None, method=None):
    try:
        with urlopen(Request(url, headers=headers or {}, data=data, method=method)) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def test_the_api_needs_the_session_token(running):
    session, base = running
    assert call(base + '/api/session')[0] == 403
    assert call(base + '/api/session', {'X-ProntoView-Token': 'wrong'})[0] == 403
    status, headers, body = call(base + '/api/session', {'X-ProntoView-Token': session.token})
    assert status == 200 and json.loads(body)['contract']['version'] == session.contract.version
    import http.client
    host, port = base.removeprefix('http://').split(':')
    connection = http.client.HTTPConnection(host, int(port))
    connection.request('GET', '/?token=' + session.token)
    answer = connection.getresponse()
    assert answer.status == 303 and 'HttpOnly; SameSite=Strict' in answer.getheader('Set-Cookie')
    cookie = answer.getheader('Set-Cookie').split(';')[0]
    assert call(base + '/', {'Cookie': cookie})[0] in (200, 404)  # 404 until the client is built into static/
    assert call(base + '/')[0] == 403
    assert call(base + '/?token=wrong')[0] == 403


def test_every_answer_carries_a_strict_content_security_policy(running):
    session, base = running
    _, headers, _ = call(base + '/api/overview', {'X-ProntoView-Token': session.token})
    policy = headers['Content-Security-Policy']
    assert "script-src 'self'" in policy and "default-src 'none'" in policy and 'unsafe-inline' not in policy
    assert headers['X-Content-Type-Options'] == 'nosniff'


def test_a_foreign_host_or_origin_is_refused(running):
    session, base = running
    assert call(base + '/api/session', {'X-ProntoView-Token': session.token, 'Host': 'attacker.example'})[0] == 403
    edit = json.dumps({'operation': 'remove-practice', 'values': {'id': 'data-01'}}).encode()
    for headers in ({'X-ProntoView-Token': session.token, 'Content-Type': 'application/json'},
                    {'X-ProntoView-Token': session.token, 'Content-Type': 'application/json', 'Origin': 'https://attacker.example'},
                    {'Content-Type': 'application/json', 'Origin': base}):
        assert call(base + '/api/edit', headers, edit, 'POST')[0] == 403


def test_a_plain_ontology_is_read_only_and_an_unknown_operation_or_field_is_refused(running):
    session, base = running
    headers = {'X-ProntoView-Token': session.token, 'Content-Type': 'application/json', 'Origin': base}
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'remove-practice', 'values': {'id': 'data-01'}}).encode(), 'POST')
    assert status == 403 and 'read-only' in json.loads(body)['error']
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'drop-everything'}).encode(), 'POST')
    assert status == 400 and 'operation table' in json.loads(body)['error']
    session.authoring, session.pronto['example'] = Authoring('http://127.0.0.1:9'), session.paths['example']
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'remove-practice', 'values': {'id': 'x', 'path': '/etc'}}).encode(), 'POST')
    assert status == 400 and 'path' in json.loads(body)['error']


def test_static_files_stay_inside_the_static_folder(running):
    session, base = running
    assert call(base + '/static/../server.py')[0] == 404
    assert call(base + '/static/%2e%2e/server.py')[0] == 404


def test_an_authoring_service_off_this_machine_must_use_https():
    with pytest.raises(ValueError):
        Authoring('http://authoring.example')
    with pytest.raises(ValueError):
        Authoring('https://user:secret@authoring.example')
    Authoring('https://authoring.example')


def test_many_requests_at_once_are_answered(running):
    from concurrent.futures import ThreadPoolExecutor
    session, base = running
    url = base + '/api/focus?iri=https%3A%2F%2Fdromologue.ai%2Fns%2Fexamples%2Fcatalogue%23data-01'
    with ThreadPoolExecutor(16) as pool:
        statuses = list(pool.map(lambda _: call(url, {'X-ProntoView-Token': session.token})[0], range(200)))
    assert statuses == [200] * 200


def test_a_host_answers_the_web_build_read_only(pinned, tmp_path):
    from prontoview.hosted import ReadOnlyViewer
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    viewer = ReadOnlyViewer({'library': path}, tmp_path / 'cache')
    status, body = viewer.answer('api/search', {'q': 'delivery'})
    assert status == 200 and body['results']
    assert viewer.answer('api/operations', {})[1]['editable'] is False
    assert viewer.answer('api/edit', {})[0] == 404 and viewer.answer('api/record', {})[0] == 404
    assert viewer.answer('api/focus', {'iri': 'https://nowhere.example/x'})[0] == 404


@pytest.mark.pronto
def test_a_form_is_filled_from_prontos_inputs_and_saving_them_changes_nothing(pinned, tmp_path):
    """The edit forms hold no Pronto field rules: they show the inputs Pronto gives for a record (contract 1.2.0,
    V2-10), and sending those back unchanged leaves the record as it was."""
    from conftest import PRONTO, pronto_available
    from prontoview.conformance import _ProntoService
    import os
    if not pronto_available():
        pytest.skip('needs a Pronto checkout (PRONTO_CHECKOUT)')
    service = _ProntoService(PRONTO, pinned.files['kit/fixtures/example.json'], tmp_path)
    server = None
    try:
        os.environ['PRONTOVIEW_TEST_TOKEN'] = service.token
        session = Session({}, tmp_path / 'cache', Authoring(service.url, 'PRONTOVIEW_TEST_TOKEN'), {'pronto:fixture': service.root}, contract=pinned)
        server = make_server(session)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}'
        headers = {'Cookie': 'prontoview=' + session.token, 'X-ProntoView-Token': session.token}
        before = service.catalogue()
        practice = before['document']['practices'][0]
        iri = before['document']['base_iri'] + practice['id']
        status, _, body = call(base + '/api/record?' + urlencode({'source': 'pronto:fixture', 'iri': iri}), headers)
        record = json.loads(body)
        assert status == 200 and record['found'] and record['kind'] == 'practice' and record['revision'] == before['revision']
        operations = {op['name']: op for op in pinned.operations}
        assert set(record['classes']) == set(operations['save-practice']['classes'])
        save = record['operations']['save-practice']
        assert save['values']['statement'] == practice['statement']
        edit = json.dumps({'source': 'pronto:fixture', 'operation': 'save-practice', 'values': save['values'],
                           'repeated': save['repeated'], 'new': save['new'], 'base_revision': record['revision']}).encode()
        status, _, body = call(base + '/api/edit', dict(headers, Origin=base, **{'Content-Type': 'application/json'}), edit, 'POST')
        assert status == 200 and json.loads(body)['accepted'], body
        after = service.catalogue()['document']
        assert next(p for p in after['practices'] if p['id'] == practice['id']) == practice
        status, _, body = call(base + '/api/record?' + urlencode({'source': 'pronto:fixture', 'iri': iri + '-planted'}), headers)
        assert status == 200 and json.loads(body) == {'found': False}
    finally:
        if server is not None:
            server.shutdown(); server.server_close()
        service.stop()
