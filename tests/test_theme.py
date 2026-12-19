"""Change 069: the page in light and dark (spec 005 P-10 and P-11), in a real browser. The page follows the device's
theme until the person chooses Light or Dark in the menu; the choice holds across a reload; every visible piece of text
on every view meets WCAG 2.2 AA against its ground, in both themes and in high contrast; the diagrams keep their light
sheet. Driven by tests/browser/theme.cjs, which runs where Node and Playwright are installed, as in CI."""
import json
import os
from pathlib import Path
import re
import subprocess
import threading

import pytest

from prontoview.server import Session, make_server
from prontoview.hosted import ReadOnlyViewer
from test_layers import shop  # noqa: F401, the fixture
from test_page import node_playwright
from test_site import FRAME, host

HERE = Path(__file__).resolve().parent
WHITE, INK = 'rgb(255, 255, 255)', 'rgb(29, 27, 25)'


def is_dark(colour: str) -> bool:
    return max(int(v) for v in re.findall(r'\d+', colour)[:3]) < 48


@pytest.fixture(scope='module')
def seen(pinned, tmp_path_factory):
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    tmp_path = tmp_path_factory.mktemp('theme')
    # A copy of the source that holds every VOWL element, so the marks file the page may write stays out of the repository.
    path = tmp_path / 'full.ttl'
    path.write_bytes((HERE / 'vowl/full.ttl').read_bytes())
    session = Session({'full.ttl': path}, tmp_path / 'cache', contract=pinned)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/theme.cjs'), url], capture_output=True, text=True, timeout=240,
                             env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()


def failures(views: dict) -> dict:
    assert all(v['checked'] > 0 for v in views.values()), {k: v['checked'] for k, v in views.items()}
    return {k: v['failures'] for k, v in views.items() if v['failures']}


def test_the_page_follows_a_dark_device_and_every_text_meets_aa(seen):
    dark = seen['dark']
    assert is_dark(dark['colours']['body']) and not is_dark(dark['colours']['ink']), dark['colours']
    assert dark['colours']['theme'] == ''
    assert failures(dark['views']) == {}


def test_the_scan_names_a_planted_dark_on_dark_heading(seen):
    """Planted defect: one heading in a grey too dark for the dark ground. The scan that passes the page must name it."""
    assert [f for f in seen['dark']['planted'] if f['element'].startswith('h1')], seen['dark']['planted']


def test_the_diagrams_keep_their_light_sheet_in_dark(seen):
    colours = seen['dark']['colours']
    assert colours['sheet'] == WHITE and colours['zoom'] == WHITE, colours


def test_high_contrast_holds_in_dark(seen):
    high = seen['dark']['highContrast']
    assert high['colours']['ink'] == WHITE and is_dark(high['colours']['body']), high['colours']
    assert failures(high['views']) == {}


def test_the_theme_is_chosen_in_the_menu_by_keyboard_and_kept(seen):
    assert seen['group'] == [['group', 'Theme']]
    assert seen['choices'] == [['Device', 'true'], ['Light', 'false'], ['Dark', 'false']]
    light = seen['light']
    assert light['colours']['body'] == WHITE and light['colours']['ink'] == INK and light['colours']['theme'] == 'light'
    assert light['menuOpen'], 'choosing a theme keeps the menu open, as high contrast does'
    assert light['reloaded'] == light['colours'] and light['kept'] == 'light'
    assert failures(light['views']) == {}


def test_device_hands_back_to_the_machine_and_a_stored_value_the_page_never_wrote_is_ignored(seen):
    device = seen['device']
    assert is_dark(device['colours']['body']) and device['colours']['theme'] == '' and device['kept'] is None
    assert is_dark(device['tampered']['body']) and device['tampered']['theme'] == '', device['tampered']


def test_a_light_device_sees_the_look_unchanged_and_may_choose_dark(seen):
    assert seen['lightDevice']['body'] == WHITE and seen['lightDevice']['ink'] == INK
    chosen = seen['darkChosen']
    assert is_dark(chosen['colours']['body']) and chosen['colours']['theme'] == 'dark'
    assert failures(chosen['views']) == {}
    assert seen['errors'] == []


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_a_hosted_data_source_is_read_in_dark_and_the_choice_stays_in_the_browser(shop):
    """The data layer's radial picture, its green focus and the read-only host's page, in dark with high contrast off
    and on: the first review found the focus's name at 1.84:1 here, which the view this test scans would have named."""
    viewer = ReadOnlyViewer({'shop': shop / 'shop.ttl', 'shop-data': shop / 'shop-data.ttl'}, shop / 'cache',
                            about={'shop-data': {'ontology': 'shop', 'title': 'Shop data'}}, frame=FRAME)
    server = host(viewer, 'secret')
    try:
        run = subprocess.run(['node', str(HERE / 'browser/theme-hosted.cjs'), f'http://127.0.0.1:{server.server_port}/pronto/viewer/',
                              'secret'], capture_output=True, text=True, timeout=240, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['layer'] == 'data' and seen['focusShown']
    assert failures(seen['views']) == {} and failures(seen['highContrast']) == {}
    assert seen['kept'] == ['light', 'light', WHITE]
    assert seen['methods'] == ['GET'] and seen['errors'] == []
