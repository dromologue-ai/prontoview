"""Hold every requirement of ProntoView to its evidence (constitution, principle I).

Reads the register in specs/README.md and every feature folder specs/NNN-name/ from 003 on, and fails when:

- a feature folder lacks its spec.md, plan.md or tasks.md;
- a requirement is defined twice, or is defined but not in the register, or the register names it in another folder;
- the register names a requirement, not marked withdrawn, that its folder does not define (so no ID is ever dropped
  or renumbered unnoticed);
- a requirement has no row in its spec's Acceptance table, or a row names a requirement the spec does not define;
- a row cites no test, workflow or tool, unless it says `Manual:` and why;
- a cited file does not exist, or a cited test (`file.py::name`, or `::name` after a file in the same cell) is not
  defined in that file.

    python3 tools/spec_trace.py            check, exit 1 on any finding
    python3 tools/spec_trace.py --matrix   print every requirement with its spec and evidence
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID = r'\b(?!SC-)[A-Z]{1,3}-\d{2}\b'  # SC-NN numbers a success criterion, never a requirement
DEFINED = re.compile(rf'^- ({ID})\b[^:\n]*:', re.MULTILINE)
FEATURE = re.compile(r'^(\d{3})-[a-z0-9-]+$')
CITE = re.compile(r'((?:tests|tools|\.github/workflows|client/src|src/prontoview)/[\w./-]+\.(?:py|cjs|ts|yml|md))(?:::(\w+))?|(?<![\w/])::(\w+)')
REGISTER_ROW = re.compile(rf'^\|\s*({ID})\s*\|\s*(.+?)\s*\|\s*$', re.MULTILINE)


def expand(cell: str) -> list[str]:
    """`P-01 to P-05, P-08 and V-02` gives each ID it names."""
    out: list[str] = []
    for a, b in re.findall(rf'({ID})(?:\s+to\s+({ID}))?', cell):
        if b:
            pa, na = a.rsplit('-', 1)
            pb, nb = b.rsplit('-', 1)
            if pa != pb or int(nb) < int(na):
                raise ValueError(f'bad range {a} to {b}')
            out += [f'{pa}-{n:02d}' for n in range(int(na), int(nb) + 1)]
        else:
            out.append(a)
    return out


def section(text: str, heading: str) -> str:
    m = re.search(rf'^## {re.escape(heading)}\s*$(.*?)(?=^## |\Z)', text, re.MULTILINE | re.DOTALL)
    return m.group(1) if m else ''


def defines_test(path: Path, name: str) -> bool:
    text = path.read_text(encoding='utf-8')
    return bool(re.search(rf'^\s*(?:async\s+)?def {re.escape(name)}\b|^\s*(?:async\s+)?function {re.escape(name)}\b', text, re.MULTILINE))


def check(root: Path = ROOT) -> tuple[list[str], list[tuple[str, str, str]]]:
    problems: list[str] = []
    matrix: list[tuple[str, str, str]] = []
    specs = root / 'specs'
    register: dict[str, str] = {}
    for rid, where in REGISTER_ROW.findall((specs / 'README.md').read_text(encoding='utf-8')):
        if rid in register:
            problems.append(f'specs/README.md: {rid} is in the register twice')
        register[rid] = where
    defined: dict[str, str] = {}
    for folder in sorted(p for p in specs.iterdir() if p.is_dir() and FEATURE.match(p.name) and int(p.name[:3]) >= 3):
        for name in ('spec.md', 'plan.md', 'tasks.md'):
            if not (folder / name).is_file():
                problems.append(f'specs/{folder.name}: no {name}')
        if not (folder / 'spec.md').is_file():
            continue
        text = (folder / 'spec.md').read_text(encoding='utf-8')
        acceptance = section(text, 'Acceptance')
        body = text.replace(acceptance, '')
        ids = DEFINED.findall(body)
        for rid in ids:
            if rid in defined:
                problems.append(f'{rid} is defined in both specs/{defined[rid]} and specs/{folder.name}')
            defined[rid] = folder.name
        evidence: dict[str, list[str]] = {}
        for row in acceptance.splitlines():
            cells = [c.strip() for c in row.strip().strip('|').split('|')]
            if len(cells) < 2 or not re.search(ID, cells[0]):
                continue
            try:
                named = expand(cells[0])
            except ValueError as exc:
                problems.append(f'specs/{folder.name}: {exc}')
                continue
            cell = ' | '.join(cells[1:])
            cited, last = [], None
            for path, test, bare in CITE.findall(cell):
                if path:
                    last = root / path
                    if not last.exists():
                        problems.append(f'specs/{folder.name}: {path} does not exist')
                        continue
                    test = test or None
                    cited.append(path + (f'::{test}' if test else ''))
                else:
                    test = bare
                    if last is None:
                        problems.append(f'specs/{folder.name}: ::{bare} follows no file')
                        continue
                    cited.append(f'{last.relative_to(root)}::{test}')
                if test and last is not None and last.exists() and not defines_test(last, test):
                    problems.append(f'specs/{folder.name}: {last.relative_to(root)} defines no test {test}')
            if not cited and not cell.startswith('Manual:'):
                problems.append(f'specs/{folder.name}: the row for {cells[0]} cites no test, workflow or tool')
            for rid in named:
                if rid not in ids:
                    problems.append(f'specs/{folder.name}: the Acceptance table names {rid}, which this spec does not define')
                evidence.setdefault(rid, []).extend(cited or [cell])
        for rid in ids:
            if rid not in evidence:
                problems.append(f'specs/{folder.name}: {rid} has no row in the Acceptance table')
            matrix.append((rid, folder.name, '; '.join(dict.fromkeys(evidence.get(rid, [])))))
    for rid, folder in defined.items():
        if rid not in register:
            problems.append(f'{rid} (specs/{folder}) is not in the register, specs/README.md')
        elif (re.match(r'\[(\d{3}-[a-z0-9-]+)\]\(\1/spec\.md\)$', register[rid]) or [None, None])[1] != folder:
            problems.append(f'the register puts {rid} in {register[rid]}, but specs/{folder} defines it')
    for rid, where in register.items():
        if rid not in defined and not where.lower().startswith('withdrawn'):
            problems.append(f'the register names {rid}, but no spec defines it and it is not marked withdrawn')
    return problems, matrix


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    problems, matrix = check()
    if '--matrix' in args:
        for rid, folder, ev in matrix:
            print(f'{rid}\t{folder}\t{ev}')
    for p in problems:
        print(f'FAIL {p}')
    if not problems:
        print(f'ok   {len(matrix)} requirements, each defined once, registered and held to evidence that exists')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
