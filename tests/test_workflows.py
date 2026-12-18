"""The path from a commit to a release is hardened (change 032, spec 012 R-01, R-10 and R-11).

Every GitHub Action is pinned to a commit hash, no checkout leaves a token on disk, no value is written into a shell
script, every workflow starts read-only, only the release's publish job can write, and it runs no project code. Change
034: no workflow reaches another repository or holds a token for Pronto, every test and the kit run on every pull request, and a
release publishes the viewer contract ProntoView owns. Dependabot proposes updates for every kind of dependency, and
every change asks for the owner's review."""
from __future__ import annotations

from pathlib import Path
import re

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FLOWS = ROOT / ".github/workflows"
PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
PROJECT_CODE = re.compile(r"\b(uv run|uv sync|npm|npx|pytest|pip)\b")


def _steps(job: dict) -> list[dict]:
    return job.get("steps", [])


def notify_problems(texts: dict[str, str]) -> list[str]:
    """Change 064 (spec 012 R-05): a published release tells each subscriber the owner lists, and only the notify job holds
    the notify token; it has no permissions of its own, checks nothing out, runs no project code and sends one signal."""
    found = []
    for name, text in texts.items():
        for job_name, job in (yaml.safe_load(text).get("jobs") or {}).items():
            if "RELEASE_NOTIFY_TOKEN" in str(job) and (name, job_name) != ("release.yml", "notify"):
                found.append(f"{name}: the {job_name} job holds the notify token")
    notify = yaml.safe_load(texts["release.yml"])["jobs"].get("notify")
    if not notify:
        return found + ["release.yml: a release tells no subscriber"]
    run = " ".join(str(step.get("run", "")) for step in _steps(notify))
    if "publish" not in notify.get("needs", []):
        found.append("release.yml: subscribers are told before the release is published")
    if notify.get("permissions") != {} or any("uses" in step for step in _steps(notify)) or PROJECT_CODE.search(run):
        found.append("release.yml: the notify job can do more than send its signal")
    if "event_type=viewer-released" not in run or "vars.RELEASE_SUBSCRIBERS" not in str(notify.get("if", "")):
        found.append("release.yml: a release tells no subscriber")
    return found


