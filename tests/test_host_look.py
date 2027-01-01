"""Change 103: a host gives the page its own colours (spec 011 V-69 to V-71). Judged by working the colours out, and in a real
browser on a host that runs the reading code and on a published site, with every piece of text on every view measured."""
from __future__ import annotations

import json
import os
from pathlib import Path
import random
import re
import subprocess

import pytest

from prontoview import cli
from prontoview.hosted import ReadOnlyViewer
from prontoview.look import OWN, PARTS, dress, page, ratio
from prontoview.publish import PublishError, publish
from prontoview.server import STATIC
from test_arrival import site
from test_layers import shop  # noqa: F401, the fixture
from test_look import CSS, PAIRS, SHEET, block, failing_pairs, root
from test_page import node_playwright
from test_theme import WHITE, failures

HERE = Path(__file__).resolve().parent
GOLD = {'scheme': 'dark', 'ground': '#0b0b0c', 'panel': '#131315', 'text': '#f3eee4', 'line': '#2c2a27', 'bar': '#0b0b0c', 'accent': '#c49a45'}
PAPER = {'scheme': 'light', 'ground': '#faf7f0', 'panel': '#ffffff', 'text': '#10233a', 'line': '#d8d2c4', 'bar': '#e8f0f4', 'accent': '#0b5c7a'}
# The pairs of test_look.py, and those on the panels and the tints, which a host may colour apart from the ground.
EVERY = PAIRS + [(t, g) for t in ('ink', 'term', 'muted', 'faint', 'gold-ink', 'plum', 'red', 'green')
                 for g in ('bg', 'surface', 'raised', 'rail', 'hover', 'gold-soft', 'plum-soft')] + [
    ('on-band', 'band-deep'), ('on-band', 'on-band-wash'), ('look-on-pressed', 'look-pressed'),
    ('look-sheet-accent', 'sheet')] + [(t, f'look-tile-{i}') for t in ('sheet-ink', 'look-sheet-accent') for i in range(1, 7)]


def worn(look: dict) -> dict[str, str]:
    return {**root(look['scheme']), **dress(look)['tokens']}


def unreadable(look: dict) -> list:
    """The pairs under AA that the look had a hand in: two colours that are both ProntoView's own are test_look.py's to judge."""
    t, own = worn(look), root(look['scheme'])
    return [(a, b, round(ratio(t[a], t[b]), 2)) for a, b in EVERY if a in t and b in t and ratio(t[a], t[b]) < 4.5
            and (t[a], t[b]) != (own.get(a), own.get(b))]


def test_what_is_left_out_is_the_stylesheets_own_value():
    for side, own in OWN.items():
        t = root(side)
        assert own == {**{part: t[token] for part, token in PARTS.items()}, 'green': t['green'], 'red': t['red']}, side


def test_every_pair_the_page_draws_can_be_read_in_any_look_that_is_taken():
    assert unreadable(GOLD) == [] == unreadable(PAPER) and failing_pairs(worn(GOLD)) == []
    # Thousands of looks drawn at random: each is refused, or every pair worked out from it meets AA.
    draw = random.Random(103)
    taken = refused = 0
    for _ in range(4000):
        scheme = draw.choice(('light', 'dark'))
        deep, pale = (lambda: draw.randrange(0, 90)), (lambda: draw.randrange(150, 256))
        back, front = (pale, deep) if scheme == 'light' else (deep, pale)
        made = {part: '#' + ''.join(f'{(front if part in ("text", "accent") else back)():02x}' for _ in range(3)) for part in PARTS}
        made['bar'] = f'#{draw.randrange(1 << 24):06x}'
        look = {'scheme': scheme, **{k: v for k, v in made.items() if draw.random() < 0.85}}
        try:
            dress(look)
        except ValueError:
            refused += 1
            continue
        taken += 1
        assert unreadable(look) == [], look
    assert taken > 300 and refused > 300, (taken, refused)


@pytest.mark.parametrize('change, said', [
    ({'text': '#555555'}, ['text (#555555) on ground (#0b0b0c)', 'text (#555555) on panel (#131315)', '4.5:1']),
    ({'accent': '#5a3a10'}, ['accent (#5a3a10) on ground (#0b0b0c)']),
    ({'panel': '#8a8a8a'}, ['text (#f3eee4) on panel (#8a8a8a)']),
    ({'ground': '#5c5c5c', 'panel': '#5c5c5c', 'text': '#ffffff', 'accent': '#ffffff'}, ["mark for what fails (#ff8f84) on ground (#5c5c5c)"]),
    ({'scheme': 'light'}, ["the scheme is 'light'", 'is a dark one'])])
def test_a_pair_that_cannot_be_read_is_refused_and_named(change, said, tmp_path, shop):  # noqa: F811
    wrong = {**GOLD, **change}
    for attempt, error in ((lambda: ReadOnlyViewer({'shop': shop / 'shop.ttl'}, tmp_path / 'cache', look=wrong), ValueError),
                           (lambda: publish(tmp_path / 'out', [f'shop={shop / "shop.ttl"}'], look=wrong), PublishError)):
        with pytest.raises(error) as told:
            attempt()
        assert all(words in str(told.value) for words in said), str(told.value)
    assert not (tmp_path / 'out').exists()


