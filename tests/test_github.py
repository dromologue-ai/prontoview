"""Proposing a change to an ontology's owner through GitHub (spec 014, change 083), against a stand-in for GitHub."""
import json
import os
from pathlib import Path
import subprocess
import threading
import time

import pyoxigraph as ox
import pytest

from github_stand_in import TOKEN, StandIn
from prontoview import editing, github
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session, make_server
from test_page import node_playwright
from test_server import call

HERE = Path(__file__).resolve().parent
EX = 'https://example.org/harbour#'
RDFS_LABEL = editing.RDFS_LABEL
TEXT = f'''# The harbour ontology, kept by its owner.
@prefix : <{EX}> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .

<https://example.org/harbour> a owl:Ontology ; rdfs:label "Harbour"@en .

:Vessel a owl:Class ;   # anything that floats
    rdfs:label "Vessel"@en .
:Tanker a owl:Class ;
    rdfs:subClassOf :Vessel ;
    rdfs:label "Tanker"@en .
'''
PATH, RULES, SHIPS = 'ontology/harbour.ttl', 'ontology/shapes.ttl', 'ontology/examples/ships.ttl'
SOURCE = 'harbour/ontology/' + PATH


@pytest.fixture
def hub():
    stand_in = StandIn({PATH: TEXT.encode(), 'README.md': b'# Harbour', 'data/ships.nt': b''})
    yield stand_in
    stand_in.stop()


def client(hub, token=TOKEN, **more):
    return github.GitHub('Iv1.public', api=hub.url, web=hub.url, token=token, sleep=lambda _: None, **more)


@pytest.fixture
def session(hub, pinned, tmp_path):
    return Session({}, tmp_path / 'cache', contract=pinned, github=client(hub))


def label(session, name, words, source=SOURCE):
    add = [{'subject': {'iri': EX + name}, 'predicate': {'iri': RDFS_LABEL}, 'object': {'value': words, 'language': 'en'}}]
    return session.change(source, session.changes(source)['revision'], add, [], 'A label')


def open_it(session, **more):
    return session.github_do('open', {'repository': 'harbour/ontology', 'path': PATH, **more})


def submit(session, title='Say what a vessel is also called', words='', path=PATH, **more):
    return session.github_do('submit', {'source': 'harbour/ontology/' + path, 'title': title, 'words': words, **more})


def preview(session, path=PATH, **more):
    return session.github_read('preview', {'source': 'harbour/ontology/' + path, **more})


def test_signing_in_shows_a_code_and_keeps_the_token_in_memory_only(hub, pinned, tmp_path, monkeypatch):
    """G-01, G-02: the device flow, with no secret; the token is in no answer, no file and no log line."""
    session = Session({}, tmp_path / 'cache', contract=pinned, github=client(hub, token=''))
    assert hub.log == []                                    # nothing calls GitHub until the person asks
    assert session.github_read('status', {}) == {'login': None, 'can_sign_in': True, 'copies': []}
    with pytest.raises(github.GitHubError, match='Sign in with GitHub first'):
        session.github_read('repositories', {})
    told = session.github_do('sign-in', {})
    assert told == {'code': 'WDJB-MJHT', 'address': hub.url + '/login/device', 'interval': 1}
    assert session.github_do('check', {}) == {'waiting': True, 'interval': 1}
    assert len(hub.log) == 1                                # asked again too soon, so GitHub is not asked at all
    time.sleep(1.05)
    assert session.github_do('check', {})['waiting']        # GitHub says the person has not finished
    time.sleep(1.05)
    assert session.github_do('check', {}) == {'login': 'mika', 'can_sign_in': True}
    asked = hub.log[0][2]
    assert asked == {'client_id': 'Iv1.public', 'scope': 'public_repo'} and 'client_secret' not in json.dumps([b for _, _, b, _ in hub.log])
    open_it(session)
    assert TOKEN not in json.dumps([session.describe(), session.github_read('status', {}), told])
    assert not [p for p in tmp_path.rglob('*') if p.is_file() and TOKEN.encode() in p.read_bytes()]
    session.github_do('sign-out', {})
    with pytest.raises(github.GitHubError, match='Sign in'):
        session.github_read('repositories', {})


