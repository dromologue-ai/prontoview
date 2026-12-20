"""Shared helpers for the tests of the six ontology skills in skills/, run against the made-up allotments project."""
import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "allotments"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_ontology", ROOT / "skills/test-an-ontology/scripts/check_ontology.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_ontology"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def checker():
    return load_checker()


@pytest.fixture
def project(tmp_path):
    """A copy of the made-up allotments project, for a test to plant one fault in."""
    target = tmp_path / "allotments"
    shutil.copytree(EXAMPLE, target)
    return target


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def messages(report, level=None):
    return [f["message"] for f in report.findings if level is None or f["level"] == level]