def test_a_pair_just_under_the_line_is_refused_and_one_just_over_is_taken():
    assert ratio('#777777', '#ffffff') < 4.5 <= ratio('#767676', '#ffffff')
    with pytest.raises(ValueError, match=r'is 4\.47:1'):
        dress({'scheme': 'light', 'text': '#777777'})
    assert unreadable({'scheme': 'light', 'text': '#767676'}) == []


@pytest.mark.parametrize('wrong, said', [
    ({}, 'needs a scheme'), ({'bar': '#000000'}, 'needs a scheme'), ({'scheme': 'auto'}, 'needs a scheme'), ('dark', 'dictionary'),
    ({'scheme': 'dark', 'vowl-class': '#000000'}, "no 'vowl-class'"), ({'scheme': 'dark', 'bar': 'black'}, 'bar is written as'),
    ({'scheme': 'dark', 'bar': '#000'}, 'bar is written as'), ({'scheme': 'dark', 'bar': '#000000;}'}, 'bar is written as'),
    ({'scheme': 'dark', 'bar': '#000000\n'}, 'bar is written as'), ({'scheme': 'dark', 'bar': 0}, 'bar is written as')])
def test_anything_but_a_scheme_and_plain_colours_is_refused(wrong, said):
    with pytest.raises(ValueError, match=said):
        dress(wrong)


def test_with_no_look_nothing_changes(tmp_path, shop):  # noqa: F811
    plain = ReadOnlyViewer({'shop': shop / 'shop.ttl'}, tmp_path / 'cache')
    written = (STATIC / 'index.html').read_text()
    assert plain.page == page(None) == written.replace('{{token}}', '')
    assert 'look' not in plain.answer('api/session', {})[1]
    publish(tmp_path / 'out', [f'shop={shop / "shop.ttl"}'])
    assert (tmp_path / 'out/index.html').read_text() == plain.page.replace('content="">', 'content="">\n<meta name="prontoview-published" content="sources.json">')
    # A rule that reads a token of a look says what stands without one, or is only for a page that has one.
    css = re.sub(r':root\[data-look\][^}]*}', '', CSS)
    assert css != CSS and css.count('var(--look-') == len(re.findall(r'var\(--look-[\w-]+, (?:var\(--[\w-]+\)|transparent)\)', css)) > 0
    assert '--look-' not in block(':root {')


def test_a_look_names_no_colour_that_carries_meaning():
    """Each token a look may set is one the page's surfaces are drawn with; those of the notations, the archetypes, the
    status marks, the heat map and the sheet are not among them."""
    set_by_a_look = set(dress(GOLD)['tokens']) | set(dress(PAPER)['tokens'])
    assert not {t for t in set_by_a_look if t.startswith(('vowl', 'arc', 'green', 'red', 'sheet', 'remove', 'on-green'))}
    assert {t for t in set_by_a_look if not t.startswith('look-')} <= set(re.findall(r'--([\w-]+):', block(':root {')))
    # The bar alone leaves the page under it as it was.
    assert not {'bg', 'ink', 'gold', 'plum'} & set(dress({'scheme': 'dark', 'bar': '#0b0b0c'})['tokens'])
    assert dress({'scheme': 'dark'}) == {'scheme': 'dark', 'tokens': {}} and SHEET.search('.heat-0')


def test_the_command_publishes_a_look_and_refuses_one_that_cannot_be_read(tmp_path, shop, capsys):  # noqa: F811
    asked = ['publish', str(tmp_path / 'out'), '--source', f'shop={shop / "shop.ttl"}']
    given = [word for part, value in GOLD.items() for word in ('--look', f'{part}={value}')]
    assert cli.main(asked + given) == 0
    written = (tmp_path / 'out/index.html').read_text()
    assert written.count('prontoview-look') == 1 and '&quot;scheme&quot;:&quot;dark&quot;' in written and GOLD['accent'] in written
    with pytest.raises(SystemExit):
        cli.main(asked + ['--look', 'scheme=dark', '--look', 'accent=#222222'])
    assert 'accent (#222222) on ground' in capsys.readouterr().err


