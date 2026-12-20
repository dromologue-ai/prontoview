"""The skill extend-an-ontology."""
import importlib.util
import shutil
import sys

from rdflib import Graph
from rdflib.namespace import OWL, RDF

from skillkit import checker, project  # noqa: F401  (fixtures)
from skillkit import EXAMPLE, ROOT, edit, messages

SKILL = ROOT / "skills" / "extend-an-ontology"
BASE = "ontology/ontology.ttl"


def comparer():
    spec = importlib.util.spec_from_file_location("compare_versions", SKILL / "scripts" / "compare_versions.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["compare_versions"] = module
    spec.loader.exec_module(module)
    return module


def two_versions(tmp_path):
    old, new = tmp_path / "old.ttl", tmp_path / "new.ttl"
    shutil.copy(EXAMPLE / BASE, old)
    shutil.copy(EXAMPLE / BASE, new)
    return old, new


def test_the_example_extension_passes_and_keeps_the_base_unchanged(checker):
    # an extension has its own IRI and version, imports the base, and passes the checks.
    g = Graph().parse(EXAMPLE / "ontology/composting.ttl")
    onto = g.value(predicate=RDF.type, object=OWL.Ontology)
    assert str(onto) != "https://example.org/ns/allotments#"
    assert (onto, OWL.imports, None) in g and (onto, OWL.versionInfo, None) in g
    assert checker.run(EXAMPLE, strict=True).count("error") == 0


def test_an_extension_term_out_of_place_is_caught(checker, project):
    # the extension's classes are held to the same placement rules as the base's.
    edit(project / "ontology/composting.ttl", "dcterms:subject cmp:Composting ; dmo:archetype dmo:Thing ;", "")
    report = checker.run(project)
    assert any("CompostBay is in no concept" in m for m in messages(report, "error"))


def test_adding_terms_needs_a_minor_version(tmp_path):
    old, new = two_versions(tmp_path)
    edit(new, "# Bounded contexts", 'all:Shed a owl:Class ; rdfs:label "Shed"@en .\n# Bounded contexts')
    edit(new, 'owl:versionInfo "1.0.0"', 'owl:versionInfo "1.1.0"')
    module = comparer()
    assert module.compare(module.load(old), module.load(new))[0] == "minor"
    assert module.main([str(old), str(new)]) == 0


def test_removing_a_term_or_tightening_a_rule_needs_a_major_version(tmp_path):
    old, new = two_versions(tmp_path)
    edit(new, "sh:path all:onDate ; sh:datatype xsd:date ; sh:minCount 1 ; sh:maxCount 1 ;",
         "sh:path all:onDate ; sh:datatype xsd:date ; sh:minCount 2 ; sh:maxCount 2 ;")
    module = comparer()
    level, reasons = module.compare(module.load(old), module.load(new))
    assert level == "major" and any("tightened sh:minCount from 1 to 2" in r for r in reasons)
    edit(new, 'owl:versionInfo "1.0.0"', 'owl:versionInfo "1.1.0"')
    assert module.main([str(old), str(new)]) == 1, "a minor bump is not enough for a major change"
    (tmp_path / "b").mkdir()
    old2, new2 = two_versions(tmp_path / "b")
    edit(new2, "all:reasonGiven a owl:DatatypeProperty", "all:reasonOffered a owl:DatatypeProperty")
    assert any("reasonGiven was removed" in r for r in module.compare(module.load(old2), module.load(new2))[1])


def test_changing_only_words_needs_a_patch(tmp_path):
    old, new = two_versions(tmp_path)
    edit(new, 'rdfs:comment "A numbered piece of ground that can be let."@en', 'rdfs:comment "A numbered plot of ground."@en')
    module = comparer()
    assert module.compare(module.load(old), module.load(new))[0] == "patch"
    assert module.main([str(old), str(new)]) == 1
    edit(new, 'owl:versionInfo "1.0.0"', 'owl:versionInfo "1.0.1"')
    assert module.main([str(old), str(new)]) == 0


def test_the_skill_protects_the_shared_copy():
    text = (SKILL / "SKILL.md").read_text()
    assert "never edit it. Write an **extension**" in text
    assert "Never add a constraint to a class of the base ontology in an extension" in text
    assert 'requires: "test-an-ontology"' in text
    template = (SKILL / "references/extension-template.ttl").read_text().replace("<BASE>", "<https://example.org/ns/base#>").replace("<EXT>", "<https://example.org/ns/base/ext#>")
    g = Graph().parse(data=template, format="turtle")
    assert (None, OWL.imports, None) in g
