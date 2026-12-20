"""The skill map-an-ontology-to-data."""
import importlib.util
import sys

from rdflib import Graph, Namespace
from rdflib.namespace import RDF

from skillkit import checker, project  # noqa: F401  (fixtures)
from skillkit import EXAMPLE, ROOT, edit

SKILL = ROOT / "skills" / "map-an-ontology-to-data"
PROV = Namespace("http://www.w3.org/ns/prov#")
ALL = Namespace("https://example.org/ns/allotments#")


def mapper():
    spec = importlib.util.spec_from_file_location("run_mapping", SKILL / "scripts" / "run_mapping.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["run_mapping"] = module
    spec.loader.exec_module(module)
    return module


def test_the_mappings_produce_records_with_provenance(tmp_path):
    out = tmp_path / "records.ttl"
    findings, records = mapper().run(EXAMPLE, out)
    assert not [f for f in findings if f["level"] == "error"]
    g = Graph().parse(out)
    assert len(list(g.subjects(RDF.type, ALL.Plot))) == 3 and len(list(g.subjects(RDF.type, ALL.Inspection))) == 3
    run = g.value(predicate=RDF.type, object=PROV.Activity)
    assert (run, PROV.startedAtTime, None) in g and (run, PROV.used, None) in g
    assert all((s, PROV.wasGeneratedBy, run) in g for s in g.subjects(RDF.type, ALL.Plot))


def test_a_source_row_that_breaks_a_rule_is_reported(tmp_path):
    # the made-up inspection with no plot is named with the shape's message; under --strict it fails.
    module = mapper()
    findings, _ = module.run(EXAMPLE, tmp_path / "r.ttl")
    shapes = [f for f in findings if f["check"] == "shapes"]
    assert len(shapes) == 1 and shapes[0]["level"] == "warning"
    assert "inspection-i-2026-07-3" in shapes[0]["message"] and "exactly one plot" in shapes[0]["message"]
    assert module.main(["--out", str(tmp_path / "r.ttl"), str(EXAMPLE)]) == 0
    assert module.main(["--strict", "--out", str(tmp_path / "r.ttl"), str(EXAMPLE)]) == 1


def test_a_mapping_to_an_undeclared_term_is_refused(project, tmp_path):
    edit(project / "mappings/allotments.rml.ttl", "rr:predicate all:number", "rr:predicate all:plotNumber")
    findings, records = mapper().run(project, tmp_path / "r.ttl")
    assert records is None
    assert any("allotments#plotNumber, which the ontology does not declare" in f["message"] for f in findings)


def test_classes_no_mapping_fills_are_listed(tmp_path):
    findings, _ = mapper().run(EXAMPLE, tmp_path / "r.ttl")
    advice = [f["message"] for f in findings if f["check"] == "coverage"]
    assert advice and "all:Tenancy" in advice[0] and "all:Plot," not in advice[0]


def test_records_are_never_written_inside_a_skill(tmp_path):
    target = tmp_path / "skills" / "some-skill" / "records.ttl"
    findings, _ = mapper().run(EXAMPLE, target)
    assert any(f["check"] == "privacy" for f in findings) and not target.exists()


def test_the_skill_keeps_data_with_its_owner():
    text = (SKILL / "SKILL.md").read_text()
    assert "Never copy their data" in text and "never change a rule to make bad data pass" in text
    assert "RML" in text and "R2RML" in text and "PROV-O" in text
    assert "never in the mapping file" in (SKILL / "references/rml-guide.md").read_text()