def problems(texts: dict[str, str]) -> list[str]:
    found = []
    for name, text in texts.items():
        flow = yaml.safe_load(text)
        if flow.get("permissions") != {"contents": "read"}:
            found.append(f"{name}: the workflow does not start read-only")
        for job_name, job in flow["jobs"].items():
            for step in _steps(job):
                uses = step.get("uses")
                if uses and not PINNED.match(uses):
                    found.append(f"{name}: {uses} is not pinned to a commit")
                if uses and uses.startswith("actions/checkout@") and (step.get("with") or {}).get("persist-credentials") is not False:
                    found.append(f"{name}: a checkout leaves its token on disk")
                if "${{" in str(step.get("run", "")):
                    found.append(f"{name}: a value is written into a shell script")
    release = yaml.safe_load(texts["release.yml"])["jobs"]
    for job_name, job in release.items():
        writes = [k for k, v in (job.get("permissions") or {}).items() if v == "write"]
        # Change 061: the site job may write the site and nothing else, and runs no project code: it only deploys.
        site_only = job_name == "site" and set(writes) <= {"pages", "id-token"} and \
            all(str(step.get("uses", "")).startswith("actions/deploy-pages@") for step in _steps(job))
        if job_name != "publish" and not site_only and (writes or job.get("permissions") is None):
            found.append(f"release.yml: the {job_name} job can write")
    publish = release.get("publish", {})
    if any(PROJECT_CODE.search(str(step.get("run", ""))) for step in _steps(publish)) or \
            any(str(step.get("uses", "")).startswith("actions/checkout@") for step in _steps(publish)):
        found.append("release.yml: the publish job runs project code")
    if not any(str(step.get("uses", "")).startswith("actions/attest-build-provenance@") for step in _steps(publish)):
        found.append("release.yml: the release carries no provenance")
    for name, text in texts.items():
        if re.search(r"^\s*repository:\s*[\w.-]+/[\w.-]+", text, re.M) or re.search(r"secrets\.PRONTO_(READ|DISPATCH)_TOKEN", text):
            found.append(f"{name}: a workflow reaches another repository")
    found += notify_problems(texts)
    ci = yaml.safe_load(texts["ci.yml"])["jobs"]["test"]
    for needed in ("Conformance kit", "Budgets on the large fixture", "The contract's source, record, archive and lock agree"):
        step = next((st for st in _steps(ci) if st.get("name") == needed), None)
        if step is None or step.get("if"):
            found.append(f"ci.yml: {needed} does not run on every change")
    merge = yaml.safe_load(texts.get("dependabot-merge.yml", "jobs: {}")).get("jobs", {}).get("merge")
    if merge is None:
        found.append("dependabot-merge.yml: Dependabot's updates are not merged on their own")
    else:
        flow = yaml.safe_load(texts["dependabot-merge.yml"])
        events = flow.get(True) or flow.get("on") or {}
        if set(events) != {"pull_request"}:
            found.append("dependabot-merge.yml: the merge runs on an event other than a pull request")
        guard = str(merge.get("if", ""))
        if "github.event.pull_request.user.login == 'dependabot[bot]'" not in guard or "github.actor == 'dependabot[bot]'" not in guard:
            found.append("dependabot-merge.yml: the merge is not kept to Dependabot's own pull requests")
        script = " ".join(str(step.get("run", "")) for step in _steps(merge))
        if any(step.get("uses") for step in _steps(merge)) or PROJECT_CODE.search(script):
            found.append("dependabot-merge.yml: the merge runs code")
        if "gh pr merge --auto" not in script:
            found.append("dependabot-merge.yml: the merge does not wait for ci")
    if "contract_build.py write --out dist" not in texts["release.yml"] or "large.nt.gz" not in texts["release.yml"]:
        found.append("release.yml: the release does not publish the viewer contract and its large fixture")
    return found


def settings_problems(dependabot: str, owners: str) -> list[str]:
    found = []
    ecosystems = {u["package-ecosystem"] for u in yaml.safe_load(dependabot)["updates"]}
    for needed in ("github-actions", "uv", "npm"):
        if needed not in ecosystems:
            found.append(f"Dependabot does not watch {needed}")
    for update in yaml.safe_load(dependabot)["updates"]:
        if update["package-ecosystem"] == "uv":
            grouped = {name for group in (update.get("groups") or {}).values() for name in group.get("patterns", [])}
            if not {"rdflib", "pyshacl", "owlrl"} <= grouped:
                found.append("rdflib, pyshacl and owlrl can move apart, which no update can resolve")
    if not re.search(r"^\*\s+@dromologue\b", owners, re.M):
        found.append("a change does not ask for the owner's review")
    return found


def _texts() -> dict[str, str]:
    return {p.name: p.read_text() for p in sorted(FLOWS.glob("*.yml"))}


def test_the_workflows_are_hardened():
    assert problems(_texts()) == []


def test_dependabot_and_the_owners_are_set():
    assert settings_problems((ROOT / ".github/dependabot.yml").read_text(), (ROOT / ".github/CODEOWNERS").read_text()) == []


def test_an_ungrouped_rdf_stack_is_found():
    text = (ROOT / ".github/dependabot.yml").read_text().replace('"rdflib", "pyshacl", "owlrl"', '"rdflib"')
    assert "rdflib, pyshacl and owlrl can move apart, which no update can resolve" in settings_problems(text, "* @dromologue\n")


# The plants find the pinned lines by pattern, so Dependabot can move a pin without breaking the test that guards it.
PINNED_SETUP_NODE = re.compile(r"actions/setup-node@[0-9a-f]{40} # v[0-9.]+")
CHECKOUT = "actions/checkout@" + "0" * 40 + " # v0.0.0"


