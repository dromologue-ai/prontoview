#!/usr/bin/env python3
"""The standards the ontology builder works to: kept in `standards/`, checked,
and watched for new versions.

    python3 tools/standards.py --verify   # the stored copies match lock.json
    python3 tools/standards.py --watch    # report what has changed upstream; exit 1 if anything has
    python3 tools/standards.py --update   # fetch, store and rewrite lock.json
    python3 tools/standards.py --self-test

`standards/manifest.yaml` names the specifications (by W3C short name), the
vocabulary files, any other web page a standard is published as (`pages`,
stored as text and locked by digest, for a standard with no version number)
and any reference tool on PyPI (`packages`, pinned by version). `standards/lock.json` records what was fetched: each file's
digest and date, and the latest W3C version of each specification and of each
successor it watches. --verify needs no network and runs in tools/check.py.
--watch and --update need the network and run weekly in .github/workflows/
standards.yml, which commits an update only when the compliance check still
passes, and opens an issue when a watched successor becomes a Recommendation.

reads:    standards/manifest.yaml, standards/lock.json, standards/vocabularies/*,
  and with the network, each vocabulary's source and https://api.w3.org.
blind_to: whether a new version changes anything the builder relies on; the
  compliance check (tools/compliance.py) answers that, run after an update.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
STANDARDS = REPO / "standards"
W3C_API = "https://api.w3.org/specifications/"
PYPI = "https://pypi.org/pypi/{}/json"
ACCEPT = {"turtle": "text/turtle", "xml": "application/rdf+xml"}
AGENT = "the practices repository standards watch"


def manifest(root=STANDARDS):
    return yaml.safe_load((root / "manifest.yaml").read_text(encoding="utf-8"))


def lock(root=STANDARDS):
    p = root / "lock.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url, accept="*/*", timeout=60):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def w3c_latest(shortname, get=fetch):
    """{version, status, date, uri} of a W3C specification's latest version."""
    spec = json.loads(get(W3C_API + shortname, "application/json"))
    ver = json.loads(get(spec["_links"]["latest-version"]["href"], "application/json"))
    return {"status": ver.get("status"), "date": ver.get("date"), "uri": ver.get("uri")}


def verify(root=STANDARDS):
    """Findings: a vocabulary missing, changed since it was locked, or not
    parsing as RDF; a specification or vocabulary with no lock entry."""
    m, lk, errs = manifest(root), lock(root), []
    vocab_lock = lk.get("vocabularies", {})
    for v in m["vocabularies"]:
        f = root / "vocabularies" / v["file"]
        entry = vocab_lock.get(v["prefix"])
        if not f.exists():
            errs.append(f"standards/vocabularies/{v['file']}: missing")
            continue
        if not entry:
            errs.append(f"{v['prefix']}: not in lock.json; run tools/standards.py --update")
            continue
        if sha256(f.read_bytes()) != entry["sha256"]:
            errs.append(f"standards/vocabularies/{v['file']}: changed since it was locked")
        try:
            import rdflib
        except ImportError:
            continue
        try:
            rdflib.Graph().parse(f, format=v["format"])
        except Exception as e:  # noqa: BLE001 - any parse failure is a finding
            errs.append(f"standards/vocabularies/{v['file']}: does not parse: {e}")
    page_lock = lk.get("pages", {})
    for pg in m.get("pages") or []:
        f = root / "pages" / pg["file"]
        entry = page_lock.get(pg["id"])
        if not f.exists():
            errs.append(f"standards/pages/{pg['file']}: missing")
        elif not entry:
            errs.append(f"{pg['id']}: not in lock.json; run tools/standards.py --update")
        elif sha256(f.read_bytes()) != entry["sha256"]:
            errs.append(f"standards/pages/{pg['file']}: changed since it was locked")
    pkg_lock = lk.get("packages", {})
    for pk in m.get("packages") or []:
        if pk["id"] not in pkg_lock:
            errs.append(f"{pk['id']}: not in lock.json; run tools/standards.py --update")
    spec_lock = lk.get("specifications", {})
    for s in m["specifications"]:
        for name in [s["shortname"], *s.get("watch", [])]:
            if name not in spec_lock:
                errs.append(f"{name}: not in lock.json; run tools/standards.py --update")
    return errs


def survey(root=STANDARDS, get=fetch):
    """What upstream serves now, in lock.json's shape, with the bytes of each vocabulary."""
    m = manifest(root)
    today = dt.date.today().isoformat()
    vocabularies, files = {}, {}
    for v in m["vocabularies"]:
        data = get(v["source"], ACCEPT[v["format"]])
        files[v["file"]] = data
        vocabularies[v["prefix"]] = {"file": v["file"], "source": v["source"], "namespace": v["namespace"],
                                     "format": v["format"], "sha256": sha256(data), "bytes": len(data),
                                     "retrieved": today}
    specifications = {}
    for s in m["specifications"]:
        for name in [s["shortname"], *s.get("watch", [])]:
            specifications[name] = {**w3c_latest(name, get), "checked": today}
    pages, page_files = {}, {}
    for pg in m.get("pages") or []:
        data = get(pg["url"], "text/html, text/plain, text/markdown")
        page_files[pg["file"]] = data
        pages[pg["id"]] = {"file": pg["file"], "url": pg["url"], "sha256": sha256(data),
                           "bytes": len(data), "retrieved": today}
    packages = {}
    for pk in m.get("packages") or []:
        latest = json.loads(get(PYPI.format(pk["name"]), "application/json"))["info"]["version"]
        packages[pk["id"]] = {"name": pk["name"], "uses": str(pk["uses"]), "latest": latest, "checked": today}
    files = {("vocabularies", k): v for k, v in files.items()}
    files.update({("pages", k): v for k, v in page_files.items()})
    return {"vocabularies": vocabularies, "specifications": specifications, "pages": pages,
            "packages": packages, "xsd": m["xsd"], "robot": m["robot"]}, files


