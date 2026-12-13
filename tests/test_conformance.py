"""The conformance kit of the pinned contract, run against ProntoView, and an implementer's edit cases run through it
(design: first release; change 036).

The fixtures' facts and the kit's declarations run everywhere, and the large fixture wherever `prontoview large` has
written it, which continuous integration does. An implementer's edit cases need its running authoring service: here
the reference implementer in tests/reference_service.py serves the kit's example vocabulary."""
import json
from pathlib import Path

import pytest

from prontoview import conformance
from prontoview.contract import Contract

from conftest import EDITS, LARGE


def test_the_fixtures_show_what_the_kit_expects(pinned, tmp_path):
    report = conformance.run(cache=tmp_path, pinned=pinned)
    assert report['failures'] == []
    assert set(report['skipped']) == {s for s in report['skipped'] if s.startswith('large')}
    assert report['implementer'] and report['implementer'][0].startswith('edits')


def test_a_planted_wrong_expectation_is_caught(pinned, tmp_path):
    files = dict(pinned.files)
    kit = json.loads(files['kit/expectations.json'])
    kit['fixtures']['example']['node']['shapes'] = ['shelf:InventedShape']
    kit['fixtures']['base']['triples'] += 1
    kit['declarations']['declarations/no-namespace']['reason'] = 'A reason ProntoView never gives'
    files['kit/expectations.json'] = json.dumps(kit).encode()
    report = conformance.run(cache=tmp_path, pinned=Contract(pinned.version, files))
    assert {f['check'] for f in report['failures']} == {'fixture example node', 'fixture base triples', 'declaration declarations/no-namespace'}


def test_an_implementers_edit_cases_go_through_this_viewer_with_their_outcomes(pinned, reference, tmp_path):
    report = conformance.run(service=reference.url, records=reference.root, edits=EDITS, cache=tmp_path, pinned=pinned)
    assert report['failures'] == [], report['failures']
    assert report['vocabulary']['name'] == 'shelf' and report['implementer'] == []
    assert len(report['edits']) == len(json.loads(EDITS.read_text())['edits'])
    assert any(not e['outcome']['accepted'] for e in report['edits'])


def test_a_planted_wrong_refusal_is_caught(pinned, reference, tmp_path):
    cases = json.loads(EDITS.read_text())
    cases['edits'] = [e for e in cases['edits'] if not e['outcome']['accepted']][:1]
    cases['edits'][0]['outcome']['refusal'] = 'A refusal the service never gives'
    planted = tmp_path / 'edits.json'
    planted.write_text(json.dumps(cases))
    report = conformance.run(service=reference.url, records=reference.root, edits=planted, cache=tmp_path / 'cache', pinned=pinned)
    assert [f['check'] for f in report['failures']] == ['edit ' + cases['edits'][0]['name']]


def test_a_service_whose_declaration_is_not_valid_fails(pinned, reference, tmp_path):
    reference.declaration = json.loads(pinned.files['kit/declarations/no-namespace.json'])
    report = conformance.run(service=reference.url, cache=tmp_path, pinned=pinned)
    assert [f['check'] for f in report['failures']] == ['service declaration'] and not report['passed']


@pytest.mark.large
@pytest.mark.skipif(not LARGE, reason='needs the large fixture (PRONTOVIEW_LARGE)')
def test_the_large_fixture_shows_what_the_kit_expects(pinned, tmp_path):
    report = conformance.run(large=Path(LARGE), cache=tmp_path, pinned=pinned)
    assert report['failures'] == []
