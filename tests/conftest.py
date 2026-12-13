import os
from pathlib import Path

import pytest

from prontoview import contract, index

ROOT = Path(__file__).resolve().parents[1]
# A Pronto checkout, named by PRONTO_CHECKOUT, for the tests that need an implementer; without one they are skipped.
PRONTO = Path(os.environ.get('PRONTO_CHECKOUT', ROOT / '.no-pronto-checkout'))
LARGE = os.environ.get('PRONTOVIEW_LARGE')


@pytest.fixture(scope='session')
def pinned():
    return contract.load()


@pytest.fixture(scope='session')
def example(pinned, tmp_path_factory):
    folder = tmp_path_factory.mktemp('example')
    path = folder / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    return index.open_source(path, folder / 'cache', pinned.shapes_turtle())


def pronto_available():
    return (PRONTO / 'src/pronto_tools/authoring.py').exists()
