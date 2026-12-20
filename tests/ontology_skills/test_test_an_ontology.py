"""The skill test-an-ontology: each check catches the fault it names."""
import filecmp

from skillkit import checker, project  # noqa: F401  (fixtures)
from skillkit import EXAMPLE, ROOT, edit, messages

ONTO = "ontology/ontology.ttl"


def test_the_example_project_passes_strictly(checker):
    # a project built by the method passes every check, warnings included.
    report = checker.run(EXAMPLE, strict=True)
    assert report.count("error") == 0 and report.count("warning") == 0, report.findings


def test_the_skill_carries_the_same_scheme_as_create_an_ontology(checker):
    # The two skills carry one copy each of the scheme and the method vocabulary, and the copies never differ.
    for name in ("dromologue.ttl", "method.ttl"):
        assert filecmp.cmp(ROOT / "skills/create-an-ontology/references" / name,
                           ROOT / "skills/test-an-ontology/references" / name, shallow=False)


def test_bad_turtle_is_an_error(checker, project):
    edit(project / ONTO, "all:Tenancy a owl:Class ;", "all:Tenancy a owl:Class ;;;; <")
    assert any("not valid Turtle" in m for m in messages(checker.run(project), "error"))


def test_skos_integrity(checker, project):
    # two English prefLabels, and related to a concept above it.
    edit(project / ONTO, 'skos:prefLabel "Members"@en ;', 'skos:prefLabel "Members"@en , "Society members"@en ; skos:related dro:People ;')
    found = messages(checker.run(project), "error")
    assert any("more than one prefLabel" in m for m in found)
    assert any("both related to and above or below" in m for m in found)


def test_a_concept_is_never_a_class(checker, project):
    # layering.
    edit(project / ONTO, "all:Plot a owl:Class ;", "all:Plot a owl:Class ; rdfs:subClassOf all:Grounds ;")
    assert any("subclass of the concept" in m for m in messages(checker.run(project), "error"))


def test_every_concept_reaches_the_dromologue_scheme(checker, project):
    edit(project / ONTO, "    skos:broader dro:Platforms .", "    rdfs:seeAlso dro:Platforms .")
    found = messages(checker.run(project), "error")
    assert any("Grounds does not reach a Dromologue top-level concept" in m for m in found)
    assert any("Plot is placed in a concept that does not reach" in m for m in found)


def test_a_class_needs_a_concept_and_a_colour(checker, project):
    edit(project / ONTO, "dcterms:subject all:Inspections ; dmo:archetype dmo:MomentInterval ;", "")
    report = checker.run(project)
    assert any("Inspection is in no concept" in m for m in messages(report, "error"))
    assert any("Inspection has no dmo:archetype" in m for m in messages(report, "warning"))


def test_shapes_must_tell_valid_from_invalid(checker, project):
    # a broken valid example, and an invalid one that is not caught.
    edit(project / "ontology/examples/valid/a-tenancy-and-an-inspection.ttl", "all:plot ex:plot-12 ; all:starts", "all:starts")
    edit(project / "ontology/examples/invalid/a-tenancy-without-a-plot.ttl", "all:tenant ex:tenant-9 ;",
         "all:tenant ex:tenant-9 ; all:plot [ a all:Plot ] ;")
    found = messages(checker.run(project), "error")
    assert any("a valid example does not conform" in m for m in found)
    assert any("an invalid example conforms" in m for m in found)


def test_examples_hold_only_made_up_data(checker, project):
    # a real-looking mailbox and telephone number warn, and fail only under --strict.
    edit(project / "ontology/examples/valid/a-tenancy-and-an-inspection.ttl", 'all:name "Alex Example"',
         'all:name "Alex Example, alex@realmail.co.uk, 01632 960 123"')
    report = checker.run(project)
    assert report.count("error") == 0
    assert any("mailbox that may be real" in m for m in messages(report, "warning"))
    assert any("telephone number" in m for m in messages(report, "warning"))
    assert checker.main([str(project)]) == 0 and checker.main(["--strict", str(project)]) == 1


def test_competency_questions_give_their_answers(checker, project):
    # a wrong expectation and a missing expect line are errors.
    edit(project / "tests/competency/plots-currently-let.rq", "# expect: 1 row", "# expect: 2 rows")
    (project / "tests/competency/no-expectation.rq").write_text("SELECT * WHERE { ?s ?p ?o }", encoding="utf-8")
    found = messages(checker.run(project), "error")
    assert any("expected 2 rows, got 1" in m for m in found)
    assert any("needs a line" in m for m in found)


def test_agent_skills_pass_skill_o(checker, project):
    # a skill whose valid example leaves its context is refused through Skill-O.
    edit(project / "skills/record-inspections/SKILL.md", "#Inspecting", "#Lettings")
    assert any(f["check"] == "skill-o" and f["level"] == "error" for f in checker.run(project, strict=True).findings)


def test_the_example_skill_carries_the_project_ontology():
    # an agent skill's ontology files are copies of the project's, never edited apart.
    for name in ("ontology.ttl", "policy.ttl"):
        assert filecmp.cmp(EXAMPLE / "ontology" / name, EXAMPLE / "skills/record-inspections/ontology" / name, shallow=False)
