"""The conformance kit of the pinned contract, run against ProntoView (Pronto spec 023 V2-03; design: first release).

The fixtures' facts run everywhere, and the large fixture wherever `prontoview large` has written it, which continuous
integration does. The edits need an implementer's authoring service: ProntoView owns the contract (change 034), so they
run in Pronto's own checks with --pronto, and here only when a Pronto checkout is given."""
import copy
import json
import os
from pathlib import Path

import pytest

from prontoview import conformance
from prontoview.contract import Contract

from conftest import LARGE, PRONTO, pronto_available


def test_the_fixtures_show_what_the_kit_expects(pinned, tmp_path):
    report = conformance.run(cache=tmp_path, pinned=pinned)
    assert report['failures'] == []
    assert set(report['skipped']) == {s for s in report['skipped'] if s.startswith('large')}
    assert report['implementer'] and report['implementer'][0].startswith('edits')


def test_a_planted_wrong_expectation_is_caught(pinned, tmp_path):
    files = dict(pinned.files)
    kit = json.loads(files['kit/expectations.json'])
    kit['fixtures']['example']['node']['shapes'] = ['pronto:InventedShape']
    kit['fixtures']['base']['triples'] += 1
    files['kit/expectations.json'] = json.dumps(kit).encode()
    report = conformance.run(cache=tmp_path, pinned=Contract(pinned.version, files))
    assert {f['check'] for f in report['failures']} == {'fixture example node', 'fixture base triples'}


@pytest.mark.pronto
@pytest.mark.skipif(not pronto_available(), reason='needs a Pronto checkout (PRONTO_CHECKOUT)')
def test_every_kit_edit_goes_through_the_authoring_interface_with_the_recorded_outcome(pinned, tmp_path):
    report = conformance.run(pronto=PRONTO, cache=tmp_path, pinned=pinned)
    assert report['failures'] == []
    assert len(report['edits']) == len(pinned.expectations['edits'])
    assert any(not e['outcome']['accepted'] for e in report['edits'])
    # With Pronto, every pack is checked through its authoring interface (contract 1.2.0, V2-11), so none is pending.
    assert report['packs_pending'] == [] and len(pinned.expectations['packs']) >= 15


@pytest.mark.pronto
@pytest.mark.skipif(not pronto_available(), reason='needs a Pronto checkout (PRONTO_CHECKOUT)')
def test_a_planted_wrong_refusal_is_caught(pinned, tmp_path):
    files = dict(pinned.files)
    kit = json.loads(files['kit/expectations.json'])
    kit['edits'] = [e for e in kit['edits'] if not e['outcome']['accepted']][:1]
    kit['edits'][0]['outcome']['refusal'] = 'A refusal Pronto never gives'
    files['kit/expectations.json'] = json.dumps(kit).encode()
    report = conformance.run(pronto=PRONTO, cache=tmp_path, pinned=Contract(pinned.version, files))
    assert [f['check'] for f in report['failures']] == ['edit ' + kit['edits'][0]['name']]


@pytest.mark.large
@pytest.mark.skipif(not LARGE, reason='needs the large fixture (PRONTOVIEW_LARGE)')
def test_the_large_fixture_shows_what_the_kit_expects(pinned, tmp_path):
    report = conformance.run(large=Path(LARGE), cache=tmp_path, pinned=pinned)
    assert report['failures'] == []


@pytest.mark.pronto
@pytest.mark.skipif(not pronto_available(), reason='needs a Pronto checkout (PRONTO_CHECKOUT)')
def test_a_planted_wrong_pack_refusal_is_caught(pinned, tmp_path):
    files = dict(pinned.files)
    kit = json.loads(files['kit/expectations.json'])
    kit['edits'] = []
    red = next(name for name, pack in kit['packs'].items() if not pack['loads'])
    kit['packs'][red]['refusal'] = 'A refusal Pronto never gives'
    files['kit/expectations.json'] = json.dumps(kit).encode()
    report = conformance.run(pronto=PRONTO, cache=tmp_path, pinned=Contract(pinned.version, files))
    assert [f['check'] for f in report['failures']] == ['pack ' + red]
