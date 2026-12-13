"""Skill-O conformance: whether a skill that carries an ontology is laid out as the Skill-O specification asks.

ProntoView takes Skill-O from its reference validator, the skill-o package on PyPI, pinned by version in the validate
extra (change 034). This module is the one door to it, for `prontoview skill-o` and for any repository that takes its
Skill-O checks from ProntoView rather than from Skill-O directly, as Pronto does under the dependency rule. It adds no
rule of its own: every finding is the validator's.
"""
from __future__ import annotations

from pathlib import Path

SPECIFICATION = 'https://skill-ontology.ai'


class MissingValidator(RuntimeError):
    """The skill-o package is not installed."""


def _validator():
    try:
        from skill_o import validate
    except ImportError as exc:
        raise MissingValidator('Checking skills against Skill-O needs the validate extra: '
                               'pip install "prontoview[validate]"') from exc
    return validate


def version() -> str:
    from importlib.metadata import version as installed
    _validator()
    return installed('skill-o')


def check_files(skills: dict[str, dict[str, str]]) -> dict:
    """Check skills held in memory, each a map from a path inside the skill to its text, keyed by the skill's name."""
    return _validator().run_files(skills)


def check_folders(paths: list[Path]) -> dict:
    """Check skill folders, or folders of skills, on disk."""
    return _validator().run([Path(p) for p in paths])


def errors(result: dict) -> list[str]:
    """The validator's refusals as plain sentences; warnings are advice and are left out."""
    return [f'{f["path"]}: {f["message"]} (Skill-O, {SPECIFICATION})' for f in result.get('findings', []) if f['level'] == 'error']
