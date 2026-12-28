"""Changing an ontology kept in a GitHub repository, and proposing the change to its owner as a pull request.

A person signs in, picks a repository and the Turtle or N-Triples files in it to change, edits a copy of each with every
form ProntoView has, and submits the change. All the files changed go to the owner in one pull request, from a branch of the
repository when the person may write to it and otherwise from their own copy of it (a fork). Nothing is ever written
to a branch the owner already has, and only the owner decides whether the change is taken.

Signing in uses GitHub's device flow: ProntoView shows a short code, the person types it into GitHub's own page, and
GitHub gives this server a token. That flow needs ProntoView's public client ID and no secret. The token is held in
this process's memory alone: it is never written to disk, never sent to the page, and gone when ProntoView stops. A
token given in the environment (PRONTOVIEW_GITHUB_TOKEN) is used instead when there is one.
"""
from __future__ import annotations

import base64
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import editing, patch

# ProntoView's public client ID, from its registration as an OAuth app with GitHub. It is not a secret: it names the
# application on GitHub's sign-in page and gives no access by itself.
CLIENT_ID = 'Ov23lixpqGc8Rp9I3j1P'
CLIENT_ENV, TOKEN_ENV = 'PRONTOVIEW_GITHUB_CLIENT', 'PRONTOVIEW_GITHUB_TOKEN'
API, WEB = 'https://api.github.com', 'https://github.com'
MAX_FILE = 20 * 1024 * 1024
MAX_ANSWER = 32 * 1024 * 1024
MAX_DIFF_LINES = 400
FORK_TRIES, FORK_WAIT = 20, 1.5
REPOSITORY = re.compile(r'^[A-Za-z0-9](?:[A-Za-z0-9-]{0,99})/(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}$')


class GitHubError(editing.EditError):
    """Something GitHub, or ProntoView on its behalf, refused, in plain words."""

    def __init__(self, words: str, status: int = 0, link: str | None = None):
        super().__init__(words)
        self.status, self.link = status, link


class _SameHost(HTTPRedirectHandler):
    """A renamed repository answers with a redirect. A read follows it within the API; the token goes nowhere else."""

    def __init__(self, api: str):
        self.api = api

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if req.get_method() != 'GET' or not newurl.startswith(self.api + '/'):
            raise URLError('GitHub redirected the request somewhere ProntoView does not follow')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def repository_name(given: str) -> str:
    """`owner/name` from what a person types: that, or the repository's address on GitHub."""
    text = str(given or '').strip()
    text = re.sub(r'^(?:https?://)?(?:www\.)?github\.com/', '', text, flags=re.I)
    name = '/'.join(text.split('?')[0].split('#')[0].strip('/').split('/')[:2])
    name = name[:-4] if name.endswith('.git') else name
    if not REPOSITORY.match(name):
        raise GitHubError('Name the repository as owner/name, or paste its address on GitHub')
    return name


def blob_sha(data: bytes) -> str:
    """The name Git gives these bytes, so a file fetched can be told from the one there now."""
    return hashlib.sha1(b'blob %d\0' % len(data) + data, usedforsecurity=False).hexdigest()


