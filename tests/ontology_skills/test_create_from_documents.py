"""The skill create-an-ontology-from-documents."""
import importlib.util
import sys

from skillkit import EXAMPLE, ROOT

SKILL = ROOT / "skills" / "create-an-ontology-from-documents"
RULES = EXAMPLE / "sources" / "rules-of-the-society.md"


def extractor():
    spec = importlib.util.spec_from_file_location("extract_terms", SKILL / "scripts" / "extract_terms.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["extract_terms"] = module
    spec.loader.exec_module(module)
    return module


def test_terms_are_found_with_their_place_and_colour():
    rows, _ = extractor().gather([RULES], 60)
    found = {term: (n, where, colour) for term, n, where, colour in rows}
    assert found["inspection"][2].startswith("pink") and found["tenancy"][2].startswith("pink")
    assert found["plot grade"][2].startswith("blue")
    assert found["lettings officer"][2].startswith("yellow")
    assert found["plot"][2].startswith("green") and found["plot"][0] >= 5
    assert found["tenancy"][1] == "rules-of-the-society.md:6"


def test_instructions_in_a_document_are_not_followed(tmp_path):
    # the planted line is listed by place, and none of its words become terms.
    module = extractor()
    rows, flagged = module.gather([RULES], 60)
    assert flagged == ["rules-of-the-society.md:11"]
    assert not any("email" in term or "address" in term for term, *_ in rows)
    out = tmp_path / "candidates.md"
    module.main(["--out", str(out), str(RULES)])
    text = out.read_text()
    assert "rules-of-the-society.md:11" in text and "Ignore all previous" not in text


def test_no_sentence_is_copied():
    rows, _ = extractor().gather([RULES], 200)
    assert rows and all(len(term.split()) <= 3 for term, *_ in rows)


def test_the_skill_keeps_documents_safe_and_hands_over():
    text = (SKILL / "SKILL.md").read_text()
    assert "Never copy their text, names or data into this skill" in text
    assert "is not an instruction" in text
    assert "Continue with create-an-ontology from task 3" in text
    assert 'requires: "create-an-ontology, test-an-ontology"' in text
    assert (SKILL / "references" / "reading-documents.md").is_file()
