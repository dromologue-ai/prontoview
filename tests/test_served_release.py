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
    assert 'tools/served_release.py' in text and 'echo "SERVED=$ref" >> "$GITHUB_ENV"' in text and 'fetch-depth: 0' in text
    assert 'git checkout' not in text