class GitHub:
    """One person's sign-in, and the calls made with it."""

    def __init__(self, client_id: str | None = None, api: str = API, web: str = WEB, token: str | None = None, sleep=time.sleep):
        self.client_id = client_id or os.environ.get(CLIENT_ENV) or CLIENT_ID
        self.api, self.web, self.sleep = api.rstrip('/'), web.rstrip('/'), sleep
        self._token = token if token is not None else os.environ.get(TOKEN_ENV, '')
        self.login: str | None = None
        self._device: dict | None = None
        self.lock = threading.Lock()

    def _send(self, method: str, url: str, body=None, accept: str = 'application/vnd.github+json', token: str = '', form: bool = False):
        headers = {'Accept': accept, 'User-Agent': 'prontoview'}
        if url.startswith(self.api + '/'):
            headers['X-GitHub-Api-Version'] = '2022-11-28'
        if token:
            headers['Authorization'] = 'Bearer ' + token
        data = None
        if body is not None:
            data = urlencode(body).encode() if form else json.dumps(body).encode()
            headers['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
        try:
            with build_opener(_SameHost(self.api)).open(Request(url, method=method, headers=headers, data=data), timeout=30) as answer:
                raw = answer.read(MAX_ANSWER + 1)
                if len(raw) > MAX_ANSWER:
                    raise GitHubError('GitHub\'s answer is larger than ProntoView reads')
                return answer.status, raw
        except HTTPError as exc:
            return exc.code, exc.read(65536)
        except (URLError, OSError) as exc:
            raise GitHubError(f'GitHub cannot be reached: {getattr(exc, "reason", exc)}') from None

    def call(self, method: str, path: str, body=None, raw: bool = False):
        """One call to GitHub's API as the person signed in. Raises GitHubError with GitHub's own words."""
        if not self._token:
            raise GitHubError('Sign in with GitHub first', 401)
        status, data = self._send(method, self.api + path, body, 'application/vnd.github.raw+json' if raw else 'application/vnd.github+json', self._token)
        if 200 <= status < 300:
            return data if raw else (json.loads(data) if data else {})
        if status == 401:
            self.sign_out()
            raise GitHubError('GitHub no longer accepts this sign-in; sign in again', 401)
        try:
            told = json.loads(data)
            words = str(told.get('message') or '')
            more = [str(e.get('message') or '') for e in told.get('errors') or [] if isinstance(e, dict)]
            words = '. '.join(filter(None, [words.rstrip('.'), *more]))
        except (ValueError, AttributeError):
            words = ''
        raise GitHubError(f'GitHub refused ({status}): {words or "it gave no reason"}'[:600], status)

    # Signing in.
    def status(self) -> dict:
        """Who is signed in, for the page. A token from the environment is checked the first time this is asked."""
        if self._token and not self.login:
            try:
                self.login = str(self.call('GET', '/user')['login'])
            except GitHubError as exc:
                if exc.status != 401:
                    raise
        return {'login': self.login, 'can_sign_in': bool(self.client_id)}

    def _ask(self, path: str, body: dict) -> dict:
        status, data = self._send('POST', self.web + path, body, 'application/json', form=True)
        try:
            told = json.loads(data)
        except ValueError:
            told = {}
        if not isinstance(told, dict) or (status != 200 and 'error' not in told):
            raise GitHubError(f'GitHub did not answer the sign-in as expected ({status})')
        return told

    def start(self, private: bool = False) -> dict:
        """Begin signing in: the code to type and GitHub's page to type it on."""
        if not self.client_id:
            raise GitHubError('This copy of ProntoView has no GitHub client ID. Start it with one in '
                              f'{CLIENT_ENV}, or with a token in {TOKEN_ENV}')
        told = self._ask('/login/device/code', {'client_id': self.client_id, 'scope': 'repo' if private else 'public_repo'})
        if 'device_code' not in told:
            raise GitHubError('GitHub did not start the sign-in: ' + str(told.get('error_description') or told.get('error') or 'no reason given'))
        address = str(told.get('verification_uri', ''))
        if not address.startswith(self.web + '/'):
            raise GitHubError('GitHub named a sign-in page that is not its own')
        now = time.monotonic()
        with self.lock:
            self._device = {'code': told['device_code'], 'interval': max(1, int(told.get('interval', 5))), 'next': now,
                            'ends': now + int(told.get('expires_in', 900))}
            self._device['next'] = now + self._device['interval']
        return {'code': str(told['user_code']), 'address': address, 'interval': self._device['interval']}

    def check(self) -> dict:
        """Whether the person has finished on GitHub's page yet. GitHub is asked no more often than it allows."""
        with self.lock:
            device = self._device
            if device is None:
                if self.login:
                    return {'login': self.login}
                raise GitHubError('No sign-in has been started')
            now = time.monotonic()
            if now > device['ends']:
                self._device = None
                raise GitHubError('The code has expired; start the sign-in again')
            if now < device['next']:
                return {'waiting': True, 'interval': device['interval']}
            told = self._ask('/login/oauth/access_token', {'client_id': self.client_id, 'device_code': device['code'],
                                                          'grant_type': 'urn:ietf:params:oauth:grant-type:device_code'})
            error = told.get('error')
            if error in ('authorization_pending', 'slow_down'):
                if error == 'slow_down':
                    device['interval'] = max(device['interval'] + 5, int(told.get('interval', 0)))
                device['next'] = time.monotonic() + device['interval']
                return {'waiting': True, 'interval': device['interval']}
            self._device = None
            if error or not told.get('access_token'):
                words = {'access_denied': 'The sign-in was refused on GitHub\'s page', 'expired_token': 'The code has expired; start the sign-in again'}
                raise GitHubError(words.get(error) or 'GitHub did not finish the sign-in: ' + str(told.get('error_description') or error or 'no reason given'))
            self._token = str(told['access_token'])
        return self.status()

    def sign_out(self) -> dict:
        """Forget the token. GitHub keeps the permission until the person removes it in their GitHub settings."""
        self._token, self.login, self._device = '', None, None
        return {'login': None, 'can_sign_in': bool(self.client_id)}

    # Reading.
    def repositories(self) -> list[dict]:
        """The repositories the person can write to or belongs to, the latest changed first."""
        told = self.call('GET', '/user/repos?sort=pushed&per_page=100&affiliation=owner,collaborator,organization_member')
        return [{'name': r['full_name'], 'description': r.get('description'), 'private': bool(r.get('private'))} for r in told if not r.get('archived')]

    def repository(self, name: str) -> dict:
        told = self.call('GET', f'/repos/{repository_name(name)}')
        if not REPOSITORY.match(str(told.get('full_name', ''))):
            raise GitHubError('GitHub named the repository in a way ProntoView does not read')
        return told

    def head(self, name: str, branch: str) -> str:
        return str(self.call('GET', f'/repos/{name}/git/ref/heads/{quote(branch)}')['object']['sha'])

    def entries(self, name: str, commit: str, paths) -> dict[str, dict]:
        """What Git holds at each of these paths in a commit: its blob and mode. A path that is no file there is left out.
        Folders are read one at a time, because GitHub cuts short the list of a large repository."""
        folders: dict[str, dict] = {}

        def folder(at: str) -> dict:
            if at not in folders:
                above, _, last = at.rpartition('/')
                entry = {'sha': commit, 'type': 'tree'} if not at else folder(above).get(last, {})
                told = self.call('GET', f'/repos/{name}/git/trees/{entry["sha"]}') if entry.get('type') == 'tree' else {}
                folders[at] = {e['path']: e for e in told.get('tree', [])}
            return folders[at]

        found = {}
        for path in paths:
            above, _, last = path.rpartition('/')
            entry = folder(above).get(last, {})
            if entry.get('type') == 'blob':
                found[path] = {'sha': entry['sha'], 'mode': entry.get('mode', '100644')}
        return found

    def files(self, name: str, branch: str = '') -> dict:
        """The Turtle and N-Triples files of a branch, the repository's default branch when none is named."""
        repo = self.repository(name)
        branch = str(branch or '').strip() or repo['default_branch']
        commit = self.head(repo['full_name'], branch)
        tree = self.call('GET', f'/repos/{repo["full_name"]}/git/trees/{commit}?recursive=1')
        found = [{'path': f['path'], 'size': f.get('size', 0)} for f in tree.get('tree', [])
                 if f.get('type') == 'blob' and Path(f['path']).suffix.lower() in editing.FORMATS]
        return {'repository': repo['full_name'], 'branch': branch, 'files': found, 'complete': not tree.get('truncated')}

    def read(self, name: str, path: str, ref: str) -> bytes:
        data = self.call('GET', f'/repos/{name}/contents/{quote(path)}?ref={quote(ref, safe="")}', raw=True)
        if len(data) > MAX_FILE:
            raise GitHubError(f'{path} is larger than the {MAX_FILE // 1024 // 1024} MB ProntoView edits')
        return data


class WorkingCopies:
    """The files opened from GitHub, each a copy in ProntoView's cache with the original beside it."""

    def __init__(self, github: GitHub, folder: Path, history: Path):
        self.github, self.folder, self.history = github, Path(folder), Path(history)
        self.lock = threading.Lock()

    def _folder(self, repository: str, branch: str, path: str) -> Path:
        return self.folder / hashlib.sha256('\n'.join((repository.lower(), branch, path)).encode()).hexdigest()[:24]

    @staticmethod
    def _about(folder: Path) -> dict | None:
        try:
            return json.loads((folder / 'about.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return None

    @staticmethod
    def _keep(folder: Path, about: dict):
        temporary = folder / 'about.json.new'
        temporary.write_text(json.dumps(about, indent=1), encoding='utf-8')
        os.replace(temporary, folder / 'about.json')

    def list(self) -> list[dict]:
        """The copies kept from before that hold a change, to carry on with."""
        out = []
        for folder in sorted(self.folder.glob('*')) if self.folder.is_dir() else []:
            about = self._about(folder)
            if about and self.changed(folder, about):
                out.append({k: about[k] for k in ('repository', 'branch', 'path', 'proposal')})
        return out

    @staticmethod
    def changed(folder: Path, about: dict) -> bool:
        try:
            return (folder / about['file']).read_bytes() != (folder / 'original').read_bytes()
        except OSError:
            return False

    def open(self, repository: str, path: str, branch: str = '') -> tuple[str, Path, dict]:
        """Fetch a file to edit, or carry on with a copy that already holds a change. Returns its source name and place."""
        repo = self.github.repository(repository)
        name = repo['full_name']
        branch = str(branch or '').strip() or repo['default_branch']
        path = str(path or '')
        if Path(path).suffix.lower() not in editing.FORMATS or path.startswith('/') or '..' in path.split('/'):
            raise GitHubError('Choose a Turtle (.ttl) or N-Triples (.nt) file in the repository')
        with self.lock:
            folder = self._folder(name, branch, path)
            about = self._about(folder)
            resumed = False
            if about and self.changed(folder, about):
                proposal = about.get('proposal')
                if proposal:
                    state = self._pull(about)
                    if state == 'merged' and proposal.get('revision') == editing.revision(folder / about['file']):
                        about = None        # what was submitted has been taken: start from the owner's file as it is now
                    elif state != 'open':
                        about['proposal'] = None
                        self._keep(folder, about)
                resumed = about is not None
            if not resumed:
                commit = self.github.head(name, branch)
                data = self.github.read(name, path, commit)
                file = re.sub(r'[^\w.-]', '_', Path(path).name)
                editing.read_bytes(data, folder / file)       # a file that does not read is refused before it is kept
                shutil.rmtree(folder, ignore_errors=True)
                self.folder.mkdir(parents=True, exist_ok=True)
                folder.mkdir(mode=0o700)          # the file may come from a private repository
                (folder / 'original').write_bytes(data)
                (folder / file).write_bytes(data)
                self._forget_history(folder / file)
                about = {'repository': name, 'branch': branch, 'path': path, 'file': file, 'commit': commit, 'proposal': None}
                self._keep(folder, about)
        return f'{name}/{path}' + ('' if branch == repo['default_branch'] else f' ({branch})'), folder / about['file'], {'resumed': resumed}

    def _forget_history(self, file: Path):
        shutil.rmtree(editing.EditableFile(file, self.history).history, ignore_errors=True)

    def _pull(self, about: dict) -> str:
        told = self.github.call('GET', f'/repos/{about["repository"]}/pulls/{int(about["proposal"]["number"])}')
        return 'merged' if told.get('merged') else str(told.get('state'))

    def describe(self, file: Path) -> dict | None:
        """What the page says of a source: where it came from, and the proposal it was sent in."""
        about = self._about(Path(file).parent)
        if not about:
            return None
        proposal = about.get('proposal')
        return {**{k: about[k] for k in ('repository', 'branch', 'path')},
                'changed': self.changed(Path(file).parent, about),
                'proposal': {k: proposal[k] for k in ('number', 'address')} if proposal else None}

    def discard(self, file: Path):
        """Put the copy back as it was fetched, with no history. A proposal already sent is left as it is."""
        with self.lock:
            shutil.copyfile(file.parent / 'original', file)
            self._forget_history(file)

    def _difference(self, file: Path, about: dict) -> dict:
        original = (file.parent / 'original').read_bytes()
        told = patch.between(original, file, editing.EditableFile(file, self.history).followed())
        return dict(told, original=original, blob=blob_sha(told['text']))

    def _group(self, file: Path, apart: bool, signed_in: bool) -> dict:
        """The files that go together with this one: every changed copy from the same branch of the same repository, and
        the open pull request they join, if there is one. A file that is in another open pull request stays with that
        one, and a change the owner has taken is finished. `apart` asks for a new pull request where that is possible."""
        here = self._about(file.parent)
        copies = []
        for folder in sorted(self.folder.glob('*')):
            about = self._about(folder)
            if about and (folder == file.parent or self.changed(folder, about)) and \
                    (about['repository'].lower(), about['branch']) == (here['repository'].lower(), here['branch']):
                copies.append((folder / about['file'], about))
        copies.sort(key=lambda c: (c[0].parent != file.parent, c[1]['path']))
        states: dict[int, str] = {}
        for _, about in copies:
            if about.get('proposal') and about['proposal']['number'] not in states:
                states[about['proposal']['number']] = self._pull(about) if signed_in else 'open'
        sent_in = [about['proposal'] for _, about in copies if about.get('proposal') and states[about['proposal']['number']] == 'open']
        mine = here.get('proposal') if here.get('proposal') in sent_in else None
        join = mine or max(sent_in, key=lambda p: p['number'], default=None)
        target = None if apart and not mine else join
        files, elsewhere, stuck = [], [], []
        for place, about in copies:
            proposal = about.get('proposal')
            state = states[proposal['number']] if proposal else None
            same = bool(proposal) and proposal.get('revision') == editing.revision(place)
            if state == 'merged' and same:
                continue
            if state == 'open' and (not target or proposal['number'] != target['number']):
                elsewhere.append({'path': about['path'], 'number': proposal['number'], 'address': proposal['address']})
                continue
            try:
                told = self._difference(place, about)
            except editing.EditError as exc:
                if place == file:
                    raise
                stuck.append({'path': about['path'], 'why': str(exc)})       # another file's trouble does not hold this one up
                continue
            sent = state == 'open' and told['blob'] == proposal['blob']
            # A change the owner declined, or already sent as it is, goes again only when the person says so.
            files.append({'file': place, 'about': about, 'told': told, 'sent': sent, 'in_pull': state == 'open',
                          'chosen': not sent and (place == file or not (state == 'closed' and same))})
        return {'target': target, 'can_be_apart': bool(join) and not mine, 'files': files, 'elsewhere': elsewhere, 'stuck': stuck}

    def preview(self, file: Path, apart: bool = False) -> dict:
        """What submitting would send, file by file and line by line as the owner would see it, and how it would travel."""
        login = self.github.status()['login']
        group = self._group(file, apart, bool(login))
        here = self._about(file.parent)
        now, out = {}, {'repository': here['repository'], 'branch': here['branch'], 'login': login, 'can_be_apart': group['can_be_apart'],
                        'elsewhere': group['elsewhere'], 'stuck': group['stuck'],
                        'proposal': {k: group['target'][k] for k in ('number', 'address')} if group['target'] else None}
        if login:
            repo = self.github.repository(here['repository'])
            out['direct'] = bool((repo.get('permissions') or {}).get('push'))
            now = self.github.entries(repo['full_name'], self.github.head(repo['full_name'], here['branch']), [f['about']['path'] for f in group['files']])
        out['files'] = []
        for item in group['files']:
            told, path = item['told'], item['about']['path']
            lines = [] if told['text'] == told['original'] else list(difflib.unified_diff(
                told['original'].decode('utf-8', 'replace').splitlines(), told['text'].decode('utf-8', 'replace').splitlines(),
                'a/' + path, 'b/' + path, lineterm=''))
            out['files'].append({'path': path, 'blob': told['blob'], 'chosen': item['chosen'], 'sent': item['sent'],
                                 'added': len(told['add']), 'removed': len(told['remove']), 'whole': told['whole'],
                                 'diff': '\n'.join(lines[:MAX_DIFF_LINES]), 'more_lines': max(0, len(lines) - MAX_DIFF_LINES),
                                 'moved': bool(login) and now.get(path, {}).get('sha') != blob_sha(told['original'])})
        return out

    def submit(self, file: Path, title: str, words: str, chosen: dict | None = None, apart: bool = False) -> dict:
        """Send the changed files to the owner together: a new pull request, or one more commit on the one still open.
        `chosen` names the files to send, each with the blob the person was shown; without it, all that are changed go."""
        title = ' '.join(str(title or '').split())
        if not title or len(title) > 200:
            raise GitHubError('Give the change a title of at most 200 characters')
        words = str(words or '').strip()[:20_000]
        with self.lock:
            group = self._group(file, apart, True)
            by_path = {f['about']['path']: f for f in group['files']}
            for path, blob in (chosen or {}).items():
                if path not in by_path or by_path[path]['told']['blob'] != blob:
                    raise GitHubError(f'{path} has changed since you looked at it; review the change again')
            named = [f for p, f in by_path.items() if (p in chosen if chosen is not None else f['chosen'])]
            files = [f for f in named if not f['sent'] and f['told']['text'] != f['told']['original']]
            if not files:
                raise GitHubError('Choose at least one file to submit' if chosen == {} else 'Nothing has changed since the pull request was last submitted'
                                  if any(f['sent'] for f in by_path.values()) else 'There is no change to submit')
            repo = self.github.repository(files[0]['about']['repository'])
            name = repo['full_name']
            if repo.get('archived'):
                raise GitHubError(f'{name} is archived, so its owner takes no changes')
            message = title + ('\n\n' + words if words else '')
            proposal, new = group['target'], not group['target']
            if new:
                proposal = self._propose(repo, files, title, words, message)
            else:
                source, branch = proposal['from'], proposal['branch']
                head = self.github.head(source, branch)
                held = self.github.entries(source, head, [f['about']['path'] for f in files])
                for f in files:
                    before = f['about']['proposal']['blob'] if f['in_pull'] else blob_sha(f['told']['original'])
                    if held.get(f['about']['path'], {}).get('sha') != before:
                        raise GitHubError(f'{f["about"]["path"]} in pull request {proposal["number"]} is not the version your change was made to, so '
                                          'submitting would undo somebody else\'s change. ' +
                                          ('Ask the owner how to go on' if f['in_pull'] else 'Leave it out, or send it in a new pull request'))
                self._commit(source, branch, head, files, held, message)
            for f in files:
                f['about']['proposal'] = {**{k: proposal[k] for k in ('number', 'address', 'from', 'branch')},
                                          'blob': f['told']['blob'], 'revision': editing.revision(f['file'])}
                self._keep(f['file'].parent, f['about'])
        return {'number': proposal['number'], 'address': proposal['address'], 'new': new, 'files': [f['about']['path'] for f in files]}

    def _commit(self, repository: str, branch: str, parent: str, files: list[dict], held: dict, message: str):
        """One commit holding every file, so the owner never sees half a change. The branch moves only at the last step,
        and only forwards, so a commit somebody made meanwhile is never lost."""
        call, at = self.github.call, f'/repos/{repository}/git'
        tree = [{'path': f['about']['path'], 'mode': held[f['about']['path']]['mode'], 'type': 'blob', 'sha': call(
            'POST', at + '/blobs', {'content': base64.b64encode(f['told']['text']).decode(), 'encoding': 'base64'})['sha']} for f in files]
        base = call('GET', f'{at}/commits/{parent}')['tree']['sha']
        made = call('POST', at + '/trees', {'base_tree': base, 'tree': tree})['sha']
        commit = call('POST', at + '/commits', {'message': message, 'tree': made, 'parents': [parent]})['sha']
        call('PATCH', f'{at}/refs/heads/{quote(branch)}', {'sha': commit, 'force': False})

    def _start(self, name: str, files: list[dict]) -> tuple[str, dict]:
        """The commit to start the branch from: one the person read, at which every file is as they read it. Then the owner
        sees the person's change and nothing else, and GitHub itself says when a file has moved on in a way that clashes."""
        wanted = {f['about']['path']: blob_sha(f['told']['original']) for f in files}
        for commit in dict.fromkeys(f['about']['commit'] for f in files):
            held = self.github.entries(name, commit, wanted)
            if {path: entry['sha'] for path, entry in held.items()} == wanted:
                return commit, held
        if len(files) == 1:
            raise GitHubError(f'{next(iter(wanted))} is not a plain file of the repository, so a change to it cannot be proposed')
        raise GitHubError('The owner changed these files between the times you opened them, so they cannot start from one version: '
                          + ', '.join(wanted) + '. Submit them one at a time')

    def _propose(self, repo: dict, files: list[dict], title: str, words: str, message: str) -> dict:
        name, github = repo['full_name'], self.github
        login, base = github.status()['login'], files[0]['about']['branch']
        start, held = self._start(name, files)
        if (repo.get('permissions') or {}).get('push'):
            source = name
        else:
            fork = github.call('POST', f'/repos/{name}/forks', {'default_branch_only': True})
            source = str(fork.get('full_name', ''))
            if not REPOSITORY.match(source) or source.split('/')[0].lower() != str(login).lower() or source.lower() == name.lower():
                raise GitHubError('GitHub did not make a copy of the repository in your account')
        slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:40].strip('-') or 'change'
        branch = f'prontoview/{slug}-{secrets.token_hex(3)}'
        # A new fork takes a moment to be ready.
        for attempt in range(FORK_TRIES):
            try:
                github.call('POST', f'/repos/{source}/git/refs', {'ref': f'refs/heads/{branch}', 'sha': start})
                break
            except GitHubError as exc:
                if source == name or exc.status not in (404, 409, 422) or attempt == FORK_TRIES - 1:
                    raise
                github.sleep(FORK_WAIT)
        try:
            self._commit(source, branch, start, files, held, message)
        except GitHubError:
            try:        # the branch was made a moment ago and holds nothing, so it is not left behind
                github.call('DELETE', f'/repos/{source}/git/refs/heads/{quote(branch)}')
            except GitHubError:
                pass
            raise
        count = lambda n, what: f'{n} statement{"" if n == 1 else "s"} {what}'  # noqa: E731
        said = ['`{}`: {}, {}.{}'.format(f['about']['path'].replace('`', "'"), count(len(f['told']['add']), 'added'), count(len(f['told']['remove']), 'removed'),
                ' The file is written in a normal form, so more lines differ than statements.' if f['told']['whole'] else '') for f in files]
        body = ((words + '\n\n' if words else '') + ('Changes ' + said[0] if len(said) == 1 else f'Changes {len(said)} files:\n\n' + '\n'.join('- ' + x for x in said))
                + '\n\nProposed with [ProntoView](https://prontoview.dromologue.ai/).')
        head = f'{source.split("/")[0]}:{branch}'
        try:
            made = github.call('POST', f'/repos/{name}/pulls', {'title': title, 'body': body, 'head': head, 'base': base,
                                                               'maintainer_can_modify': source != name})
        except GitHubError as exc:
            link = f'{github.web}/{name}/compare/{quote(base)}...{quote(head, safe=":/")}?expand=1'
            raise GitHubError(f'{exc}. Your change is on the branch {branch} of {source}; you can open the pull request on GitHub yourself',
                              exc.status, link) from None
        address = str(made.get('html_url', ''))
        if not address.startswith(github.web + '/'):
            raise GitHubError('GitHub named a pull request that is not its own')
        return {'number': int(made['number']), 'address': address, 'from': source, 'branch': branch}