@pytest.mark.parametrize("flow, plant, reason", [
    ("ci.yml", lambda t: PINNED_SETUP_NODE.sub("actions/setup-node@v4", t, count=1),
     "ci.yml: actions/setup-node@v4 is not pinned to a commit"),
    ("site.yml", lambda t: t.replace("          persist-credentials: false\n", "", 1), "site.yml: a checkout leaves its token on disk"),
    ("ci.yml", lambda t: t.replace("permissions:\n  contents: read\njobs:", "permissions:\n  contents: write\njobs:"),
     "ci.yml: the workflow does not start read-only"),
    ("release.yml", lambda t: t.replace("    permissions:\n      contents: read\n    outputs:", "    permissions:\n      contents: write\n    outputs:"),
     "release.yml: the release job can write"),
    ("release.yml", lambda t: t.replace("      - id: deploy\n        uses: actions/deploy-pages@", "      - run: python3 tools/official_site.py write site --skills dist\n      - id: deploy\n        uses: actions/deploy-pages@"),
     "release.yml: the site job can write"),
    ("release.yml", lambda t: t.replace("      - name: Tests and the conformance kit\n", "      - name: Tests and the conformance kit\n"
                                        "        env:\n          LEAK: ${{ secrets.PRONTO_DISPATCH_TOKEN }}\n"),
     "release.yml: a workflow reaches another repository"),
    ("release.yml", lambda t: t.replace("    needs: [release, publish]\n    if: needs.release.outputs.skip != 'true' && vars.RELEASE_SUBSCRIBERS", "    needs: [release]\n    if: needs.release.outputs.skip != 'true' && vars.RELEASE_SUBSCRIBERS"),
     "release.yml: subscribers are told before the release is published"),
    ("release.yml", lambda t: t.replace("    permissions: {}\n    steps:\n      - name: Tell each subscriber", "    permissions: {}\n    steps:\n      - uses: actions/checkout@" + "0" * 40 + " # v0.0.0\n        with:\n          persist-credentials: false\n      - name: Tell each subscriber"),
     "release.yml: the notify job can do more than send its signal"),
    ("release.yml", lambda t: t.replace("event_type=viewer-released", "event_type=other"), "release.yml: a release tells no subscriber"),
    ("release.yml", lambda t: t.replace("      - name: Tests and the conformance kit\n", "      - name: Tests and the conformance kit\n"
                                        "        env:\n          LEAK: ${{ secrets.RELEASE_NOTIFY_TOKEN }}\n"),
     "release.yml: the release job holds the notify token"),
    ("release.yml", lambda t: t.replace("          python3 tools/contract_build.py write --out dist\n", ""),
     "release.yml: the release does not publish the viewer contract and its large fixture"),
    ("release.yml", lambda t: t.replace("          (cd dist && sha256sum", "          uv run --frozen python tools/web_build.py --notes\n          (cd dist && sha256sum"),
     "release.yml: the publish job runs project code"),
    ("release.yml", lambda t: t.replace("      - name: Record where the files were built\n        uses: actions/attest-build-provenance",
                                        "      - name: Record where the files were built\n        uses: example/no-attestation"),
     "release.yml: the release carries no provenance"),
    ("ci.yml", lambda t: t.replace("      - name: Conformance kit\n", "      - name: Conformance kit\n        if: github.event_name == 'push'\n"),
     "ci.yml: Conformance kit does not run on every change"),
    ("dependabot-merge.yml", lambda t: t.replace(" && github.actor == 'dependabot[bot]'", ""),
     "dependabot-merge.yml: the merge is not kept to Dependabot's own pull requests"),
    ("dependabot-merge.yml", lambda t: t.replace("on:\n  pull_request:\n", "on:\n  pull_request_target:\n"),
     "dependabot-merge.yml: the merge runs on an event other than a pull request"),
    ("dependabot-merge.yml", lambda t: t.replace("gh pr merge --auto --squash", "gh pr merge --squash"),
     "dependabot-merge.yml: the merge does not wait for ci"),
    ("dependabot-merge.yml", lambda t: t.replace("          gh pr review", "          uv run pytest\n          gh pr review"),
     "dependabot-merge.yml: the merge runs code"),
    ("ci.yml", lambda t: t.replace("      - name: Tests\n", "      - uses: " + CHECKOUT + "\n"
                                   "        with:\n          repository: example/implementer\n          persist-credentials: false\n      - name: Tests\n"),
     "ci.yml: a workflow reaches another repository"),
])
def test_a_planted_fault_in_a_workflow_is_found(flow, plant, reason):
    texts = _texts()
    planted = plant(texts[flow])
    assert planted != texts[flow]
    assert reason in problems({**texts, flow: planted})


