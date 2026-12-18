import json
import os
from pathlib import Path

import pytest

from prontoview import contract, index
from prontoview.server import TOKEN_ENV

ROOT = Path(__file__).resolve().parents[1]
LARGE = os.environ.get('PRONTOVIEW_LARGE')
EDITS = Path(__file__).resolve().parent / 'reference/edits.json'


@pytest.fixture(scope='session')
def pinned():
    return contract.load()


@pytest.fixture(scope='session')
def example(pinned, tmp_path_factory):
    folder = tmp_path_factory.mktemp('example')
    path = folder / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    vocabulary = pinned.example
    return index.open_source(path, folder / 'cache', vocabulary.shapes_turtle(), roles=vocabulary.roles)


@pytest.fixture
def reference(pinned, tmp_path, monkeypatch):
    """The reference implementer, serving the kit's example vocabulary, with its token where ProntoView reads it."""
    from reference_service import ReferenceService
    service = ReferenceService(tmp_path / 'records', json.loads(pinned.files['kit/declaration.json']))
    monkeypatch.setenv(TOKEN_ENV, service.token)
    yield service
    service.stop()


# A page served from a fixture in the repository writes the person's marks beside it (change 053), and such a file was
# once committed by mistake (change 062). Any test that leaves one beside the tests fails the run.
_TESTS = Path(__file__).resolve().parent


def _marks():
    return {str(p.relative_to(_TESTS)) for p in _TESTS.rglob('*.prontoview.json')}


def pytest_sessionstart(session):
    session.config._marks_before = _marks()


def pytest_sessionfinish(session, exitstatus):
    left = _marks() - getattr(session.config, '_marks_before', set())
    if left:
        print(f"\nA test left a marks file beside its fixture: {', '.join(sorted(left))}")
        session.exitstatus = 1
