"""Change 023: ProntoView wears the Dromopronto look, and every text and ground pair it uses meets WCAG 2.2 AA (4.5:1)."""
from __future__ import annotations

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / 'src' / 'prontoview' / 'static' / 'app.css').read_text()
ROOT = Path(__file__).resolve().parents[1]

# Text on ground, as the stylesheet pairs them.
PAIRS = [('ink', 'bg'), ('muted', 'bg'), ('faint', 'bg'), ('muted', 'rail'), ('faint', 'rail'), ('ink', 'raised'),
         ('faint', 'raised'), ('gold-ink', 'bg'), ('gold-ink', 'gold-soft'), ('on-gold', 'gold'), ('plum', 'bg'),
         ('plum', 'plum-soft'), ('on-band', 'band'), ('on-band-muted', 'band'), ('red', 'bg'), ('green', 'bg'), ('term', 'bg'),
         ('ink', 'plum-soft')]  # change 030: the list of changes waiting for approval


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


def test_the_menu_is_prontoview_s_own_three_sites_and_a_host_frame_is_not_drawn(tmp_path):
    """Change 028 (the owner, 12 December 2026, 21:28): the viewer runs on people's own machines, so its menu offers only
    Dromopronto, Skill-O and dromologue.ai, and names no other site; a host's frame is accepted and not drawn."""
    import re
    from prontoview.server import Session
    source = (ROOT / 'client/src/main.ts').read_text()
    sites = source[source.index('export const SITES'):source.index('];', source.index('export const SITES'))]
    assert re.findall(r"href: '([^']+)'", sites) == ['https://dromopronto.ai/', 'https://skill-ontology.ai/', 'https://dromologue.ai/']
    built = (ROOT / 'src/prontoview/static/app.js').read_text()
    for site in ('dromopronto.ai', 'skill-ontology.ai'):
        assert built.count(site) == 1, site  # planted: any other address on these sites would count twice
    # ProntoView's own site, under dromologue.ai/prontoview/, is where the guides are pages (change 068): it is named once,
    # by the Build your own panel, and every other dromologue.ai address but the menu's and the vocabularies' is refused.
    assert built.count('https://dromologue.ai/prontoview/') == 1
    assert not re.search(r'https://dromologue\.ai/(?!ns/|prontoview/)', built.replace("'https://dromologue.ai/'", '').replace('"https://dromologue.ai/"', ''))
    assert re.search(r'https://dromologue\.ai/(?!ns/|prontoview/)', 'x https://dromologue.ai/elsewhere/')  # planted
    ttl = tmp_path / 'a.ttl'
    ttl.write_text('<https://example.org/a> <http://www.w3.org/2000/01/rdf-schema#label> "A" .\n')
    planted = {'brand': 'Elsewhere', 'groups': [{'label': 'Go', 'links': [{'href': '/library', 'label': 'Skills'}]}]}
    assert Session({'a': ttl}, tmp_path / 'cache', read_only=True, frame=planted).frame is None
    assert '.brand-menu:hover .menu-panel' in CSS and '.menu-panel.sites' in CSS
