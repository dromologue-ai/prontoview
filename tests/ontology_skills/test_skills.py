"""The six ontology skills ProntoView ships (changes 074 and 075): each a valid Agent Skills skill that conforms to
Skill-O under --strict, text only, and naming no address outside an allowed list."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SIX = ["create-an-agent-skill", "create-an-ontology", "create-an-ontology-from-documents",
       "extend-an-ontology", "map-an-ontology-to-data", "test-an-ontology"]
SKILLS = [ROOT / "skills" / name for name in SIX]
SHIPPED = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
PROGRAM_SUFFIXES = {".py", ".pyc", ".sh", ".bash", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".php", ".exe", ".bat",
                    ".cmd", ".ps1", ".jar", ".wasm", ".so", ".dll", ".dylib"}


def programs_in(skill: Path) -> list[Path]:
    """Every file in a skill that is a program, or a folder or list of packages meant for them."""
    found = [p for p in skill.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and (p.suffix.lower() in PROGRAM_SUFFIXES or p.stat().st_mode & 0o111)]
    found += [p for p in skill.rglob("scripts") if p.is_dir()]
    found += list(skill.rglob("requirements*.txt"))
    return found


def test_the_six_skills_are_here_and_in_the_pack():
    import yaml
    assert sorted(p.name for p in SHIPPED) == sorted(SIX + ["prontoview-ontology-wizard"])
    assert yaml.safe_load((ROOT / "skills/pack.yaml").read_text(encoding="utf-8"))["skills"] == SIX


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_every_skill_is_valid_and_conforms(skill):
    agent = subprocess.run([sys.executable, "-c", "from skills_ref.cli import main; main()", "validate", str(skill)],
                           capture_output=True, text=True)
    assert agent.returncode == 0, agent.stdout + agent.stderr
    done = subprocess.run([sys.executable, "-m", "skill_o", "validate", "--json", "--strict", str(skill)],
                          capture_output=True, text=True)
    summary = json.loads(done.stdout)
    assert summary["errors"] == 0 and summary["warnings"] == 0, summary["findings"]


@pytest.mark.parametrize("skill", SHIPPED, ids=lambda p: p.name)
def test_every_shipped_skill_is_text_only(skill):
    # Change 075: skills always ship as text only; a library that takes ProntoView's pack refuses a skill that carries
    # a program. A step that needs a tool looks for one in the environment and asks the person when there is none.
    assert programs_in(skill) == [], [str(p.relative_to(ROOT)) for p in programs_in(skill)]


def test_a_planted_program_is_caught(tmp_path):
    import shutil
    copy = tmp_path / "test-an-ontology"
    shutil.copytree(ROOT / "skills/test-an-ontology", copy)
    (copy / "scripts").mkdir()
    (copy / "scripts" / "check.py").write_text("print('hello')\n", encoding="utf-8")
    (copy / "references" / "requirements.txt").write_text("rdflib==7.6.0\n", encoding="utf-8")
    assert {p.name for p in programs_in(copy)} == {"scripts", "check.py", "requirements.txt"}


@pytest.mark.parametrize("skill", SKILLS, ids=lambda p: p.name)
def test_each_skill_looks_for_its_tools_and_asks_before_installing(skill):
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    assert "This skill carries no programs." in text and "Install nothing without their agreement." in text
    assert "ask what they want to do" in text and "carry on by hand" in text


def test_skills_hold_no_client_material():
    real = re.compile(r"https?://(?!(?:[\w-]+\.)*(?:example\.(?:org|com|net)|ontology\.dromologue\.ai|skill-ontology\.ai|www\.w3\.org|purl\.org|xmlns\.com|schema\.org|creativecommons\.org|dromologue\.ai|agentskills\.io|rml\.io|semweb\.mmlab\.be|semver\.org|www\.rfc-editor\.org|spec\.commonmark\.org|github\.com/dromologue-ai)\b)[\w.-]+")
    for skill in SKILLS:
        for path in skill.rglob("*"):
            if path.suffix in {".md", ".ttl", ".rq", ".csv"}:
                found = real.findall(path.read_text(encoding="utf-8"))
                assert not found, f"{path} names an address outside the allowed list: {found[:3]}"
