"""A release needs nobody's computer and nobody's hand (change 026): when ci passes on a push to main and the package's
version has no release yet, the release workflow releases it at that commit; otherwise it does nothing."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

FLOW = Path(__file__).resolve().parents[1] / ".github/workflows/release.yml"


def problems(text: str) -> list[str]:
    found = []
    flow = yaml.safe_load(text)
    on = flow[True]
    run = on.get("workflow_run") or {}
    if run.get("workflows") != ["ci"] or run.get("branches") != ["main"]:
        found.append("does not release on its own after ci")
    if "workflow_dispatch" not in on:
        found.append("cannot be run by hand")
    condition = flow["jobs"]["release"].get("if", "")
    if "workflow_run.conclusion == 'success'" not in condition or "workflow_run.event == 'push'" not in condition:
        found.append("releases after failed checks")
    if "releases/tags/$tag" not in text:
        found.append("releases a version twice")
    if "commits/main" not in text:
        found.append("releases an older commit")
    if "tools/ontology_skills.py check" not in text:
        found.append("releases ontology skills not checked as the latest")
    if '--target "$SHA"' not in text:
        found.append("tags another commit than the one checked")
    steps = flow["jobs"]["release"]["steps"]
    if any("env.SKIP" not in str(step.get("if", "")) for step in steps[2:]):
        found.append("a skipped run still publishes")
    publish = flow["jobs"].get("publish") or {}
    if publish.get("needs") != "release" or "needs.release.outputs.skip != 'true'" not in str(publish.get("if", "")):
        found.append("a skipped run still publishes")
    return found


def test_the_release_workflow_releases_on_its_own():
    assert problems(FLOW.read_text()) == []


@pytest.mark.parametrize("plant, reason", [
    (lambda t: t.replace("    workflows: [ci]\n", "    workflows: [other]\n"), "does not release on its own after ci"),
    (lambda t: t.replace("github.event.workflow_run.conclusion == 'success' && ", ""), "releases after failed checks"),
    (lambda t: t.replace("releases/tags/$tag", "releases/latest"), "releases a version twice"),
    (lambda t: t.replace('--target "$SHA"', '--target "$GITHUB_SHA"'), "tags another commit than the one checked"),
    (lambda t: t.replace("tools/ontology_skills.py check", "tools/ontology_skills.py --help"), "releases ontology skills not checked as the latest"),
    (lambda t: t.replace("      - name: Write the release notes and the contract version for the publish job\n        if: env.SKIP != 'true'\n",
                         "      - name: Write the release notes and the contract version for the publish job\n"), "a skipped run still publishes"),
    (lambda t: t.replace("    if: needs.release.outputs.skip != 'true'\n", ""), "a skipped run still publishes"),
])
def test_a_planted_fault_is_found(plant, reason):
    text = FLOW.read_text()
    planted = plant(text)
    assert planted != text
    assert reason in problems(planted)