@pytest.mark.parametrize('answer, words', [
    ({'error': 'access_denied'}, 'refused on GitHub'), ({'error': 'expired_token'}, 'expired'),
    ({'error': 'device_flow_disabled', 'error_description': 'Device flow is off'}, 'Device flow is off'), ({}, 'no reason given')])
def test_a_sign_in_that_fails_says_why_and_leaves_nobody_signed_in(hub, answer, words):
    hub.device = [answer]
    mine = client(hub, token='')
    mine.start()
    mine._device['next'] = 0
    with pytest.raises(github.GitHubError, match=words):
        mine.check()
    assert mine.status()['login'] is None
    with pytest.raises(github.GitHubError, match='No sign-in'):
        mine.check()


def test_slow_down_is_obeyed_and_private_repositories_are_asked_for_only_when_chosen(hub):
    hub.device = [{'error': 'slow_down', 'interval': 9}]
    mine = client(hub, token='')
    mine.start(private=True)
    assert hub.log[0][2]['scope'] == 'repo'
    mine._device['next'] = 0
    assert mine.check() == {'waiting': True, 'interval': 9}


def test_without_a_client_id_or_with_a_false_page_there_is_no_sign_in(hub, monkeypatch):
    monkeypatch.delenv(github.CLIENT_ENV, raising=False)
    monkeypatch.setattr(github, 'CLIENT_ID', '')
    with pytest.raises(github.GitHubError, match='no GitHub client ID'):
        github.GitHub(api=hub.url, web=hub.url, token='').start()
    # Planted: an answer naming a sign-in page that is not GitHub's is not shown to the person.
    with pytest.raises(github.GitHubError, match='not its own'):
        elsewhere = client(hub, token='')
        monkeypatch.setattr(elsewhere, '_ask', lambda *_: {'device_code': 'x', 'user_code': 'y', 'verification_uri': 'https://github.example/login'})
        elsewhere.start()


def test_a_token_from_the_environment_signs_in_and_one_no_longer_good_is_forgotten(hub, monkeypatch):
    monkeypatch.setenv(github.TOKEN_ENV, TOKEN)
    assert github.GitHub(api=hub.url, web=hub.url).status()['login'] == 'mika'
    stale = client(hub, token='gho_old')
    assert stale.status()['login'] is None and stale._token == ''


@pytest.mark.parametrize('given, name', [('harbour/ontology', 'harbour/ontology'), (' https://github.com/harbour/ontology/tree/main/x ', 'harbour/ontology'),
                                         ('github.com/harbour/ontology.git', 'harbour/ontology')])
def test_a_repository_is_named_or_pasted(given, name):
    assert github.repository_name(given) == name


@pytest.mark.parametrize('given', ['', 'harbour', '../../user', 'harbour/..', 'https://example.org/harbour/ontology', 'a b/c', 'harbour/onto?x=1&y'])
def test_a_name_that_is_no_repository_is_refused(given):
    if given.endswith('&y'):
        assert github.repository_name(given) == 'harbour/onto'      # what follows a question mark is never sent on
        return
    with pytest.raises(github.GitHubError):
        github.repository_name(given)


def test_the_files_offered_are_the_ones_that_can_be_edited(session, hub):
    """G-03."""
    assert [r['name'] for r in session.github_read('repositories', {})['repositories']] == ['harbour/ontology']
    told = session.github_read('files', {'repository': 'https://github.com/harbour/ontology'})
    assert told['branch'] == 'main' and [f['path'] for f in told['files']] == [PATH, 'data/ships.nt']
    for bad in ('README.md', '/etc/x.ttl', '../x.ttl'):
        with pytest.raises(github.GitHubError, match='Choose a Turtle'):
            session.github_do('open', {'repository': 'harbour/ontology', 'path': bad})
    with pytest.raises(github.GitHubError, match='404'):
        session.github_do('open', {'repository': 'harbour/ontology', 'path': 'missing.ttl'})