@pytest.mark.parametrize("plant, reason", [
    (lambda d, o: (d.replace("package-ecosystem: uv", "package-ecosystem: pip"), o), "Dependabot does not watch uv"),
    (lambda d, o: (d.replace("package-ecosystem: github-actions", "package-ecosystem: docker"), o), "Dependabot does not watch github-actions"),
    (lambda d, o: (d, o.replace("* @dromologue", "/docs/ @dromologue")), "a change does not ask for the owner's review"),
])
def test_a_planted_fault_in_the_settings_is_found(plant, reason):
    dependabot, owners = (ROOT / ".github/dependabot.yml").read_text(), (ROOT / ".github/CODEOWNERS").read_text()
    assert reason in settings_problems(*plant(dependabot, owners))


INSTALL = re.compile(r"git\+https://github\.com/dromologue-ai/prontoview(@v[\w.]+)?'")


def install_problems(texts: dict[str, str], version: str) -> list[str]:
    found = []
    for name, text in texts.items():
        for match in INSTALL.finditer(text):
            if match.group(1) != f"@v{version}":
                found.append(f"{name} installs {match.group(1) or 'main'}, not this release")
    return found


def _install_texts() -> dict[str, str]:
    return {name: (ROOT / name).read_text() for name in ("README.md", "skills/prontoview-ontology-wizard/SKILL.md", "docs/build-your-own.md")}


def test_the_install_line_names_this_release_not_main():
    from prontoview import __version__
    texts = _install_texts()
    assert all(INSTALL.search(t) for t in texts.values())
    assert install_problems(texts, __version__) == []


def test_an_install_line_that_follows_main_is_found():
    from prontoview import __version__
    texts = _install_texts()
    planted = {**texts, "README.md": texts["README.md"].replace(f"prontoview@v{__version__}'", "prontoview'")}
    assert "README.md installs main, not this release" in install_problems(planted, __version__)
    assert install_problems(texts, "99.0.0")


def test_the_wheel_carries_the_release_number():
    """The package's version is read from src/prontoview/__init__.py, so a release's wheel is named for that release.
    Until change 034 pyproject.toml held its own number, 0.13.1, and the v0.14.0 release published prontoview-0.13.1."""
    import tomllib
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert "version" not in project["project"] and "version" in project["project"]["dynamic"]
    assert project["tool"]["hatch"]["version"]["path"] == "src/prontoview/__init__.py"


def test_a_missing_dependabot_merge_is_found():
    texts = {k: v for k, v in _texts().items() if k != "dependabot-merge.yml"}
    assert "dependabot-merge.yml: Dependabot's updates are not merged on their own" in problems(texts)


def test_a_release_survives_a_failed_publish():
    # Change 054: GitHub's API answered 500 when v0.20.0 was published. The publish step tries again, and a retry after
    # an attempt that half succeeded uploads to the release it left rather than failing on it.
    text = (FLOWS / "release.yml").read_text()
    step = text[text.index("      - name: Publish the release"):]
    step = step[:step.index("\n  # Change 061")] if "\n  # Change 061" in step else step
    assert "for attempt in 1 2 3 4; do" in step and 'gh release view "$TAG"' in step and "--clobber" in step
    assert step.rstrip().endswith("exit 1")
