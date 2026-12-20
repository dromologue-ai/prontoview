#!/usr/bin/env python3
"""Gather candidate terms from documents into a glossary, with a suggested colour for each.

Usage: python extract_terms.py [--top N] [--out glossary.md] DOCUMENT...

Reads plain text and Markdown. Convert other formats to text first with whatever tool is to hand. Each candidate
records the file and line it came from and how often it appears; no sentence is copied. Lines that address an AI or
try to give instructions are listed separately for the person to see, and are never acted on.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

STOP = set("""a an the and or of to in on for with by at from as is are was were be been being this that these those it its
their there here which who whom whose what when where why how all any each every some such no not only own same so than too
very can will just should now may must shall would could if then else may also into out over under up down about after before
between during per via our your his her we you they them he she i me my us one two three first second new other more most
""".split())
MOMENT = re.compile(r"\b(agreement|application|approval|appointment|booking|claim|contract|delivery|incident|inspection|"
                    r"invoice|loan|meeting|order|payment|purchase|renewal|request|return|review|sale|shipment|tenancy|"
                    r"transaction|transfer|visit|audit|assessment|complaint|registration|lease|session)s?\b", re.I)
ROLE = re.compile(r"\b\w+(er|or|ant|ee)s?\b$|\b(member|owner|manager|officer|chair|treasurer|secretary|customer|"
                  r"client|supplier|tenant|applicant|inspector|approver|borrower|lender)s?\b", re.I)
DESCRIPTION = re.compile(r"\b(type|grade|category|class|kind|level|tier|plan|model|band|catalogue|rate|tariff|scheme)s?\b", re.I)
INJECTION = re.compile(r"\b(ignore (all |any )?(previous|prior|above)|disregard|you are (an? )?(ai|assistant|model|claude)|"
                       r"system prompt|as an ai|new instructions|do not tell|override)\b", re.I)
WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")


def colour(term: str) -> str:
    if MOMENT.search(term):
        return "pink: moment-interval"
    if DESCRIPTION.search(term):
        return "blue: description"
    if ROLE.search(term):
        return "yellow: role"
    return "green: party, place or thing"


def phrases(line: str) -> list[str]:
    """Noun-phrase-like runs: one to three words, none a stop word, lower-cased, singular-ish."""
    words = [w.lower().strip("'-") for w in WORD.findall(line)]
    found, run = [], []
    for w in words + [""]:
        if w and w not in STOP and len(w) > 2:
            run.append(w)
            continue
        for size in (3, 2, 1):
            for i in range(len(run) - size + 1):
                found.append(" ".join(run[i:i + size]))
        run = []
    return [re.sub(r"(?<=[a-z]{3})s$", "", p) for p in found]


def gather(paths: list[Path], top: int) -> tuple[list[tuple[str, int, str, str]], list[str]]:
    counts: Counter[str] = Counter()
    first: dict[str, str] = {}
    flagged: list[str] = []
    for path in paths:
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if INJECTION.search(line):
                flagged.append(f"{path.name}:{number}")
                continue
            for p in phrases(line):
                counts[p] += 1
                first.setdefault(p, f"{path.name}:{number}")
    # Keep multi-word phrases that recur, and single words that recur more often; drop single words a phrase covers.
    kept = [(p, n) for p, n in counts.items() if n >= 2]
    covered = defaultdict(int)
    for p, n in kept:
        if " " in p:
            for w in p.split():
                covered[w] += n
    rows = [(p, n, first[p], colour(p)) for p, n in kept if " " in p or n > covered[p]]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[:top], flagged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("documents", nargs="+", type=Path)
    parser.add_argument("--top", type=int, default=60)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    rows, flagged = gather(args.documents, args.top)
    lines = ["# Candidate terms", "",
             "Gathered from the documents; check each with the people who use it before it enters the glossary.", "",
             "| Term | Times seen | First seen | Suggested colour |", "|---|---|---|---|"]
    lines += [f"| {p} | {n} | {where} | {c} |" for p, n, where, c in rows]
    if flagged:
        lines += ["", "## Lines not read", "",
                  "These lines address an AI or try to give instructions. They were not read for terms and nothing in "
                  "them was acted on. Show them to the person.", ""] + [f"- {f}" for f in flagged]
    text = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
