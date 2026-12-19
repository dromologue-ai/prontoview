"""Hold the OpenSSF Scorecard result of a commit to a baseline (change 070, spec 012 R-15).

Scorecard reads a repository the way an adopter's security scanner does: how its workflows are written and pinned, what
its tokens may do, how its branches are protected, whether it has known vulnerabilities. The `scorecard` workflow runs
it on every pull request and push to main and hands its JSON result to this tool, which fails when the aggregate score
falls below the baseline's minimum or any check scores below its baseline. A check Scorecard cannot judge (score -1)
is reported and does not fail. The result is written as a Markdown table for the workflow's summary.

Some checks (Branch-Protection, Code-Review and others) need the default branch, so a run on a pull request does not
report them (change 071). The baseline holds them under `default_branch_checks`, which apply to every run but a pull
request's.

    python3 tools/scorecard_gate.py RESULT.json BASELINE.json [--event NAME] [--summary FILE]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def judge(result: dict, baseline: dict, event: str = 'pull_request') -> tuple[list[str], list[str]]:
    """The reasons the result fails the baseline, and a Markdown table of every check."""
    failures = []
    score = result.get('score')
    if not isinstance(score, (int, float)):
        return ['the result carries no aggregate score'], []
    minimum = baseline.get('minimum_score', 0)
    if score < minimum:
        failures.append(f'the aggregate score {score} is below the minimum {minimum}')
    floors = dict(baseline.get('checks', {}))
    if event != 'pull_request':
        floors.update(baseline.get('default_branch_checks', {}))
    seen = set()
    rows = ['| Check | Score | Baseline | Verdict | Reason |', '|---|---|---|---|---|']
    for check in sorted(result.get('checks', []), key=lambda c: c.get('name', '')):
        name, got = check.get('name', '?'), check.get('score', -1)
        seen.add(name)
        floor = floors.get(name)
        if got == -1:
            verdict = 'not judged'
        elif floor is not None and got < floor:
            verdict = 'below baseline'
            failures.append(f'{name} scores {got}, below its baseline {floor}')
        else:
            verdict = 'holds'
        reason = str(check.get('reason', '')).replace('|', '/').replace('\n', ' ')
        rows.append(f'| {name} | {got} | {"" if floor is None else floor} | {verdict} | {reason} |')
    for name in sorted(set(floors) - seen):
        failures.append(f'{name} is in the baseline but Scorecard did not report it')
    # What each check under full marks found, as a scanner's report lists its findings, so a reader of the run need not
    # fetch the artefact to see why.
    findings = []
    for check in sorted(result.get('checks', []), key=lambda c: c.get('name', '')):
        if check.get('score', -1) in (-1, 10) or not check.get('details'):
            continue
        findings += ['', f'**{check.get("name")}** ({check.get("score")}):']
        details = [str(d).replace('\n', ' ') for d in check['details']]
        findings += [f'- {d[:200]}' for d in details[:15]]
        if len(details) > 15:
            findings.append(f'- and {len(details) - 15} more')
    table = [f'Aggregate score: **{score}** (minimum {minimum}).', ''] + rows
    if findings:
        table += ['', '### Findings'] + findings
    return failures, table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('result', type=Path)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('--event', default='pull_request')
    parser.add_argument('--summary', type=Path)
    args = parser.parse_args(argv)
    failures, table = judge(json.loads(args.result.read_text()), json.loads(args.baseline.read_text()), args.event)
    text = '\n'.join(['## OpenSSF Scorecard', ''] + table + [''] + [f'- FAIL: {f}' for f in failures]) + '\n'
    if args.summary:
        with args.summary.open('a') as out:
            out.write(text)
    print(text)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
