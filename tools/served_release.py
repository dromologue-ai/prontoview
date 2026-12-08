"""Which release of ProntoView a host serves, so the site check holds the page to that release's checks (spec 002 R-06).

A release reaches the Pronto site only at Pronto's next deploy, so straight after a release the site still serves the one
before. The served app.js is compared, as a git blob, with the app.js committed at HEAD and at each release tag; the
answer is the newest that matches, HEAD first. Prints one JSON line: {"ref": "HEAD" | "vX.Y.Z" | null}.

    python tools/served_release.py URL      # the preview password, while the site has one, from PRONTO_PREVIEW_PASSWORD
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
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


def fetch(url: str) -> bytes:
    headers = {'X-Pronto-Preview': os.environ['PRONTO_PREVIEW_PASSWORD']} if os.environ.get('PRONTO_PREVIEW_PASSWORD') else {}
    request = urllib.request.Request(url.rstrip('/') + '/static/app.js', headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


if __name__ == '__main__':
    print(json.dumps({'ref': choose(fetch(sys.argv[1]))}))