def test_a_change_goes_to_the_owner_from_a_fork_and_shows_only_what_changed(session, hub):
    """G-04 to G-07: the person cannot write to the repository, so the change comes from their fork, and the owner's
    branches are never written to."""
    before = dict(hub.repos['harbour/ontology']['branches'])
    assert open_it(session) == {'source': SOURCE, 'resumed': False}
    label(session, 'Vessel', 'Craft')
    shown = session.github_read('preview', {'source': SOURCE})
    [only] = shown['files']
    assert shown['direct'] is False and only['path'] == PATH and only['chosen']
    assert (only['added'], only['removed'], only['moved'], only['whole']) == (1, 0, False, False)
    changed = [x for x in only['diff'].splitlines()[2:] if x[0] in '+-']
    assert changed == ['-    rdfs:label "Vessel"@en .', '+    rdfs:label "Vessel"@en ;', '+    rdfs:label "Craft"@en .']
    assert hub.writes() == []                               # looking sends nothing
    told = submit(session, words='Sailors say craft.')
    assert told == {'number': 1, 'address': hub.url + '/harbour/ontology/pull/1', 'new': True, 'files': [PATH]}
    pull = hub.pulls[0]
    branch = pull['head'].removeprefix('mika:')
    assert pull['base'] == 'main' and branch.startswith('prontoview/say-what-a-vessel-is-also-called-')
    assert pull['body'].startswith('Sailors say craft.\n\nChanges `ontology/harbour.ttl`: 1 statement added, 0 statements removed.')
    sent = hub.file('mika/ontology', branch, PATH).decode()
    assert sent == TEXT.replace('rdfs:label "Vessel"@en .', 'rdfs:label "Vessel"@en ;\n    rdfs:label "Craft"@en .')
    assert hub.repos['harbour/ontology']['branches'] == before
    assert session.describe()['sources'][0]['github']['proposal'] == {'number': 1, 'address': told['address']}


def test_a_person_who_may_write_gets_a_branch_and_never_the_owners_branch(session, hub):
    hub.push = True
    before = hub.repos['harbour/ontology']['branches']['main']
    open_it(session)
    label(session, 'Vessel', 'Craft')
    assert session.github_read('preview', {'source': SOURCE})['direct']
    submit(session)
    assert list(hub.repos) == ['harbour/ontology'] and hub.pulls[0]['head'].startswith('harbour:prontoview/')
    assert hub.repos['harbour/ontology']['branches']['main'] == before


def test_more_edits_join_the_open_pull_request_and_a_merged_one_is_finished(session, hub):
    """G-08."""
    open_it(session)
    label(session, 'Vessel', 'Craft')
    submit(session)
    with pytest.raises(github.GitHubError, match='Nothing has changed since'):
        submit(session)
    label(session, 'Tanker', 'Oil ship')
    assert submit(session, 'And tankers') == {'number': 1, 'address': hub.pulls[0]['html_url'], 'new': False, 'files': [PATH]}
    assert len(hub.pulls) == 1 and b'Oil ship' in hub.file('mika/ontology', hub.pulls[0]['head'].removeprefix('mika:'), PATH)
    # The owner takes it: opening the file again starts from what the owner now has.
    hub.repos['harbour/ontology']['branches']['main'] = hub.commit({PATH: hub.file('mika/ontology', hub.pulls[0]['head'].removeprefix('mika:'), PATH)})
    hub.pulls[0].update(state='closed', merged=True)
    assert open_it(session)['resumed'] is False
    copy = session.describe()['sources'][0]['github']
    assert not copy['changed'] and copy['proposal'] is None
    # A pull request that was closed is not added to: the next submission is a new one.
    label(session, 'Vessel', 'Hull')
    submit(session)
    hub.pulls[1]['state'] = 'closed'
    label(session, 'Vessel', 'Boat')
    assert submit(session)['number'] == 3