@pytest.fixture(scope='module')
def seen(tmp_path_factory):
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    folder = tmp_path_factory.mktemp('looks')
    terms, records = HERE / 'vowl/full.ttl', folder / 'records.ttl'
    records.write_text('''@prefix : <https://example.org/r#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> . :Item a owl:Class ; rdfs:label "Item" . :near a owl:ObjectProperty ; rdfs:label "near" .
''' + ''.join(f':i{n} a :Item ; rdfs:label "Item {n}" ; :near :i{(n + 1) % 9} .\n' for n in range(9)))
    sources, about = {'terms': terms, 'records': records}, {'records': {'title': 'Records', 'kind': 'data'}}
    hosts = {name: ReadOnlyViewer(sources, folder / 'cache', about=about, look=look, framing='same-origin')
             for name, look in (('gold', GOLD), ('paper', PAPER), ('plain', None))}
    publish(folder / 'out', [f'terms={terms}', f'records={records}'], about=['records=data'], look=GOLD)
    server, url = site(hosts)
    still, still_url = site(folder=folder / 'out')
    try:
        run = subprocess.run(['node', str(HERE / 'browser/look.cjs'), url, still_url, os.environ.get('PRONTOVIEW_LOOK_SHOTS', '')],
                             capture_output=True, text=True, timeout=280, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        for s in (server, still):
            s.shutdown(); s.server_close()


def rgb(colour: str) -> str:
    return 'rgb({}, {}, {})'.format(*(int(colour[i:i + 2], 16) for i in (1, 3, 5)))


def test_the_page_wears_the_hosts_colours_whatever_the_device_asks(seen):
    for name, look in (('gold', GOLD), ('paper', PAPER), ('published', GOLD)):
        surfaces = seen[name]['surfaces']
        assert {k: surfaces[k] for k in ('ground', 'text', 'bar')} == {k: rgb(look[k]) for k in ('ground', 'text', 'bar')}, name
        assert surfaces['scheme'] == look['scheme'] and surfaces['pressed'] == rgb(look['accent']) and surfaces['panel'] == rgb(look['panel'])


def test_every_text_on_every_view_meets_aa_in_a_look(seen):
    for name in ('gold', 'paper', 'published'):
        assert failures(seen[name]['views']) == {}, name
        assert failures(seen[name]['data']) == {}, name
    assert [f for f in seen['planted'] if f['element'].startswith('h2')], 'the scan names a planted heading too dark for its ground'


def test_no_surface_keeps_prontoviews_own_orange_or_plum(seen):
    for name in ('gold', 'paper', 'published'):
        assert seen[name]['left'] == [], name
    assert seen['plain']['left'], 'the same search names them on a page with no look'


def test_what_carries_meaning_is_drawn_as_it_is_without_a_look(seen):
    assert len(set(seen['plain']['meaning']['fills'].values())) >= 4 and seen['plain']['meaning']['sheet'] == 'rgb(255, 255, 255)'
    for name in ('gold', 'paper', 'published'):
        assert seen[name]['meaning']['fills'] == seen['plain']['meaning']['fills'] and seen[name]['meaning']['sheet'] == 'rgb(255, 255, 255)'
    # The status marks are those of the scheme the host names.
    assert seen['gold']['meaning']['status'] == [OWN['dark']['green'], OWN['dark']['red']] == seen['published']['meaning']['status']
    assert seen['paper']['meaning']['status'] == [OWN['light']['green'], OWN['light']['red']] == seen['plain']['meaning']['status']


def test_whatever_is_drawn_is_drawn_on_white(seen):
    """The diagram, the picture of the data and the map, read from the pixels of the page, in a dark look, a light one on a
    device that asks for dark, and the page's own dark theme."""
    assert seen['gold']['sheets'] == seen['paper']['sheets'] == seen['published']['sheets'] == seen['ownDark']['sheets'] \
        == {'diagram': WHITE, 'picture': WHITE, 'map': WHITE}
    assert seen['ownDark']['ground'] == rgb(root('dark')['bg']), 'the page round them stays dark'
    # Between the map's labels is a pale tile, never a dark one.
    for name in ('gold', 'paper', 'published', 'ownDark'):
        assert min(seen[name]['tile']) > 180, (name, seen[name]['tile'])


def test_a_person_who_chooses_the_other_theme_or_high_contrast_has_prontoviews_own(seen):
    told = seen['chosen']
    assert told['names'] == ['Site', 'Light', 'Dark'] and seen['plain']['names'] == ['Device', 'Light', 'Dark']
    light, high = told['light'], told['high']
    own = root('light')
    assert (light['ground'], light['text'], light['bar'], light['scheme']) == (rgb(own['bg']), rgb(own['ink']), rgb(own['band']), 'light')
    assert told['reloaded'] == light and told['back'] == seen['gold']['surfaces'] == told['highOff']
    assert high['text'] == 'rgb(255, 255, 255)' and high['bar'] == rgb('#33183f') and high['ground'] == rgb(root('dark')['bg'])
    assert failures(told['highViews']) == {}


def test_the_look_is_worn_from_the_start_and_only_colours_are_taken_from_it(seen):
    assert seen['early'] == rgb(GOLD['ground']), 'the published page is in the look before it has read a source'
    assert seen['tampered'] == {'bg': '', 'ink': '#f3eee4', 'image': 'none'}
    assert seen['errors'] == []


def test_with_no_look_the_page_follows_the_device_in_its_own_colours(seen):
    own = root('light')
    plain = seen['plain']['surfaces']
    assert (plain['ground'], plain['text'], plain['bar'], plain['pressed']) == tuple(rgb(own[t]) for t in ('bg', 'ink', 'band', 'band'))
    assert seen['plain']['style'] == '' and seen['plain']['barLine'].startswith('rgba(0, 0, 0, 0)')
