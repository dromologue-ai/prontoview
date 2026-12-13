"""The local server's controls (design: security): loopback only, a session token, same-origin changes, a strict
content security policy, and edits only to an implementer's records and only through its authoring interface."""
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
    edit = json.dumps({'operation': 'remove-book', 'values': {'id': 'fiction-01'}}).encode()
    for headers in ({'X-ProntoView-Token': session.token, 'Content-Type': 'application/json'},
                    {'X-ProntoView-Token': session.token, 'Content-Type': 'application/json', 'Origin': 'https://attacker.example'},
                    {'Content-Type': 'application/json', 'Origin': base}):
        assert call(base + '/api/edit', headers, edit, 'POST')[0] == 403


def test_a_plain_ontology_is_read_only_and_an_unknown_operation_or_field_is_refused(running, pinned):
    session, base = running
    headers = {'X-ProntoView-Token': session.token, 'Content-Type': 'application/json', 'Origin': base}
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'remove-book', 'values': {'id': 'fiction-01'}}).encode(), 'POST')
    assert status == 400 and 'operation table' in json.loads(body)['error']  # no vocabulary declared, so no operation at all
    session.vocabulary = pinned.example
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'remove-book', 'values': {'id': 'fiction-01'}}).encode(), 'POST')
    assert status == 403 and 'read-only' in json.loads(body)['error']
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'drop-everything'}).encode(), 'POST')
    assert status == 400 and 'operation table' in json.loads(body)['error']
    session.authoring, session.records['example'] = Authoring('http://127.0.0.1:9'), session.paths['example']
    status, _, body = call(base + '/api/edit', headers, json.dumps({'operation': 'remove-book', 'values': {'id': 'x', 'path': '/etc'}}).encode(), 'POST')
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
    url = base + '/api/focus?iri=https%3A%2F%2Fexample.org%2Friverside%23fiction-01'
    with ThreadPoolExecutor(16) as pool:
        statuses = list(pool.map(lambda _: call(url, {'X-ProntoView-Token': session.token})[0], range(200)))
    assert statuses == [200] * 200


def test_a_host_answers_the_web_build_read_only(pinned, tmp_path):
    from prontoview.hosted import ReadOnlyViewer
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    viewer = ReadOnlyViewer({'library': path}, tmp_path / 'cache')
    status, body = viewer.answer('api/search', {'q': 'orchard'})
    assert status == 200 and body['results']
    assert viewer.answer('api/operations', {})[1]['editable'] is False
    assert viewer.answer('api/edit', {})[0] == 404 and viewer.answer('api/record', {})[0] == 404
    assert viewer.answer('api/focus', {'iri': 'https://nowhere.example/x'})[0] == 404


def test_a_form_is_filled_from_the_implementers_inputs_and_saving_them_changes_nothing(reference, tmp_path):
    """The edit forms hold no implementer's field rules: they show the inputs its service gives for a record
    (`GET /v1/records`), and sending those back unchanged leaves the record as it was (change 036)."""
    session = Session({}, tmp_path / 'cache', Authoring(reference.url), {'records:library': reference.root})
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f'http://127.0.0.1:{server.server_port}'
        headers = {'Cookie': 'prontoview=' + session.token, 'X-ProntoView-Token': session.token}
        before = reference.library['books'][0]
        iri = 'https://example.org/riverside#' + before['id']
        status, _, body = call(base + '/api/record?' + urlencode({'source': 'records:library', 'iri': iri}), headers)
        record = json.loads(body)
        assert status == 200 and record['found'] and record['kind'] == 'book' and record['revision'] == reference.revision
        operations = {op['name']: op for op in session.vocabulary.operations}
        assert set(record['classes']) == set(operations['save-book']['classes'])
        save = record['operations']['save-book']
        assert save['values']['summary'] == before['summary']
        edit = json.dumps({'source': 'records:library', 'operation': 'save-book', 'values': save['values'],
                           'repeated': save['repeated'], 'new': save['new'], 'base_revision': record['revision']}).encode()
        status, _, body = call(base + '/api/edit', dict(headers, Origin=base, **{'Content-Type': 'application/json'}), edit, 'POST')
        assert status == 200 and json.loads(body)['accepted'], body
        assert next(b for b in reference.library['books'] if b['id'] == before['id']) == before
        status, _, body = call(base + '/api/record?' + urlencode({'source': 'records:library', 'iri': iri + '-planted'}), headers)
        assert status == 200 and json.loads(body) == {'found': False}
    finally:
        server.shutdown(); server.server_close()


def test_a_records_folder_needs_a_declaration(tmp_path):
    with pytest.raises(ValueError, match='declaration'):
        Session({}, tmp_path / 'cache', None, {'records:x': tmp_path})


def test_an_accepted_edit_is_shown_at_the_new_revision(reference, tmp_path):
    session = Session({}, tmp_path / 'cache', Authoring(reference.url), {'records:library': reference.root})
    before = session.indexes['records:library'].info['digest']
    status, answer = session.operate('records:library', 'remove-book', {'id': 'history-02'}, {}, False, reference.revision)
    assert status == 200 and answer['accepted'] and session.indexes['records:library'].info['digest'] != before
    status, answer = session.operate('records:library', 'remove-book', {'id': 'history-02'}, {}, False, reference.revision)
    assert status == 400 and answer['refusal'] == 'Unknown book: history-02'