def changes(old, new):
    """Plain sentences naming every difference that matters between two locks."""
    out = []
    for p, v in new.get("vocabularies", {}).items():
        o = old.get("vocabularies", {}).get(p)
        if not o or o["sha256"] != v["sha256"]:
            out.append(f"vocabulary {p} ({v['source']}) has changed")
    for name, s in new.get("specifications", {}).items():
        o = old.get("specifications", {}).get(name)
        if not o or (o.get("uri"), o.get("status")) != (s.get("uri"), s.get("status")):
            out.append(f"specification {name} is now {s['status']} of {s['date']}: {s['uri']}")
    for k, v in new.get("pages", {}).items():
        o = old.get("pages", {}).get(k)
        if not o or o["sha256"] != v["sha256"]:
            out.append(f"page {k} ({v['url']}) has changed")
    for k, v in new.get("packages", {}).items():
        o = old.get("packages", {}).get(k)
        if not o or o.get("latest") != v["latest"]:
            out.append(f"package {v['name']} has release {v['latest']}; we pin {v['uses']}")
    return out


def recommendations(root, new):
    """Watched successors that are now Recommendations: each needs a person to adopt it."""
    m, out = manifest(root), []
    for s in m["specifications"]:
        for name in s.get("watch", []):
            st = new["specifications"].get(name, {})
            if st.get("status") == "Recommendation":
                out.append(f"{name} is a Recommendation ({st['uri']}); the builder still uses {s['uses']}")
    for k, v in new.get("packages", {}).items():
        if v.get("latest") and v["latest"] != v["uses"]:
            out.append(f"{v['name']} {v['latest']} is released; we pin {v['uses']}")
    return out


def write(root, new, files):
    for (folder, name), data in files.items():
        (root / folder).mkdir(exist_ok=True)
        (root / folder / name).write_bytes(data)
    old = lock(root)
    # Keep the dates of what did not change, so an unchanged run writes nothing.
    for section in ("vocabularies", "specifications", "pages", "packages"):
        for key, entry in new[section].items():
            prev = old.get(section, {}).get(key)
            if prev and all(prev.get(k) == entry.get(k) for k in entry if k not in ("retrieved", "checked")):
                new[section][key] = prev
    (root / "lock.json").write_text(json.dumps(new, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def self_test():
    # Holds spec 005 SD-01 to SD-03 (specs/): each planted defect below is one of those rules.
    """Each rule of --verify, --watch's comparison and the Recommendation alert can fail."""
    import shutil
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "standards"
        shutil.copytree(STANDARDS, root)
        if verify(root):
            fails.append("the stored standards do not verify before any defect is planted")
        first = next(iter(manifest(root)["vocabularies"]))
        f = root / "vocabularies" / first["file"]
        f.write_bytes(f.read_bytes() + b"\n# planted\n")
        if not any("changed since it was locked" in e for e in verify(root)):
            fails.append("a changed vocabulary was not caught")
        f.unlink()
        if not any("missing" in e for e in verify(root)):
            fails.append("a missing vocabulary was not caught")
    old = {"vocabularies": {"x": {"sha256": "a"}}, "specifications": {"s": {"uri": "u1", "status": "Working Draft"}}}
    new = {"vocabularies": {"x": {"sha256": "b", "source": "src"}},
           "specifications": {"s": {"uri": "u2", "status": "Recommendation", "date": "2027-01-01"}}}
    if len(changes(old, new)) != 2:
        fails.append("--watch missed a changed vocabulary or a new specification version")
    if not changes({"packages": {"p": {"latest": "1"}}}, {"packages": {"p": {"name": "p", "latest": "2", "uses": "1"}}}):
        fails.append("--watch missed a new release of a pinned package")
    if not changes({"pages": {"g": {"sha256": "a"}}}, {"pages": {"g": {"sha256": "b", "url": "u"}}}):
        fails.append("--watch missed a changed page")
    if changes(new, new):
        fails.append("--watch reported a change when nothing changed")
    fake_root = Path(tempfile.mkdtemp())
    (fake_root / "manifest.yaml").write_text(yaml.safe_dump(
        {"specifications": [{"shortname": "t", "uses": "old", "watch": ["s"]}], "vocabularies": []}))
    if not recommendations(fake_root, new):
        fails.append("a successor that became a Recommendation raised no alert")
    return fails


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify", action="store_true")
    g.add_argument("--watch", action="store_true")
    g.add_argument("--update", action="store_true")
    g.add_argument("--self-test", action="store_true")
    ap.add_argument("--alerts", help="with --update, write Recommendation alerts to this file")
    a = ap.parse_args(argv)
    if a.verify:
        errs = verify()
        for e in errs:
            print(e)
        print(f"standards: {len(errs)} finding(s)")
        return 1 if errs else 0
    if a.self_test:
        fails = self_test()
        for f in fails:
            print("SELF-TEST:", f)
        print(f"standards self-test: {len(fails)} failure(s)")
        return 1 if fails else 0
    new, files = survey()
    found = changes(lock(), new)
    for c in found:
        print(c)
    alerts = recommendations(STANDARDS, new)
    for c in alerts:
        print("ADOPT:", c)
    if a.update:
        write(STANDARDS, new, files)
        if a.alerts:
            Path(a.alerts).write_text("\n".join(alerts) + ("\n" if alerts else ""), encoding="utf-8")
        print(f"standards: {len(found)} change(s) written")
        return 0
    print(f"standards: {len(found)} change(s) upstream")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