def test_edits_outlive_a_restart_and_can_be_thrown_away(session, hub, pinned, tmp_path):
    """G-04."""
    open_it(session)
    label(session, 'Vessel', 'Craft')
    again = Session({}, tmp_path / 'cache', contract=pinned, github=client(hub))
    assert again.github_read('status', {})['copies'] == [{'repository': 'harbour/ontology', 'branch': 'main', 'path': PATH, 'proposal': None}]
    assert open_it(again)['resumed'] is True
    assert 'Craft' in Path(again.paths[SOURCE]).read_text()
    again.github_do('discard', {'source': SOURCE})
    assert Path(again.paths[SOURCE]).read_text() == TEXT and again.changes(SOURCE)['changes'] == []
    with pytest.raises(github.GitHubError, match='no change to submit'):
        submit(again)
    assert hub.writes() == []


def test_the_owners_newer_file_is_said_and_the_change_starts_from_the_one_read(session, hub):
    open_it(session)
    read_at = hub.repos['harbour/ontology']['branches']['main']
    label(session, 'Vessel', 'Craft')
    hub.repos['harbour/ontology']['branches']['main'] = hub.commit({PATH: TEXT.replace('Tanker"', 'Tank ship"').encode()})
    assert preview(session)['files'][0]['moved'] is True
    submit(session)
    made = next(b for m, p, b, _ in hub.log if m == 'POST' and p.endswith('/git/refs'))
    assert made['sha'] == read_at


def test_a_refusal_is_shown_in_githubs_words_and_leaves_no_empty_branch(session, hub):
    """G-07: planted refusals at each step."""
    open_it(session)
    label(session, 'Vessel', 'Craft')
    with pytest.raises(github.GitHubError, match='title'):
        submit(session, title='  ')
    hub.archived = True
    with pytest.raises(github.GitHubError, match='archived'):
        submit(session)
    hub.archived = False
    for step in ('blobs', 'trees', 'commits'):
        hub.refuse_write = (step,)
        with pytest.raises(github.GitHubError, match='Validation Failed. planted'):
            submit(session)
        assert list(hub.repos['mika/ontology']['branches']) == ['main']
    hub.refuse_write, hub.refuse_pull = (), 'the organization has enabled OAuth App access restrictions'
    with pytest.raises(github.GitHubError, match='access restrictions.*you can open the pull request') as caught:
        submit(session)
    assert caught.value.link.startswith(hub.url + '/harbour/ontology/compare/main...mika:prontoview/')
    assert hub.pulls == [] and session.describe()['sources'][0]['github']['proposal'] is None


def three(session, hub):
    """The ontology, its rules and its example records, each in a file of its own, opened and changed."""
    main = hub.repos['harbour/ontology']['branches']
    main['main'] = hub.commit({**hub.commits[main['main']], RULES: TEXT.replace('Harbour', 'Rules').encode(), SHIPS: TEXT.replace('Harbour', 'Ships').encode()})
    for path, words in ((PATH, 'Craft'), (RULES, 'Rule'), (SHIPS, 'Ship')):
        open_it(session, path=path)
        label(session, 'Vessel', words, 'harbour/ontology/' + path)


