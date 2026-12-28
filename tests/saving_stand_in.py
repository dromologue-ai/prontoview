"""A stand-in for a service that keeps what people save, as docs/saving.md describes one (spec 016).

It answers the metadata, signs in whoever comes at once (or refuses, when told to), and holds the page to the rules a real
service would: one use of each code and refresh token, the proof key, the exact redirect address, and the revision named
by each save. It logs every request so a test can say what was sent."""
from __future__ import annotations

import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import threading
import time
from urllib.parse import parse_qs, urlencode, urlsplit

SCOPE = 'stand-in:save'


class Service:
    def __init__(self, client: str, redirect: str):
        self.client, self.redirect = client, redirect
        self.saved: dict[str, dict] = {}
        self.codes: dict[str, str] = {}
        self.access: set[str] = set()
        self.refresh: set[str] = set()
        self.again: dict[str, tuple] = {}
        self.log: list[tuple[str, str]] = []
        self.wrong: list[str] = []      # what the page did that a real service would refuse it for
        self.decline = self.down = False
        self.issuer = None              # a planted issuer in the answer, as a mix-up attack gives
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_any(self):
                raw = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()
                url = urlsplit(self.path)
                outer.log.append((self.command, url.path))
                if self.headers.get('Cookie'):
                    outer.wrong.append('a cookie was sent')
                status, answer, headers = outer.answer(self.command, url.path, parse_qs(url.query), raw, self.headers)
                data = json.dumps(answer).encode() if answer is not None else b''
                self.send_response(status)
                for name, value in {'Access-Control-Allow-Origin': '*', 'Content-Type': 'application/json', 'Content-Length': str(len(data)), **headers}.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(data)
            do_GET = do_POST = do_OPTIONS = handle_any

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.resource = self.url + '/api/kept'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def pair(self):
        access, refresh = secrets.token_hex(8), secrets.token_hex(8)
        self.access.add(access); self.refresh.add(refresh)
        return 200, {'access_token': access, 'refresh_token': refresh, 'expires_in': 3600, 'token_type': 'Bearer'}, {}

    def end(self):
        """End every key, as a person does on the service's own page."""
        self.access.clear(); self.refresh.clear(); self.again.clear()

    def answer(self, method, path, query, raw, headers):
        if method == 'OPTIONS':
            return 204, None, {'Access-Control-Allow-Headers': 'authorization, content-type', 'Access-Control-Allow-Methods': 'GET, POST'}
        if path == '/.well-known/oauth-protected-resource/api/kept':
            return 200, {'resource': self.resource, 'authorization_servers': [self.url], 'scopes_supported': [SCOPE]}, {}
        if path == '/.well-known/oauth-authorization-server':
            return 200, {'issuer': self.url, 'authorization_endpoint': self.url + '/sign-in', 'token_endpoint': self.url + '/token',
                         'revocation_endpoint': self.url + '/revoke'}, {}
        if path == '/sign-in':
            asked = {k: v[0] for k, v in query.items()}
            held = {'client_id': self.client, 'redirect_uri': self.redirect, 'resource': self.resource, 'scope': SCOPE, 'response_type': 'code',
                    'code_challenge_method': 'S256'}
            self.wrong += [f'{k} was {asked.get(k)}' for k, v in held.items() if asked.get(k) != v]
            back = {'state': asked['state'], 'iss': self.issuer or self.url}
            if self.decline:
                back['error'] = 'access_denied'
            else:
                back['code'] = secrets.token_hex(8)
                self.codes[back['code']] = asked['code_challenge']
            return 302, None, {'Location': self.redirect + '?' + urlencode(back)}
        form = {k: v[0] for k, v in parse_qs(raw).items()}
        if path == '/token':
            if form.get('grant_type') == 'authorization_code':
                proof = base64.urlsafe_b64encode(hashlib.sha256(form['code_verifier'].encode()).digest()).rstrip(b'=').decode()
                if self.codes.pop(form['code'], None) == proof and form['redirect_uri'] == self.redirect:
                    return self.pair()
            elif form.get('refresh_token') in self.refresh:
                # A page left while the answer was on its way asks again with the same token, and is given the same pair.
                self.refresh.discard(form['refresh_token'])
                self.again[form['refresh_token']] = self.pair()
                return self.again[form['refresh_token']]
            elif form.get('refresh_token') in self.again:
                return self.again[form['refresh_token']]
            return 400, {'error': 'invalid_grant'}, {}
        if path == '/revoke':
            if form.get('token') in self.refresh:
                self.end()
            return 200, {}, {}
        if self.down:
            return 503, {'detail': 'Busy'}, {}
        if headers.get('Authorization', '').removeprefix('Bearer ') not in self.access:
            return 401, {'error': 'invalid_token'}, {}
        rest = [p for p in path.removeprefix('/api/kept').split('/') if p]
        body = json.loads(raw) if raw else {}
        if not rest and method == 'GET':
            return 200, {'saved': [{k: v for k, v in item.items() if k != 'text'} for item in self.saved.values()]}, {}
        if not rest:
            ident = secrets.token_hex(8)
            self.saved[ident] = {**body, 'id': ident, 'revision': 1, 'size': len(body['text']), 'changed': time.time()}
            return 201, {'id': ident, 'revision': 1}, {}
        if rest[0] not in self.saved:
            return 404, {'error': 'not_found'}, {}
        item = self.saved[rest[0]]
        if method == 'GET':
            return 200, item, {}
        if rest[1:] == ['delete']:
            del self.saved[rest[0]]
            return 200, {}, {}
        if body.get('revision') != item['revision']:
            return 409, {'error': 'changed', 'revision': item['revision']}, {}
        item.update(title=body['title'], kind=body['kind'], text=body['text'], revision=item['revision'] + 1, changed=time.time())
        return 200, {'id': rest[0], 'revision': item['revision']}, {}
