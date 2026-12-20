#!/usr/bin/env python3
"""The builder kit, whose home is ProntoView (change 034): one set of archetypes, rules, review terms, open terms,
standards and checks used by ProntoView's builder, and the lock of the six ontology skills ProntoView ships.

    python3 tools/builder_kit.py --check      # every offered open term exists in its stored vocabulary
    python3 tools/builder_kit.py --lock       # rewrite builder/KIT-LOCK.json from the kit as it stands
    python3 tools/builder_kit.py --verify     # exit 1 if a kit file differs from builder/KIT-LOCK.json

The kit is edited here: builder/kit, builder/standards, builder/ontology_check.py and builder/standards.py. The six
ontology skills in skills/ are copied in whole and locked with the kit (change 074). Anyone who uses the kit or the
skills takes them from a ProntoView release. KIT-LOCK.json is the kit's own record of its files, read by `prontoview kit`; it pins nothing
outside this repository.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BUILDER = REPO / "builder"
KIT = BUILDER / "kit"
SHARED = [(KIT, "kit"), (BUILDER / "standards", "standards"),
          *((REPO / "skills" / name, f"skills/{name}") for name in (
              "create-an-agent-skill", "create-an-ontology", "create-an-ontology-from-documents", "extend-an-ontology",
              "map-an-ontology-to-data", "test-an-ontology")),
          (BUILDER / "ontology_check.py", "ontology_check.py"),
          (BUILDER / "standards.py", "standards.py")]
HOME = "https://github.com/dromologue-ai/prontoview"


def files():
    out = []
    for src, dest in SHARED:
        if src.is_file():
            out.append((src, dest))
        else:
            for p in sorted(src.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    out.append((p, f"{dest}/{p.relative_to(src).as_posix()}"))
    return out


def lock():
    return {dest: hashlib.sha256(src.read_bytes()).hexdigest() for src, dest in files()}


def write_lock():
    (BUILDER / "KIT-LOCK.json").write_text(json.dumps({"home": HOME, "files": lock()}, indent=2, sort_keys=True) + "\n",
                                          encoding="utf-8")


def verify():
    want = json.loads((BUILDER / "KIT-LOCK.json").read_text(encoding="utf-8"))
    have, out = lock(), []
    if want.get("home") != HOME:
        out.append(f"KIT-LOCK.json names {want.get('home')} as the kit's home, not this repository")
    for k in sorted(set(want["files"]) | set(have)):
        if k not in have:
            out.append(f"{k}: in KIT-LOCK.json but not in the kit")
        elif k not in want["files"]:
            out.append(f"{k}: not in KIT-LOCK.json; run tools/builder_kit.py --lock")
        elif want["files"][k] != have[k]:
            out.append(f"{k}: differs from KIT-LOCK.json; run tools/builder_kit.py --lock")
    return out


def check_open_terms(kit=KIT, standards_dir=BUILDER / "standards"):
    """Every open term the builder offers exists in the stored copy of its vocabulary."""
    import rdflib
    errs = []
    ot = json.loads((kit / "open-terms.json").read_text(encoding="utf-8"))
    lk = json.loads((standards_dir / "lock.json").read_text(encoding="utf-8"))
    graphs = {v["namespace"]: (standards_dir / "vocabularies" / v["file"], v["format"]) for v in lk["vocabularies"].values()}
    loaded = {}
    for arche, terms in ot["archetypes"].items():
        for t in terms:
            prefix, local = t["term"].split(":", 1)
            ns = ot["vocabularies"].get(prefix)
            if ns not in graphs:
                errs.append(f"open-terms.json: {t['term']} is from a vocabulary that standards/ does not store")
                continue
            if ns not in loaded:
                f, fmt = graphs[ns]
                loaded[ns] = rdflib.Graph().parse(str(f), format=fmt)
            if (rdflib.URIRef(ns + local), None, None) not in loaded[ns]:
                errs.append(f"open-terms.json: {t['term']} ({arche}) is not in the stored {prefix} vocabulary")
            if t.get("reuse") not in ("Use", "Specialise", "Align"):
                errs.append(f"open-terms.json: {t['term']} has reuse {t.get('reuse')!r}, not Use, Specialise or Align")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--lock", action="store_true")
    g.add_argument("--verify", action="store_true")
    a = ap.parse_args(argv)
    if a.lock:
        write_lock()
        print(f"builder/KIT-LOCK.json: {len(files())} files")
        return 0
    errs = check_open_terms() if a.check else verify()
    for e in errs:
        print("FAIL  " + e)
    print(f"builder kit: {len(errs)} finding(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
