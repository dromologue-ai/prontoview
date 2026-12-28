"""A small database that answers the SPARQL 1.1 Protocol over a store in memory, so no test reaches a real one. The
engine that runs each query and update is a real one; this gives it an address, a sign-in, a log, and faults to order."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from urllib.parse import parse_qs

import pyoxigraph as ox


class StandIn:
    def __init__(self, trig: str = '', sign_in: str = ''):
        self.store, self.sign_in, self.log = ox.Store(), sign_in, []
        self.store.load(trig.encode(), ox.RdfFormat.TRIG)
        self.limit = None           # how many statements it gives before it stops without saying so
        self.away = ''              # an address it sends the caller to
        self.refuses = ''           # what it says when it takes no change
        self.before_change = None   # what somebody else does just before a change arrives
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, status, body=b'', kind='text/plain', **headers):
                self.send_response(status)
                for key, value in {'Content-Type': kind, 'Content-Length': str(len(body)), **headers}.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                form = parse_qs(self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode())
                outer.log.append((self.path, form, self.headers.get('Authorization')))
                if outer.away:
                    return self.answer(307, Location=outer.away)
                if outer.sign_in and self.headers.get('Authorization') != outer.sign_in:
                    return self.answer(401)
                if self.path == '/update' and 'update' in form:
                    if outer.refuses:
                        return self.answer(500, outer.refuses.encode())
                    if outer.before_change:
                        outer.before_change(outer.store)
                    outer.store.update(form['update'][0])
                    return self.answer(204)
                if self.path != '/query' or 'query' not in form:
                    return self.answer(404)
                found = outer.store.query(form['query'][0])
                if isinstance(found, ox.QueryTriples):
                    return self.answer(200, ox.serialize(list(found)[:outer.limit], format=ox.RdfFormat.N_TRIPLES), 'application/n-triples')
                self.answer(200, found.serialize(format=ox.QueryResultsFormat.JSON), 'application/sparql-results+json')

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.address = f'http://127.0.0.1:{self.server.server_port}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def holds(self) -> set:
        return set(self.store)

    def changes(self) -> list[str]:
        return [form['update'][0] for path, form, _ in self.log if path == '/update']

    def close(self):
        self.server.shutdown()
        self.server.server_close()
