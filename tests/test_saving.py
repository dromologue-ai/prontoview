"""Signing in and saving in an account a host names (spec 016, change 090)."""
import json
import os
import re
import subprocess

import pytest

from prontoview.cli import main
from prontoview.publish import PublishError, publish
from saving_stand_in import Service
from test_official_site import serve
from test_page import HERE, node_playwright

ROOT = HERE.parent
SOURCE = ['tools=' + str(ROOT / 'builder/kit/example-ontology.ttl')]
GOOD = {'resource': 'https://keeps.example/api/kept', 'label': 'Example', 'client': 'https://site.example/client.json'}


def test_a_host_names_where_people_save_and_the_page_is_sealed_to_it(tmp_path):
    """A-01, A-06: the service is named in sources.json, and the page may speak to it and its host alone."""
    assert main(['publish', str(tmp_path / 'a'), '--source', SOURCE[0], '--save-to', GOOD['resource'], '--save-label', 'Example',
                 '--save-client', GOOD['client'], '--save-ways', 'Google']) == 0
    assert json.loads((tmp_path / 'a/sources.json').read_text())['saving'] == {**GOOD, 'ways': 'Google'}
    page = (tmp_path / 'a/index.html').read_text()
    policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', page).group(1)
    assert "connect-src 'self' https://keeps.example;" in policy and "script-src 'self';" in policy and "default-src 'none'" in policy
    publish(tmp_path / 'b', SOURCE)
    assert 'saving' not in json.loads((tmp_path / 'b/sources.json').read_text()) and 'Content-Security' not in (tmp_path / 'b/index.html').read_text()


@pytest.mark.parametrize('change, words', [({'label': None}, '--save-label'), ({'client': None}, '--save-client'), ({'resource': None}, '--save-to'),
                                           ({'resource': 'http://keeps.example/api'}, 'https'), ({'client': 'javascript:alert(1)'}, 'https'),
                                           ({'resource': 'https://keeps.example;script-src/x'}, 'https'), ({'resource': 'https://a@b.example/x'}, 'https'),
                                           ({'resource': 'https://keeps.example" x="/x'}, 'https'), ({'resource': 'https://keeps.example/x?y'}, 'https')])
def test_a_service_that_cannot_be_trusted_is_refused(tmp_path, change, words):
    """A-01, planted."""
    with pytest.raises(PublishError, match=words):
        publish(tmp_path / 'out', SOURCE, saving={**GOOD, **change})
    assert not (tmp_path / 'out').exists()


@pytest.fixture(scope='module')
def seen(tmp_path_factory):
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    folder = tmp_path_factory.mktemp('saving')
    (folder / 'editor').mkdir()
    server = serve(folder)
    url = f'http://127.0.0.1:{server.server_port}/editor/'
    client = f'http://127.0.0.1:{server.server_port}/client.json'
    service = Service(client, url)
    publish(folder / 'editor', SOURCE, start=True, saving={'resource': service.resource, 'label': 'Stand-in', 'client': client, 'ways': 'Google'})
    run = subprocess.Popen(['node', str(HERE / 'browser/saving.cjs'), url], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, env=dict(os.environ, NODE_PATH=node_playwright()))
    found = None
    try:
        for line in run.stdout:
            told = json.loads(line)
            what = told.get('ask')
            if what is None:
                found = told
                break
            answer = True
            if what == 'saved':
                answer = list(service.saved.values())
            elif what == 'keys':
                answer = len(service.refresh)
            elif what == 'end':
                service.end()
            else:
                setattr(service, what, told['on'])
            run.stdin.write(json.dumps(answer) + '\n'); run.stdin.flush()
        _, errors = run.communicate(timeout=30)
    finally:
        run.kill(); service.stop(); server.shutdown(); server.server_close()
    assert found, errors
    return found, service


def test_nothing_is_asked_of_the_service_before_the_person_signs_in(seen):
    """A-02."""
    found, service = seen
    assert found['before'].startswith('Kept only in this browser') and found['quiet'] == 0
    assert found['elsewhere'] == [service.url] and found['errors'] == []


def test_the_page_says_what_is_stored_and_where(seen):
    """A-07: with saving offered, no words claim that a person's work never leaves the browser."""
    found, _ = seen
    for words in found['stored']:
        assert 'kept in this browser' in words and 'If you sign in and save it, a copy is stored in your' in words, words
        assert 'sent nowhere' not in words and 'Nothing you make is sent' not in words, words


def test_signing_in_is_held_to_the_standard_and_leaves_no_code_behind(seen):
    """A-03: the stand-in checks each part of the request; a refusal, another issuer and a planted answer sign nobody in."""
    found, service = seen
    assert service.wrong == [] and not found['address']
    assert found['declined'] == 'Not signed in: you did not allow it'
    assert found['mixed'][0].startswith('Not signed in') and found['mixed'][1] is None
    assert found['planted'][0].startswith('Not signed in') and not found['planted'][1]


def test_what_is_saved_is_kept_up_to_date_and_opens_elsewhere(seen):
    """A-04, A-05."""
    found, _ = seen
    assert [(o['title'], o['kind'], o['revision']) for o in found['first']] == [('Garden', 'ontology', 1)]
    assert found['second'][0]['revision'] == 2 and 'Bed' in found['second'][0]['text']
    assert found['there'] == ['Garden'] and found['opened']
    assert found['address2'] == 'account'
    assert found['lists'] == {'saved': ['Garden', 'Garden'], 'work': ['Only here']}


def test_a_change_made_elsewhere_is_never_written_over(seen):
    """A-05."""
    found, _ = seen
    assert 'changed somewhere else' in found['conflict']
    assert len(found['held']) == 1 and 'Path' in found['held'][0]['text'] and 'Shed' not in found['held'][0]['text']
    assert len(found['both']) == 2 and any('Shed' in o['text'] for o in found['both']) and any('Path' in o['text'] for o in found['both'])


def test_a_save_that_fails_says_so_and_loses_nothing(seen):
    """A-05."""
    found, _ = seen
    assert 'It is kept in this browser' in found['down'] and 'until you signed out' in found['ended'] and found['resumed']


def test_deleting_and_signing_out_leave_the_drafts_in_the_browser(seen):
    """A-04, A-03."""
    found, _ = seen
    assert found['once'] == 3 and found['deleted'] == {'said': 'Deleted Only here from your account. The copy in this browser is still here',
                                                       'left': 2, 'work': ['Only here']}
    assert found['out'] == {'work': ['Garden', 'Only here'], 'key': None, 'ended': 0}


def test_the_page_can_speak_to_nobody_else(seen):
    """A-06: a request to a third address is refused by the page's own policy."""
    found, _ = seen
    assert found['sealed'] and found['phone'] <= 0
