"""A search finds ProntoView (change 058, spec 012 R-13).

The README's "Standards and formats" section links every specification the ontology builder works to, at the version
`builder/standards/manifest.yaml` says it uses, so the list cannot fall behind the builder. The package keywords are
valid GitHub topics, so the same list serves as the repository's topics.
"""
from __future__ import annotations

from pathlib import Path
import re
import tomllib

import yaml

ROOT = Path(__file__).resolve().parents[1]
TOPIC = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}$")


def _section(readme: str, heading: str) -> str:
    start = readme.index(f"## {heading}\n")
    rest = readme[start + len(heading) + 4:]
    end = rest.find("\n## ")
    return rest if end < 0 else rest[:end]


def missing_standards(readme: str, manifest: dict) -> list[str]:
    try:
        section = _section(readme, "Standards and formats")
    except ValueError:
        return ["the README has no Standards and formats section"]
    return [spec["shortname"] for spec in manifest["specifications"] if f"]({spec['uses']})" not in section]


def bad_topics(keywords: list[str]) -> list[str]:
    found = [f"{word!r} is not a GitHub topic" for word in keywords if not TOPIC.match(word)]
    if len(keywords) > 20:
        found.append(f"{len(keywords)} keywords, but a repository takes at most 20 topics")
    if len(set(keywords)) != len(keywords):
        found.append("a keyword is listed twice")
    return found


def _manifest() -> dict:
    return yaml.safe_load((ROOT / "builder/standards/manifest.yaml").read_text(encoding="utf-8"))


def _readme() -> str:
    return (ROOT / "README.md").read_text(encoding="utf-8")


def _keywords() -> list[str]:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["keywords"]


def test_the_readme_names_every_standard_the_builder_works_to():
    assert missing_standards(_readme(), _manifest()) == []
    opening = _readme().split("\n## ", 1)[0]
    for words in ("ontology viewer", "ontology editor", "SHACL", "OWL", "RDF", "SKOS", "VOWL", "MCP"):
        assert words in opening, words


def test_a_standard_missing_from_the_readme_is_found():
    manifest = _manifest()
    planted = _readme().replace(manifest["specifications"][0]["uses"], "https://example.org/")
    assert missing_standards(planted, manifest) == [manifest["specifications"][0]["shortname"]]
    renamed = _readme().replace("## Standards and formats", "## Standards")
    assert missing_standards(renamed, manifest) == ["the README has no Standards and formats section"]


def test_the_keywords_serve_as_github_topics():
    keywords = _keywords()
    assert bad_topics(keywords) == []
    for word in ("ontology", "owl", "rdf", "shacl", "skos", "vowl", "semantic-web", "knowledge-graph"):
        assert word in keywords, word


def test_a_keyword_github_would_refuse_is_found():
    assert bad_topics(["Semantic Web"]) == ["'Semantic Web' is not a GitHub topic"]
    assert bad_topics(["owl", "owl"]) == ["a keyword is listed twice"]
    assert bad_topics([f"t{n}" for n in range(21)]) == ["21 keywords, but a repository takes at most 20 topics"]
