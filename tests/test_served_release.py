"""The site check holds the page to the checks of the release the site serves (spec 002 R-06, change 019): straight
after a release the Pronto site still serves the one before until Pronto deploys, and its checks are the ones that apply."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import served_release  # noqa: E402


def git(root, *args):
    subprocess.run(['git', '-C', str(root), '-c', 'user.name=t', '-c', 'user.email=t@example.org', *args], check=True, capture_output=True)


def release(root, body, tag=None):
    app = root / served_release.APP
    app.parent.mkdir(parents=True, exist_ok=True)
    app.write_bytes(body)
    git(root, 'add', '-A')
    git(root, 'commit', '-q', '-m', body.decode())
    if tag:
        git(root, 'tag', tag)


def test_the_served_build_names_its_release(tmp_path):
    git(tmp_path, 'init', '-q')
    release(tmp_path, b'one', 'v0.9.0')
    release(tmp_path, b'two', 'v0.10.0')
    release(tmp_path, b'three')
    assert served_release.choose(b'three', tmp_path) == 'HEAD'
    assert served_release.choose(b'two', tmp_path) == 'v0.10.0'  # ordered as versions, not as text
    assert served_release.choose(b'one', tmp_path) == 'v0.9.0'


def test_a_build_from_no_release_is_named_as_none(tmp_path):
    git(tmp_path, 'init', '-q')
    release(tmp_path, b'one', 'v0.1.0')
    assert served_release.choose(b'planted', tmp_path) is None


def test_the_site_workflow_checks_with_the_served_release():
    text = (ROOT / '.github/workflows/site.yml').read_text()
    # Change 054: main's check runs, told which release is served, so a fix to how it drives the page reaches the site.
    assert 'tools/served_release.py "$SITE" -- node tests/site/site.cjs' in text and 'fetch-depth: 0' in text
    assert 'git checkout' not in text


def host(answers):
    """A stand-in host that gives each request for app.js the next of `answers`, a status, and keeps giving the last."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading
    asked = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass

        def do_GET(self):
            asked.append(self.path)
            status = answers[min(len(asked), len(answers)) - 1]
            body = b'served' if status == 200 else b'unavailable'
            self.send_response(status)
            if status != 200:
                self.send_header('Retry-After', '0')
            self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, asked


def test_a_host_being_deployed_is_waited_for():
    # Change 080: on 20 December the release told Pronto, Pronto deployed, and the site check, started by the same
    # release, met the host mid-deploy: 503, a traceback and a failed run, twice. Before this change fetch raised on the
    # first 503, which this test catches.
    server, asked = host([503, 502, 504, 200])
    try:
        assert served_release.fetch(f'http://127.0.0.1:{server.server_port}/pronto/viewer/', sleep=lambda s: None) == b'served'
    finally:
        server.shutdown(); server.server_close()
    assert asked == ['/pronto/viewer/static/app.js'] * 4


def test_a_host_that_stays_unavailable_or_answers_otherwise_fails_and_says_so():
    import pytest
    server, asked = host([503])
    try:
        with pytest.raises(SystemExit, match='answered 503, and was still unavailable after 0 seconds'):
            served_release.fetch(f'http://127.0.0.1:{server.server_port}/', wait=0)
    finally:
        server.shutdown(); server.server_close()
    server, asked = host([404, 200])  # planted: an answer a deploy does not give is never waited through
    try:
        with pytest.raises(SystemExit, match='answered 404; only 502, 503 and 504 are waited through'):
            served_release.fetch(f'http://127.0.0.1:{server.server_port}/', sleep=lambda s: None)
    finally:
        server.shutdown(); server.server_close()
    assert len(asked) == 1


def test_the_pause_is_the_hosts_and_bounded():
    assert served_release.pause(None) == 15.0 and served_release.pause('2') == 2.0
    assert served_release.pause('3600') == 60.0 and served_release.pause('-1') == 0.0
    assert served_release.pause('Wed, 21 Oct 2026 07:28:00 GMT') == 15.0  # a date is not read; the default holds


def checked(served, codes):
    """Run the check on a host that serves these releases in turn, with a page check that ends in these codes; what each run was told."""
    served, codes, told = iter(served), iter(codes), []

    def run(command, env):
        told.append(env['SERVED'])
        return subprocess.CompletedProcess(command, next(codes))
    return served_release.check(['page'], lambda: next(served), run), told


def test_a_host_that_takes_a_release_during_the_check_is_checked_as_that_release():
    assert checked(['v0.42.0', 'v0.43.0'], [1, 0]) == (0, ['v0.42.0', 'v0.43.0'])
    # Planted: a page that is wrong is never run again until it passes, and one that is wrong in the new release fails.
    assert checked(['v0.43.0', 'v0.43.0'], [1, 0]) == (1, ['v0.43.0'])
    assert checked(['v0.42.0', 'v0.43.0', 'v0.43.0'], [1, 1, 0]) == (1, ['v0.42.0', 'v0.43.0'])
    assert checked([None], [0]) == (0, ['HEAD'])
