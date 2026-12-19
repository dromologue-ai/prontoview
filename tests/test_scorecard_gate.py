"""Change 070 (spec 012 R-15): the OpenSSF Scorecard result is held to a baseline, and the workflow that runs it is
hardened like every other."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import scorecard_gate  # noqa: E402

BASELINE = {'minimum_score': 6.0, 'checks': {'Pinned-Dependencies': 9, 'Token-Permissions': 10}}


def result(score=7.1, pinned=10, tokens=10, extra=()):
    checks = [{'name': 'Pinned-Dependencies', 'score': pinned, 'reason': 'all pinned'},
              {'name': 'Token-Permissions', 'score': tokens, 'reason': 'read-only | top level'}, *extra]
    return {'score': score, 'checks': checks}


def test_a_result_that_holds_the_baseline_passes_and_is_tabled():
    failures, table = scorecard_gate.judge(result(), BASELINE)
    assert failures == []
    assert table[0] == 'Aggregate score: **7.1** (minimum 6.0).'
    assert '| Token-Permissions | 10 | 10 | holds | read-only / top level |' in table


def test_each_planted_fall_is_named():
    """Planted defects: the aggregate below the minimum, a check below its floor, a check gone from the result."""
    assert scorecard_gate.judge(result(score=5.9), BASELINE)[0] == ['the aggregate score 5.9 is below the minimum 6.0']
    assert scorecard_gate.judge(result(pinned=8), BASELINE)[0] == ['Pinned-Dependencies scores 8, below its baseline 9']
    gone = {'score': 7, 'checks': [{'name': 'Pinned-Dependencies', 'score': 10}]}
    assert scorecard_gate.judge(gone, BASELINE)[0] == ['Token-Permissions is in the baseline but Scorecard did not report it']
    assert scorecard_gate.judge({'checks': []}, BASELINE)[0] == ['the result carries no aggregate score']


def test_a_check_scorecard_cannot_judge_is_reported_and_does_not_fail():
    failures, table = scorecard_gate.judge(result(tokens=-1), BASELINE)
    assert failures == [] and any('| Token-Permissions | -1 | 10 | not judged |' in row for row in table)


def test_the_command_fails_on_a_fall_and_writes_the_summary(tmp_path, capsys):
    (tmp_path / 'r.json').write_text(json.dumps(result(pinned=3)))
    (tmp_path / 'b.json').write_text(json.dumps(BASELINE))
    summary = tmp_path / 'summary.md'
    assert scorecard_gate.main([str(tmp_path / 'r.json'), str(tmp_path / 'b.json'), '--summary', str(summary)]) == 1
    assert '- FAIL: Pinned-Dependencies scores 3, below its baseline 9' in summary.read_text()
    (tmp_path / 'r.json').write_text(json.dumps(result()))
    assert scorecard_gate.main([str(tmp_path / 'r.json'), str(tmp_path / 'b.json')]) == 0


def test_the_workflow_runs_on_every_pull_request_publishes_nothing_and_gates_on_the_baseline():
    flow = yaml.safe_load((ROOT / '.github/workflows/scorecard.yml').read_text())
    triggers = flow[True]  # YAML reads the key `on` as true
    assert 'pull_request' in triggers and triggers['push'] == {'branches': ['main']}
    job = flow['jobs']['scorecard']
    assert job['permissions'] == {'contents': 'read', 'actions': 'read'}
    scorecard = next(s for s in job['steps'] if str(s.get('uses', '')).startswith('ossf/scorecard-action@'))
    assert scorecard['with']['publish_results'] is False and scorecard['with']['results_format'] == 'json'
    assert job['steps'][-1]['run'].startswith('python3 tools/scorecard_gate.py scorecard.json .github/scorecard-baseline.json')
    baseline = json.loads((ROOT / '.github/scorecard-baseline.json').read_text())
    assert set(baseline) == {'minimum_score', 'checks', 'default_branch_checks'}


def test_what_a_check_under_full_marks_found_is_listed():
    found = {'name': 'Dangerous-Workflow', 'score': 0, 'reason': 'detected',
             'details': ['Warn: untrusted code checkout: .github/workflows/x.yml:9'] + [f'Warn: {i}' for i in range(20)]}
    table = scorecard_gate.judge(result(extra=[found]), BASELINE)[1]
    assert '### Findings' in table and '**Dangerous-Workflow** (0):' in table
    assert '- Warn: untrusted code checkout: .github/workflows/x.yml:9' in table and '- and 6 more' in table
    assert not any(row.startswith('**Token-Permissions**') for row in table)  # full marks: nothing to list


def test_the_checks_only_main_reports_are_held_on_main_and_not_on_a_pull_request():
    """Change 071: Branch-Protection and its kind need the default branch. Planted: a fall in one on main is named; the
    same result on a pull request, which never reports it, is not held to it."""
    baseline = {**BASELINE, 'default_branch_checks': {'Branch-Protection': 4}}
    fallen = result(extra=[{'name': 'Branch-Protection', 'score': 3}])
    assert scorecard_gate.judge(fallen, baseline, 'push')[0] == ['Branch-Protection scores 3, below its baseline 4']
    assert scorecard_gate.judge(result(), baseline, 'pull_request')[0] == []
    assert scorecard_gate.judge(result(), baseline, 'schedule')[0] == ['Branch-Protection is in the baseline but Scorecard did not report it']


# Change 073: the two measured runs of change 071, a pull request's and main's after the merge. Scorecard judges SAST
# on a pull request by its configuration alone, and on main by whether the tool ran on the recent merged commits.
PR_RUN = {'Binary-Artifacts': 10, 'Dangerous-Workflow': 10, 'Dependency-Update-Tool': 10, 'Fuzzing': 0, 'License': 9,
          'Pinned-Dependencies': 10, 'SAST': 10, 'Security-Policy': 10, 'Token-Permissions': 10, 'Vulnerabilities': 10}
MAIN_RUN = {**PR_RUN, 'License': 10, 'SAST': 7, 'Branch-Protection': 4, 'CI-Tests': 10, 'CII-Best-Practices': 0,
            'Code-Review': 0, 'Contributors': 6, 'Maintained': 0, 'Signed-Releases': 0}


def measured(scores, **changed):
    return {'score': 6.3, 'checks': [{'name': n, 'score': s} for n, s in {**scores, **changed}.items()]}


def test_the_baseline_holds_both_measured_runs_and_each_is_held_where_it_is_measured():
    """Planted: SAST at main's 7 on a pull request, and SAST below 7 on main, are each named."""
    baseline = json.loads((ROOT / '.github/scorecard-baseline.json').read_text())
    assert scorecard_gate.judge(measured(PR_RUN), baseline, 'pull_request')[0] == []
    assert scorecard_gate.judge(measured(MAIN_RUN), baseline, 'push')[0] == []
    assert scorecard_gate.judge(measured(PR_RUN, SAST=7), baseline, 'pull_request')[0] == ['SAST scores 7, below its baseline 10']
    assert scorecard_gate.judge(measured(MAIN_RUN, SAST=6), baseline, 'push')[0] == ['SAST scores 6, below its baseline 7']
