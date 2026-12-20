"""The six ontology skills ProntoView ships: each a valid Agent Skills skill that conforms to Skill-O under --strict, and none
holding an address outside the allowed list."""
import json
import subprocess
import sys

import pytest

from skillkit import EXAMPLE, ROOT

SIX = ["create-an-agent-skill", "create-an-ontology", "create-an-ontology-from-documents",
       "extend-an-ontology", "map-an-ontology-to-data", "test-an-ontology"]
SKILLS = [ROOT / "skills" / name for name in SIX]
EVERY = SKILLS + sorted(p.parent for p in (EXAMPLE / "skills").glob("*/SKILL.md"))


def test_the_six_skills_are_here_and_in_the_pack():
    import yaml
    shipped = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
    assert shipped == sorted(SIX + ["prontoview-ontology-wizard"])
    assert yaml.safe_load((ROOT / "skills/pack.yaml").read_text(encoding="utf-8"))["skills"] == SIX


@pytest.mark.parametrize("skill", EVERY, ids=lambda p: p.name)
def test_every_skill_is_valid_and_conforms(skill):
    agent = subprocess.run([sys.executable, "-c", "from skills_ref.cli import main; main()", "validate", str(skill)],
                           capture_output=True, text=True)
    assert agent.returncode == 0, agent.stdout + agent.stderr
    done = subprocess.run([sys.executable, "-m", "skill_o", "validate", "--json", "--strict", str(skill)],
                          capture_output=True, text=True)
    summary = json.loads(done.stdout)
    assert summary["errors"] == 0 and summary["warnings"] == 0, summary["findings"]


def test_skills_hold_no_client_material():
    # Every skill's examples use reserved names only; the made-up check runs on each through Skill-O and here on all text.
    import re
    real = re.compile(r"https?://(?!(?:[\w-]+\.)*(?:example\.(?:org|com|net)|ontology\.dromologue\.ai|skill-ontology\.ai|www\.w3\.org|purl\.org|xmlns\.com|schema\.org|creativecommons\.org|dromologue\.ai|agentskills\.io|rml\.io|semweb\.mmlab\.be|semver\.org|www\.rfc-editor\.org|spec\.commonmark\.org|github\.com/dromologue-ai)\b)[\w.-]+")
    for skill in SKILLS:
        for path in skill.rglob("*"):
            if path.suffix in {".md", ".ttl", ".rq", ".csv"}:
                found = real.findall(path.read_text(encoding="utf-8"))
                assert not found, f"{path} names an address outside the allowed list: {found[:3]}"


THIRD_PARTY = {"rdflib": "rdflib", "pyshacl": "pyshacl", "morph_kgc": "morph-kgc", "skill_o": "skill-o"}


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_every_package_a_script_imports_is_pinned_beside_it(skill):
    # A script that imports a package the person may not have carries a requirements.txt pinning it, and the skill says
    # to install it. extend-an-ontology once shipped compare_versions.py, which imports rdflib, with neither.
    import re
    scripts = sorted((skill / "scripts").glob("*.py"))
    needed = {THIRD_PARTY[m] for s in scripts
              for m in re.findall(r"^\s*(?:from|import) (\w+)", s.read_text(encoding="utf-8"), re.M) if m in THIRD_PARTY}
    if not needed:
        return
    pins = skill / "scripts" / "requirements.txt"
    assert pins.is_file(), f"{skill.name} imports {sorted(needed)} but has no scripts/requirements.txt"
    pinned = {line.split("==")[0] for line in pins.read_text(encoding="utf-8").split() if "==" in line}
    assert needed <= pinned, f"{skill.name}: {sorted(needed - pinned)} not pinned"
    assert "pip install -r scripts/requirements.txt" in (skill / "SKILL.md").read_text(encoding="utf-8")
