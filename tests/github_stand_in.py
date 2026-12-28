"""A stand-in for GitHub: the few calls ProntoView makes, answered from memory, so no test reaches GitHub itself.

It keeps repositories as branches of files, holds a caller to what their token may do, makes a fork that is not ready
at once, and logs every request, so a test can say what was sent as well as what came back."""
from __future__ import annotations

import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from urllib.parse import parse_qs, unquote, urlsplit

from prontoview.github import blob_sha

TOKEN = 'gho_stand_in_token_for_tests'


class StandIn:
    def __init__(self, files: dict[str, bytes], owner: str = 'harbour/ontology', login: str = 'mika'):
        self.login, self.owner = login, owner
        self.repos: dict[str, dict] = {}
        self.commits: dict[str, dict[str, bytes]] = {}
        self.parents: dict[str, str] = {}
        self.pulls: list[dict] = []
        self.blobs: dict[str, bytes] = {}
        self.trees: dict[str, dict[str, bytes]] = {}
        self.modes: dict[str, str] = {}
        self.log: list[tuple[str, str, dict | None, str]] = []
        self.device: list[dict] = [{'error': 'authorization_pending'}, {'access_token': TOKEN}]
        self.push, self.refuse_pull, self.refuse_write, self.fork_delay, self.archived = False, None, (), 2, False
        self.add(owner, files)
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_any(self):
                url = urlsplit(self.path)
                raw = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                form = 'form' in self.headers.get('Content-Type', '')
                body = {k: v[0] for k, v in parse_qs(raw.decode()).items()} if form else json.loads(raw) if raw else None
                outer.log.append((self.command, self.path, body, self.headers.get('Authorization', '')))
                try:
                    status, answer = outer.answer(self.command, unquote(url.path), parse_qs(url.query), body, self.headers)
                except KeyError:
                    status, answer = 404, {'message': 'Not Found'}
                data = answer if isinstance(answer, bytes) else json.dumps(answer).encode()
                self.send_response(status)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_any

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def add(self, name: str, files: dict[str, bytes], parent: str | None = None):
        commit = self.commit(files)
        self.repos[name] = {'branches': {'main': commit}, 'parent': parent}

    def commit(self, files: dict[str, bytes]) -> str:
        sha = f'{len(self.commits) + 1:040x}'
        self.commits[sha] = dict(files)
        return sha

    def tree(self, files: dict[str, bytes]) -> str:
        sha = f'{len(self.trees) + 1:036x}7ee0'
        self.trees[sha] = dict(files)
        return sha

    def file(self, repo: str, branch: str, path: str) -> bytes:
        return self.commits[self.repos[repo]['branches'][branch]][path]

    def writes(self) -> list[tuple[str, str]]:
        return [(m, p) for m, p, _, _ in self.log if m != 'GET' and not p.startswith('/login/')]

    def answer(self, method, path, query, body, headers):
        if path == '/login/device/code':
            return 200, {'device_code': 'secret-device-code', 'user_code': 'WDJB-MJHT', 'verification_uri': self.url + '/login/device',
                         'expires_in': 900, 'interval': 1}
        if path == '/login/oauth/access_token':
            return 200, self.device.pop(0) if len(self.device) > 1 else self.device[0]
        if headers.get('Authorization') != 'Bearer ' + TOKEN:
            return 401, {'message': 'Bad credentials'}
        if path == '/user':
            return 200, {'login': self.login}
        if path == '/user/repos':
            return 200, [self.told(n) for n in self.repos]
        parts = path.split('/')[2:]
        name, rest = '/'.join(parts[:2]), parts[2:]
        repo = self.repos[name]
        mine = self.push or name.startswith(self.login + '/')
        if not rest:
            return 200, self.told(name)
        if method != 'GET' and rest[0] in ('git', 'contents') and not mine:
            return 403, {'message': 'Must have push access'}
        if rest[0] == 'forks':
            fork = f'{self.login}/{name.split("/")[1]}'
            if fork not in self.repos:
                self.repos[fork] = {'branches': dict(repo['branches']), 'parent': name}
            return 202, self.told(fork)
        if rest[:2] == ['git', 'ref']:
            return 200, {'object': {'sha': repo['branches']['/'.join(rest[3:])]}}
        if rest[:2] == ['git', 'trees'] and method == 'GET' and 'recursive' not in query:
            files, inside = self.commits.get(rest[2]) or self.trees[rest[2]], {}
            for path, data in files.items():
                first, _, more = path.partition('/')
                inside.setdefault(first, {})[more] = data
            return 200, {'truncated': False, 'tree': [
                {'path': p, 'type': 'blob', 'mode': self.modes.get(p, '100644'), 'sha': blob_sha(held[''])} if '' in held
                else {'path': p, 'type': 'tree', 'mode': '040000', 'sha': self.tree(held)} for p, held in inside.items()]}
        if rest[:2] == ['git', 'commits'] and method == 'GET':
            return 200, {'sha': rest[2], 'tree': {'sha': self.tree(self.commits[rest[2]])}}
        if method == 'POST' and rest[0] == 'git' and rest[1] in self.refuse_write:
            return 422, {'message': 'Validation Failed', 'errors': [{'message': 'planted'}]}
        if rest == ['git', 'blobs']:
            data = base64.b64decode(body['content'])
            self.blobs[blob_sha(data)] = data
            return 201, {'sha': blob_sha(data)}
        if rest == ['git', 'trees'] and method == 'POST':
            return 201, {'sha': self.tree({**self.trees[body['base_tree']], **{e['path']: self.blobs[e['sha']] for e in body['tree']}})}
        if rest == ['git', 'commits']:
            sha = self.commit(self.trees[body['tree']])
            self.parents[sha] = body['parents'][0]
            return 201, {'sha': sha}
        if rest[:2] == ['git', 'trees']:
            return 200, {'truncated': False, 'tree': [{'path': p, 'type': 'blob', 'size': len(d)} for p, d in self.commits[rest[2]].items()]}
        if rest[:2] == ['git', 'refs']:
            if method == 'PATCH':
                name = '/'.join(rest[3:])
                if self.parents[body['sha']] != repo['branches'][name] and not body['force']:
                    return 422, {'message': 'Update is not a fast forward'}
                repo['branches'][name] = body['sha']
                return 200, {}
            if method == 'DELETE':
                del repo['branches']['/'.join(rest[3:])]
                return 204, b''
            if repo['parent'] and self.fork_delay:
                self.fork_delay -= 1
                return 404, {'message': 'Not Found'}
            repo['branches'][body['ref'].removeprefix('refs/heads/')] = body['sha']
            return 201, {}
        if rest[0] == 'contents':
            file = '/'.join(rest[1:])
            ref = query['ref'][0]
            return 200, self.commits[repo['branches'].get(ref, ref)][file]
        if rest[0] == 'pulls' and method == 'POST':
            if self.refuse_pull:
                return 403, {'message': self.refuse_pull}
            self.pulls.append({'number': len(self.pulls) + 1, 'state': 'open', 'merged': False, 'html_url': f'{self.url}/{name}/pull/{len(self.pulls) + 1}', **body})
            return 201, self.pulls[-1]
        if rest[0] == 'pulls':
            return 200, self.pulls[int(rest[1]) - 1]
        raise KeyError(path)

    def told(self, name):
        return {'full_name': name, 'default_branch': 'main', 'private': False, 'archived': self.archived, 'description': None,
                'permissions': {'push': self.push or name.startswith(self.login + '/')}}
