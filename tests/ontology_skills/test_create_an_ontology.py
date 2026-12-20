"""The skill create-an-ontology."""
import filecmp
import importlib.util
import sys

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import OWL, RDF

from skillkit import checker, project  # noqa: F401  (fixtures)
from skillkit import ROOT, messages

SKILL = ROOT / "skills" / "create-an-ontology"
DMO = Namespace("https://ontology.dromologue.ai/method#")
NS = "https://example.org/ns/orchard#"


def scaffold():
    spec = importlib.util.spec_from_file_location("scaffold", SKILL / "scripts" / "scaffold.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["scaffold"] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("design", [1, 2, 3, 4])
def test_each_design_lays_out_the_project(tmp_path, checker, design):
    # the layout of the method, with an ontology that parses and asks for its first concept.
    project = tmp_path / "orchard"
    assert scaffold().main(["--name", "orchard", "--namespace", NS, "--design", str(design), str(project)]) == 0
    for path in ("specs/001-orchard/spec.md", "specs/001-orchard/plan.md", "specs/001-orchard/tasks.md",
                 "specs/001-orchard/glossary.md", "specs/001-orchard/colour-map.md", "ontology/ontology.ttl",
                 "tests/competency/README.md", "changes/README.md"):
        assert (project / path).is_file(), path
    graph = Graph().parse(project / "ontology/ontology.ttl")
    assert (graph.value(predicate=RDF.type, object=OWL.Ontology), OWL.versionInfo, None) in graph
    assert f"Design {design}" in (project / "specs/001-orchard/plan.md").read_text()
    assert len((project / "specs/001-orchard/tasks.md").read_text().splitlines()) == 9  # heading, blank, seven tasks
    found = messages(checker.run(project), "error")
    assert not any("not valid Turtle" in m for m in found)
    assert any("declares no concepts of its own" in m for m in found)


def test_design_four_starts_from_the_domain_neutral_component(tmp_path):
    # all four colours, linked in the domain-neutral shape.
    project = tmp_path / "orchard"
    scaffold().main(["--name", "orchard", "--namespace", NS, "--design", "4", str(project)])
    graph = Graph().parse(project / "ontology/ontology.ttl")
    assert set(graph.objects(None, DMO.archetype)) == {DMO.Thing, DMO.Role, DMO.MomentInterval, DMO.Description}


def test_design_five_hands_over_to_extend(tmp_path, capsys):
    assert scaffold().main(["--name", "orchard", "--namespace", NS, "--design", "5", str(tmp_path / "x")]) == 2
    assert "extend-an-ontology" in capsys.readouterr().out
    assert not (tmp_path / "x").exists()


@pytest.mark.parametrize("args", [["--name", "Orchard!", "--namespace", NS], ["--name", "orchard", "--namespace", "orchard"]])
def test_bad_names_are_refused(tmp_path, args):
    with pytest.raises(SystemExit):
        scaffold().main([*args, str(tmp_path / "x")])
    assert not (tmp_path / "x").exists()


def test_a_full_folder_is_never_overwritten(tmp_path):
    (tmp_path / "notes.md").write_text("theirs")
    with pytest.raises(SystemExit):
        scaffold().main(["--name", "orchard", "--namespace", NS, str(tmp_path)])
    assert [p.name for p in tmp_path.iterdir()] == ["notes.md"]


def test_the_skill_names_the_seven_tasks_five_designs_and_where_each_component_lives():
    text = (SKILL / "SKILL.md").read_text()
    for task in ("Specify", "Elicit", "Map in colour", "Reuse", "Build", "Test", "Release"):
        assert f"**{task}.**" in text
    for design in ("Vocabulary only", "Model in colour", "Model with rules", "Start from a compound component", "Extend a core ontology"):
        assert design in text
    components = (SKILL / "references/components.md").read_text()
    for standard in ("SKOS", "OWL 2 DL", "SHACL Core", "ODRL 2.2", "SPARQL 1.1", "RML", "so:Context"):
        assert standard in components
    assert 'requires: "test-an-ontology"' in text


def test_the_skill_carries_the_same_scheme_as_test_an_ontology():
    for name in ("dromologue.ttl", "method.ttl"):
        assert filecmp.cmp(ROOT / "skills/test-an-ontology/references" / name, SKILL / "references" / name, shallow=False)
