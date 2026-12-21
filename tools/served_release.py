"""Which release of ProntoView a host serves, so the site check holds the page to that release's checks (spec 002 R-06).

A release reaches the Pronto site only at Pronto's next deploy, so straight after a release the site still serves the one
before. The served app.js is compared, as a git blob, with the app.js committed at HEAD and at each release tag; the
answer is the newest that matches, HEAD first. Prints one JSON line: {"ref": "HEAD" | "vX.Y.Z" | null}.

    python tools/served_release.py URL      # the preview password, while the site has one, from PRONTO_PREVIEW_PASSWORD

A release also tells Pronto, which deploys at once, so the check can reach the host while it is being replaced and
answers 502, 503 or 504 (change 080). Those answers, and a host that does not answer at all, are waited through for up to
ten minutes, at the pause the host asks for in Retry-After or fifteen seconds; any other answer, or a host still
unavailable after the wait, fails at once and says what the host answered.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = 'src/prontoview/static/app.js'


def blob(data: bytes) -> str:
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ''


def choose(served: bytes, root: Path = ROOT) -> str | None:
    """HEAD or the newest release tag whose committed app.js is the served one; None when none is."""
    wanted = blob(served)
    tags = _git(root, 'tag', '--list', 'v*', '--sort=-v:refname').split()
    for ref in ['HEAD', *tags]:
        if _git(root, 'rev-parse', '--verify', '--quiet', f'{ref}:{APP}') == wanted:
            return ref
    return None


UNAVAILABLE = {502, 503, 504}  # a host being deployed, or a proxy in front of one


def pause(retry_after: str | None, default: float = 15.0) -> float:
    """The pause a host asks for in Retry-After, in seconds, held between 0 and 60; the default when it asks none."""
    try:
        return min(60.0, max(0.0, float(retry_after))) if retry_after is not None else default
    except ValueError:
        return default


def fetch(url: str, wait: float = 600.0, sleep=time.sleep, clock=time.monotonic) -> bytes:
    """The served app.js. A host that is unavailable is asked again until `wait` seconds have passed; then this fails."""
    headers = {'X-Pronto-Preview': os.environ['PRONTO_PREVIEW_PASSWORD']} if os.environ.get('PRONTO_PREVIEW_PASSWORD') else {}
    address = url.rstrip('/') + '/static/app.js'
    end = clock() + wait
    while True:
        try:
            with urllib.request.urlopen(urllib.request.Request(address, headers=headers), timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in UNAVAILABLE:
                raise SystemExit(f'{address} answered {error.code}; only 502, 503 and 504 are waited through.')
            said, delay = f'{address} answered {error.code}', pause(error.headers.get('Retry-After'))
        except (urllib.error.URLError, TimeoutError) as error:
            said, delay = f'{address} did not answer ({getattr(error, "reason", error)})', 15.0
        if clock() + delay > end:
            raise SystemExit(f'{said}, and was still unavailable after {wait:.0f} seconds.')
        print(f'{said}; asking again in {delay:.0f} seconds.', file=sys.stderr)
        sleep(delay)


if __name__ == '__main__':
    print(json.dumps({'ref': choose(fetch(sys.argv[1]))}))