def test_every_changed_file_goes_in_one_pull_request_as_one_commit(session, hub):
    """G-10: whichever file the person submits from, and also one kept from an earlier day and not open now."""
    three(session, hub)
    before = dict(hub.repos['harbour/ontology']['branches'])
    shown = preview(session, RULES)
    assert [(f['path'], f['chosen'], f['added']) for f in shown['files']] == [(RULES, True, 1), (SHIPS, True, 1), (PATH, True, 1)]
    assert hub.writes() == []
    told = submit(session, path=RULES, files={f['path']: f['blob'] for f in shown['files']})
    assert told['number'] == 1 and sorted(told['files']) == sorted([PATH, RULES, SHIPS]) and len(hub.pulls) == 1
    branch = hub.pulls[0]['head'].removeprefix('mika:')
    for path, words in ((PATH, b'Craft'), (RULES, b'Rule'), (SHIPS, b'Ship')):
        assert words in hub.file('mika/ontology', branch, path)
    assert hub.file('mika/ontology', branch, 'README.md') == b'# Harbour'
    assert hub.parents[hub.repos['mika/ontology']['branches'][branch]] == before['main']      # one commit, on the one read
    assert hub.repos['harbour/ontology']['branches'] == before
    assert 'Changes 3 files:' in hub.pulls[0]['body'] and all(f'- `{p}`: 1 statement added' in hub.pulls[0]['body'] for p in (PATH, RULES, SHIPS))
    assert [s['github']['proposal']['number'] for s in session.describe()['sources']] == [1, 1, 1]
    # One of them is changed again: only that one is in the next commit.
    label(session, 'Tanker', 'Oil ship', 'harbour/ontology/' + SHIPS)
    assert [(f['path'], f['sent']) for f in preview(session, SHIPS)['files']] == [(SHIPS, False), (PATH, True), (RULES, True)]
    assert submit(session, path=SHIPS) == {'number': 1, 'address': hub.pulls[0]['html_url'], 'new': False, 'files': [SHIPS]}
    assert b'Craft' in hub.file('mika/ontology', branch, PATH) and b'Oil ship' in hub.file('mika/ontology', branch, SHIPS)


def test_a_file_left_out_stays_and_joins_the_open_pull_request_or_starts_another(session, hub):
    """G-10."""
    three(session, hub)
    shown = {f['path']: f['blob'] for f in preview(session)['files']}
    with pytest.raises(github.GitHubError, match='at least one'):
        submit(session, files={})
    with pytest.raises(github.GitHubError, match='changed since you looked'):
        submit(session, files={PATH: shown[RULES]})                         # planted: not the version that was shown
    with pytest.raises(github.GitHubError, match='changed since you looked'):
        submit(session, files={'README.md': shown[PATH]})
    assert hub.writes() == []
    submit(session, files={PATH: shown[PATH]})
    branch = hub.pulls[0]['head'].removeprefix('mika:')
    assert b'"Rule"' not in hub.file('mika/ontology', branch, RULES)
    told = preview(session, RULES)
    assert told['proposal']['number'] == 1 and told['can_be_apart']
    assert submit(session, path=RULES, files={RULES: shown[RULES]})['number'] == 1 and b'"Rule"' in hub.file('mika/ontology', branch, RULES)
    told = preview(session, SHIPS, apart='yes')
    assert told['proposal'] is None and [f['path'] for f in told['files']] == [SHIPS] and [e['path'] for e in told['elsewhere']] == [PATH, RULES]
    assert submit(session, path=SHIPS, apart=True) == {'number': 2, 'address': hub.pulls[1]['html_url'], 'new': True, 'files': [SHIPS]}


def test_files_of_other_places_and_finished_changes_are_not_sent_along(session, hub):
    """G-10: planted changes that must stay behind: another repository, another branch, one taken and one declined."""
    three(session, hub)
    hub.add('harbour/other', {PATH: TEXT.encode()})
    hub.repos['harbour/ontology']['branches']['next'] = hub.repos['harbour/ontology']['branches']['main']
    for more in ({'repository': 'harbour/other'}, {'branch': 'next'}):
        label(session, 'Vessel', 'Elsewhere', open_it(session, **more)['source'])
    blobs = {f['path']: f['blob'] for f in preview(session)['files']}
    assert set(blobs) == {PATH, RULES, SHIPS}
    submit(session, files={PATH: blobs[PATH]})
    submit(session, path=RULES, files={RULES: blobs[RULES]}, apart=True)
    hub.pulls[0].update(state='closed', merged=True)
    hub.pulls[1].update(state='closed')
    assert [(f['path'], f['chosen']) for f in preview(session, SHIPS)['files']] == [(SHIPS, True), (RULES, False)]
    assert submit(session, path=SHIPS)['files'] == [SHIPS]


