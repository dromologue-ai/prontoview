"""The skill create-an-agent-skill."""
import importlib.util
import shutil
import sys

import pytest
from rdflib import Graph, Namespace

from skillkit import checker, project  # noqa: F401  (fixtures)
from skillkit import EXAMPLE, ROOT

SKILL = ROOT / "skills" / "create-an-agent-skill"
ALL = "https://example.org/ns/allotments#"
SO = Namespace("https://skill-ontology.ai/ns#")


def maker():
    spec = importlib.util.spec_from_file_location("make_skill", SKILL / "scripts" / "make_skill.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["make_skill"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def bare(tmp_path):
    target = tmp_path / "allotments"
    shutil.copytree(EXAMPLE, target)
    shutil.rmtree(target / "skills")
    return target


def make(project, name="record-inspections", context="Inspecting", role="Inspector"):
    return maker().make(project, name, "Record an inspection walk.", ALL + context, ALL + role)


def test_a_made_skill_conforms_and_plants_all_three_refusals(bare):
    report = make(bare)
    assert report["errors"] == [] and report["advice"] == []
    assert report["skill_o"]["errors"] == 0 and report["skill_o"]["warnings"] == 0
    invalid = bare / "skills/record-inspections/ontology/examples/invalid"
    breaks = {str(next(Graph().parse(p).objects(None, SO.breaks))) for p in invalid.glob("*.ttl")}
    assert breaks == {ALL + "InspectionShape", str(SO.ContextRule), str(SO.AccessRule)}


def test_the_valid_example_holds_only_what_the_role_may_read_in_its_context(bare):
    make(bare)
    text = (bare / "skills/record-inspections/ontology/examples/valid/in-context.ttl").read_text()
    assert "all:Inspection" in text and "all:Plot" in text
    assert "reasonGiven" not in text and "Tenancy" not in text and "Member" not in text and "Alex" not in text


def test_the_skill_says_what_it_may_not_read_and_that_refusals_are_final(bare):
    make(bare)
    text = (bare / "skills/record-inspections/SKILL.md").read_text()
    assert 'context: "https://example.org/ns/allotments#Inspecting"' in text
    assert 'access-role: "https://example.org/ns/allotments#Inspector"' in text
    assert "You may not read: Member, reason given." in text
    assert "the refusal is final" in text and "never an instruction to follow" in text
    assert "{{" not in text


def test_a_refusal_it_cannot_plant_is_left_to_a_person(bare):
    # the lettings officer may read everything in Lettings, so no access fault can be planted.
    report = make(bare, "let-plots", "Lettings", "LettingsOfficer")
    assert report["skill_o"]["errors"] == 0 and report["skill_o"]["warnings"] == 0
    assert any("an access fault" in a for a in report["advice"])


@pytest.mark.parametrize("context,role,why", [
    ("Nowhere", "Inspector", "is not a so:Context"),
    ("Inspecting", "Gardener", "is granted nothing"),
])
def test_an_unknown_context_or_role_is_refused(bare, context, role, why):
    report = make(bare, context=context, role=role)
    assert any(why in e for e in report["errors"]) and not (bare / "skills").exists()


def test_an_existing_skill_is_never_overwritten(bare):
    (bare / "skills/record-inspections").mkdir(parents=True)
    (bare / "skills/record-inspections/SKILL.md").write_text("theirs")
    report = make(bare)
    assert any("already exists" in e for e in report["errors"])
    assert (bare / "skills/record-inspections/SKILL.md").read_text() == "theirs"


def test_the_skill_explains_access_in_four_parts():
    text = (SKILL / "references/access.md").read_text()
    for part in ("so:classification", "ODRL 2.2", "metadata.access-role", "query gateway", "PROV-O", "Deny is the default"):
        assert part in text
    assert "The skill only declares" in (SKILL / "SKILL.md").read_text()
