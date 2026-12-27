"""The budgets, measured (design: budgets). Every run measures the worked example; the large fixture is measured
where it is given, which continuous integration arranges. A planted budget shows the check can fail."""
from pathlib import Path

import pytest

from prontoview import bench

from conftest import LARGE


def test_the_example_is_within_every_budget(pinned, tmp_path):
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    result = bench.report(path, tmp_path / 'cache')
    assert result['over_budget'] == {}
    assert result['steps'] > 0 and result['searches'] > 0
    # Building an item's form and checking an item are measured too (spec 002 I-09).
    assert result['table_first_seconds'] is not None and result['table_p95_ms'] is not None and result['item_page_p95_ms'] is not None
    assert result['form_p95_ms'] is not None and result['item_check_p95_ms'] is not None and result['items_with_rules'] > 0


def test_a_form_or_check_budget_that_cannot_be_met_is_reported(pinned, tmp_path, monkeypatch):
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    monkeypatch.setitem(bench.BUDGETS, 'form_p95_ms', 0.0)
    monkeypatch.setitem(bench.BUDGETS, 'item_check_p95_ms', 0.0)
    assert {'form_p95_ms', 'item_check_p95_ms'} <= set(bench.report(path, tmp_path / 'cache')['over_budget'])


def test_a_data_reading_budget_that_cannot_be_met_is_reported(pinned, tmp_path, monkeypatch):
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    measures = {'table_first_seconds', 'table_p95_ms', 'item_page_p95_ms'}
    for measure in measures:
        monkeypatch.setitem(bench.BUDGETS, measure, -1.0)
    assert measures <= set(bench.report(path, tmp_path / 'cache')['over_budget'])


def test_a_budget_that_cannot_be_met_is_reported(pinned, tmp_path, monkeypatch):
    path = tmp_path / 'example.ttl'
    path.write_bytes(pinned.files['kit/fixtures/example.ttl'])
    monkeypatch.setitem(bench.BUDGETS, 'navigation_p95_ms', 0.0)
    assert 'navigation_p95_ms' in bench.report(path, tmp_path / 'cache')['over_budget']


@pytest.mark.large
@pytest.mark.skipif(not LARGE, reason='needs the large fixture (PRONTOVIEW_LARGE)')
def test_the_large_fixture_is_within_every_budget(tmp_path):
    result = bench.report(Path(LARGE), tmp_path / 'cache')
    print(result)
    assert result['over_budget'] == {}
