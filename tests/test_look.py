"""Change 023: ProntoView wears the Dromopronto look, and every text and ground pair it uses meets WCAG 2.2 AA (4.5:1)."""
from __future__ import annotations

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / 'src' / 'prontoview' / 'static' / 'app.css').read_text()

# Text on ground, as the stylesheet pairs them.
PAIRS = [('ink', 'bg'), ('muted', 'bg'), ('faint', 'bg'), ('muted', 'rail'), ('faint', 'rail'), ('ink', 'raised'),
         ('faint', 'raised'), ('gold-ink', 'bg'), ('gold-ink', 'gold-soft'), ('on-gold', 'gold'), ('plum', 'bg'),
         ('plum', 'plum-soft'), ('on-band', 'band'), ('on-band-muted', 'band'), ('red', 'bg'), ('green', 'bg'), ('term', 'bg')]


def tokens(block: str) -> dict[str, str]:
    return dict(re.findall(r'--([\w-]+):\s*(#[0-9a-fA-F]{6})', block))


def luminance(hex_colour: str) -> float:
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def ratio(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def root() -> dict[str, str]:
    return tokens(CSS[CSS.index(':root {'):CSS.index('}', CSS.index(':root {'))])


def test_the_look_is_plum_led_on_white_with_the_sites_orange():
    t = root()
    assert t['bg'] == '#ffffff' and t['band'] == '#4a2660' and t['gold'] == '#c2410c' and t['plum'] == '#4a2660'
    assert 'color-scheme: light' in CSS and '--serif: var(--sans)' in CSS
    assert '.site-header { background: var(--band)' in CSS


def test_every_text_and_ground_pair_meets_aa():
    t = root()
    for text, ground in PAIRS:
        assert ratio(t[text], t[ground]) >= 4.5, (text, ground, round(ratio(t[text], t[ground]), 2))


def test_high_contrast_stays_dark_on_light():
    line = CSS[CSS.index('body.high-contrast {'):]
    high = {**root(), **tokens(line[:line.index('}')])}
    for text, ground in PAIRS:
        assert ratio(high[text], high[ground]) >= 7 or text in ('on-gold', 'on-band', 'on-band-muted', 'gold-ink', 'red', 'green'), (text, ground)
        assert ratio(high[text], high[ground]) >= 4.5, (text, ground)


def test_the_check_catches_a_failing_pair():
    """Planted defect: the earlier look's gold on white, and the light muted text it used, fail."""
    assert ratio('#b8923d', '#ffffff') < 4.5
    assert ratio('#d4b06a', '#ffffff') < 4.5


def test_the_host_frame_carries_its_menu_groups_logo_and_section_name_and_nothing_else():
    """Change 025: the host's menu in labelled groups, a paid link, a logo on its own site and the section's name."""
    from prontoview.server import clean_frame
    made = clean_frame({'brand': 'dromopronto', 'logo': '/mark-white.svg', 'section_label': 'Tools', 'script': '<b>',
                        'groups': [{'label': 'Starting', 'links': [{'href': '/library', 'label': 'Skills', 'onclick': 'x'}]},
                                   {'label': 'Connect', 'links': [{'href': '/tools/harness', 'label': 'Connect', 'paid': True}]},
                                   {'label': 'Empty', 'links': []}]})
    assert made['groups'] == [{'label': 'Starting', 'links': [{'href': '/library', 'label': 'Skills', 'current': False}]},
                              {'label': 'Connect', 'links': [{'href': '/tools/harness', 'label': 'Connect', 'current': False, 'paid': True}]}]
    assert made['logo'] == '/mark-white.svg' and made['section_label'] == 'Tools' and 'script' not in made
    # Planted: a logo from another site, or a protocol-relative one, is dropped.
    assert 'logo' not in clean_frame({'brand': 'x', 'logo': 'https://elsewhere.example/x.svg'})
    assert 'logo' not in clean_frame({'brand': 'x', 'logo': '//elsewhere.example/x.svg'})
    css = CSS
    assert '.brand-menu:hover .menu-panel' in css and '.sub-menu:focus-within .sub-panel' in css
