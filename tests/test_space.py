"""Change 093 (spec 005 V-58 to V-60): the view has the window, everything else is behind the bar's buttons, and a drawing
larger than its pane is moved about by scrolling. Judged in a real browser at three sizes, with planted defects."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

from prontoview.server import Session, make_server
from test_page import node_playwright

HERE = Path(__file__).parent


@pytest.fixture(scope='module')
def seen(tmp_path_factory):
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    # A copy, because the page keeps the view a person chose beside the source it opens.
    source = tmp_path_factory.mktemp('source') / 'deep.ttl'
    source.write_bytes((HERE / 'vowl/deep.ttl').read_bytes())
    session = Session({'deep': source}, tmp_path_factory.mktemp('cache'))
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/space.cjs'), url, os.environ.get('PRONTOVIEW_SPACE_SHOTS', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        told = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown()
        server.server_close()
    assert told['errors'] == []
    return told


@pytest.mark.parametrize('size, least', [('laptop', 0.93), ('small', 0.92), ('phone', 0.88)])
def test_the_view_has_the_window_and_the_page_never_scrolls(seen, size, least):
    told = seen['sizes'][size]
    assert told['share'] >= least and not told['scrolls'] and told['panels'] == 0 and told['outside'] == [], told
    assert told['planted'] < least   # the heading there was before, planted, is caught


def test_one_panel_opens_at_a_time_and_closes_by_escape_or_a_press_elsewhere(seen):
    panels = seen['panels']
    assert panels['one'] == ['about-panel'] and panels['two'] == ['view-panel'] == panels['kept']
    assert panels['escaped'] == {'panels': [], 'focus': 'view-toggle'} and panels['outside'] == []


def test_the_view_button_names_what_is_in_sight(seen):
    # The planted fault was found in a picture: an address that chose the links left the button saying Hierarchy.
    assert seen['named'] == ['Links \u00b7 VOWL diagram', 'Links \u00b7 UML', 'Hierarchy \u00b7 VOWL diagram']


def test_scrolling_moves_the_drawing_and_does_not_zoom_it(seen):
    assert seen['bars'] == [True, True] and seen['fitted']
    down, across, shift = seen['wheel'], seen['across'], seen['shift']
    assert down['y'] > 0 and down['x'] == 0 and down['size'] == pytest.approx(1)
    assert across['x'] > 0 and across['y'] == 0 and across['size'] == pytest.approx(1)
    assert shift['x'] > 0 and shift['y'] == 0
    assert seen['keys']['down']['y'] > 0 and seen['keys']['right']['x'] > 0
    assert seen['thumb']['x'] > 0 and seen['track']['x'] > 0
    assert not seen['lost']


def test_a_pinch_or_ctrl_and_a_scroll_zoom_where_the_person_points(seen):
    assert seen['zoom']['size'] == pytest.approx(1 / 1.5, abs=0.01) and seen['zoom']['drift'] < 1
    assert seen['pinch'] == pytest.approx(0.5, abs=0.1)


def test_the_map_moves_as_the_diagram_does_and_never_past_its_edge(seen):
    told = seen['map']
    assert told['still'] == [1, 0, 0] and told['larger'][0] == 1.5
    assert told['down'][0] == 1.5 and told['down'][2] < told['larger'][2] and told['fit'] == [1, 0, 0]


def test_the_details_stand_beside_the_view_only_while_wanted(seen):
    assert seen['details'] == {'start': False, 'chosen': True, 'back': 'details-toggle', 'stays': False, 'again': True, 'focus': 'detail'}
    assert seen['sheet']['below'] and seen['sheet']['drawing'] > 0.35 and seen['sheet']['details'] < 0.55