def test_files_read_at_different_times_start_from_a_version_that_fits_them_all(session, hub):
    """G-10: the owner's own edits are never undone by a file read before them."""
    three(session, hub)
    main = hub.repos['harbour/ontology']['branches']
    first = main['main']
    session.github_do('discard', {'source': 'harbour/ontology/' + RULES})
    newer = hub.commits[first][RULES].replace(b'"Tanker"', b'"Tank ship"')
    main['main'] = later = hub.commit({**hub.commits[first], RULES: newer})
    open_it(session, path=RULES)
    label(session, 'Vessel', 'Rule', 'harbour/ontology/' + RULES)
    submit(session)
    branch = hub.pulls[0]['head'].removeprefix('mika:')
    assert hub.parents[hub.repos['mika/ontology']['branches'][branch]] == later
    assert b'Tank ship' in hub.file('mika/ontology', branch, RULES)
    # Both changed between the two readings: no one version fits, so it is refused and each can still go alone.
    hub.pulls[0].update(state='closed')
    about = github.WorkingCopies._about(Path(session.paths[SOURCE]).parent)
    odd = hub.commit({**hub.commits[first], RULES: newer, PATH: b''})
    github.WorkingCopies._keep(Path(session.paths['harbour/ontology/' + RULES]).parent,
                               {**github.WorkingCopies._about(Path(session.paths['harbour/ontology/' + RULES]).parent), 'commit': odd})
    assert about['commit'] == first
    blobs = {f['path']: f['blob'] for f in preview(session)['files']}
    writes = len(hub.writes())
    with pytest.raises(github.GitHubError, match='one at a time'):
        submit(session, files={p: blobs[p] for p in (PATH, RULES)})
    assert len([w for w in hub.writes()[writes:] if not w[1].endswith('/forks')]) == 0
    assert submit(session, files={PATH: blobs[PATH]})['number'] == 2


def test_somebody_elses_commit_on_the_pull_request_is_never_undone(session, hub):
    """G-08, G-10: a planted commit by the owner on the person's branch, on the file and beside it."""
    open_it(session)
    label(session, 'Vessel', 'Craft')
    submit(session)
    branch = hub.pulls[0]['head'].removeprefix('mika:')
    branches = hub.repos['mika/ontology']['branches']
    branches[branch] = hub.commit({**hub.commits[branches[branch]], 'README.md': b'The owner was here'})
    label(session, 'Tanker', 'Oil ship')
    submit(session)
    assert hub.file('mika/ontology', branch, 'README.md') == b'The owner was here'
    branches[branch] = hub.commit({**hub.commits[branches[branch]], PATH: b'# The owner was here'})
    label(session, 'Tanker', 'Tank ship')
    with pytest.raises(github.GitHubError, match='undo somebody else'):
        submit(session)
    assert hub.file('mika/ontology', branch, PATH) == b'# The owner was here'


def test_a_file_that_cannot_be_sent_holds_up_no_other_and_a_mode_is_kept(session, hub, monkeypatch):
    """G-10."""
    three(session, hub)
    hub.modes['harbour.ttl'] = '100755'
    real = github.patch.between

    def planted(original, edited, *more):
        if Path(edited).name == 'shapes.ttl':
            raise editing.EditError('Planted trouble')
        return real(original, edited, *more)
    monkeypatch.setattr(github.patch, 'between', planted)
    assert preview(session)['stuck'] == [{'path': RULES, 'why': 'Planted trouble'}]
    assert submit(session)['files'] == [PATH, SHIPS]
    tree = next(b for m, p, b, _ in hub.log if m == 'POST' and p.endswith('/git/trees'))['tree']
    assert {e['path']: e['mode'] for e in tree} == {PATH: '100755', SHIPS: '100644'}


def test_a_redirect_never_carries_the_token_elsewhere():
    follow = github._SameHost('https://api.github.com')
    from urllib.request import Request
    get = Request('https://api.github.com/repos/a/b', headers={'Authorization': 'Bearer x'})
    assert follow.redirect_request(get, None, 301, '', {}, 'https://api.github.com/repositories/1').full_url.endswith('/1')
    for request, target in ((get, 'https://api.github.com.example.org/x'), (get, 'http://api.github.com/x'),
                            (Request('https://api.github.com/x', method='PUT'), 'https://api.github.com/y')):
        with pytest.raises(Exception, match='does not follow'):
            follow.redirect_request(request, None, 307, '', {}, target)


def test_a_read_only_view_has_no_github_and_a_change_needs_the_pages_token(hub, pinned, tmp_path):
    """G-09: a hosted view offers none of this, and the local server takes it only from its own page."""
    path = tmp_path / 'x.ttl'
    path.write_text(TEXT)
    closed = Session({'x': path}, tmp_path / 'cache', contract=pinned, read_only=True, github=client(hub))
    assert closed.describe()['github'] is False
    for what in ('status', 'files'):
        with pytest.raises(PermissionError):
            closed.github_read(what, {})
    with pytest.raises(PermissionError):
        closed.github_do('sign-in', {})
    viewer = ReadOnlyViewer({'x': path}, tmp_path / 'cache2')
    assert viewer.answer('api/github/status', {})[0] == 404
    session = Session({'x': path}, tmp_path / 'cache3', contract=pinned, github=client(hub))
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f'http://127.0.0.1:{server.server_port}'
        good = {'X-ProntoView-Token': session.token, 'Content-Type': 'application/json', 'Origin': base}
        send = lambda headers, what='sign-out': call(f'{base}/api/github/{what}', headers, b'{"source": "x"}', 'POST')[0]  # noqa: E731
        assert send({**good, 'Origin': 'https://example.org'}) == 403 and send({**good, 'X-ProntoView-Token': 'no'}) == 403
        assert call(base + '/api/github/status')[0] == 403
        assert send(good, 'merge') == 404 and send(good, 'submit') == 400       # x was not opened from GitHub
        assert hub.log == [] and send(good) == 200
    finally:
        server.shutdown(); server.server_close()


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_person_signs_in_edits_and_submits_in_the_page(hub, pinned, tmp_path):
    """G-01 to G-08 and G-10 in a real browser, by keyboard where a person would type."""
    hub.add('harbour/ontology', {PATH: TEXT.encode(), RULES: TEXT.replace('Harbour', 'Rules').encode(), 'README.md': b'# Harbour'})
    session = Session({}, tmp_path / 'cache', contract=pinned, github=client(hub, token=''))
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['node', str(HERE / 'browser/github.cjs'), f'http://127.0.0.1:{server.server_port}', session.token,
                              os.environ.get('PRONTOVIEW_GITHUB_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['errors'] == []
    assert seen['code'] == 'WDJB-MJHT' and seen['signInLink'] == hub.url + '/login/device'
    assert seen['signedIn'] == 'Signed in as mika.'
    assert seen['files'] == seen['filesAgain'] == [PATH, RULES]
    assert seen['waiting'] == 'Change to submit'   # said on the bar, where the strip is now behind it (change 093)
    assert seen['before'] == 'No change yet.' and seen['focusAfterReview'] == 'Submit your change'
    assert len(seen['diffs']) == 2 and all('+    rdfs:label "Craft"@en .' in diff for diff in seen['diffs'])
    assert seen['parts'] == [RULES, PATH] and seen['ticked'] == [True, True]
    assert 'one change to 2 files' in seen['done'] and all(p in hub.pulls[0]['body'] for p in (PATH, RULES))
    assert seen['link'] == hub.url + '/harbour/ontology/pull/1' and 'Pull request 1' in seen['done']
    assert seen['said'].startswith('Submitted') and seen['overflow'] is False
    assert len(hub.pulls) == 1 and hub.pulls[0]['title'] == 'A second name'
    assert all(url.startswith('http://127.0.0.1') and '/api.github.com' not in url for url in seen['requests'])
    assert TOKEN not in json.dumps(seen)
