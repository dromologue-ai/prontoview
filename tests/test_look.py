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
         ('ink', 'plum-soft'),  # change 030: the list of changes waiting for approval
         ('green', 'raised'), ('red', 'raised'),  # change 083: the lines added and removed, before a change is submitted
         ('on-gold', 'gold-deep'), ('on-green-fill', 'green-fill')]  # change 069: the one action hovered, the data layer's focus


def tokens(block: str, side: str = 'light') -> dict[str, str]:
    """The colour tokens a block sets, on one side: a token written `light-dark(#light, #dark)` (change 069) gives the
    value for that side, and a token written as one colour gives it for both."""
    found = {}
    for name, value in re.findall(r'--([\w-]+):\s*(light-dark\(\s*#[0-9a-fA-F]{6}\s*,\s*#[0-9a-fA-F]{6}\s*\)|#[0-9a-fA-F]{6})', block):
        pair = re.findall(r'#[0-9a-fA-F]{6}', value)
        found[name] = pair[-1] if side == 'dark' else pair[0]
    return found


def luminance(hex_colour: str) -> float:
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def ratio(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def block(start: str) -> str:
    return CSS[CSS.index(start):CSS.index('}', CSS.index(start))]


def root(side: str = 'light') -> dict[str, str]:
    return tokens(block(':root {'), side)


def high_contrast(side: str = 'light') -> dict[str, str]:
    return {**root(side), **tokens(block('body.high-contrast {'), side)}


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
    high = high_contrast()
    for text, ground in PAIRS:
        assert ratio(high[text], high[ground]) >= 7 or text in ('on-gold', 'on-green-fill', 'on-band', 'on-band-muted', 'gold-ink', 'red', 'green'), (text, ground)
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
        # Skill-O's terms are named by addresses under its namespace, /ns#, which are never links (change 094).
        assert built.replace(f'https://{site}/ns#', '').count(site) == 1, site  # planted: any other address on these sites would count twice
    # ProntoView's own site, under prontoview.ai, is where the guides are pages (change 068): it is named once,
    # by the Build your own panel, and every other dromologue.ai address but the menu's and the vocabularies' is refused.
    assert built.count('https://prontoview.ai/') == 1
    assert not re.search(r'https://dromologue\.ai/(?!ns/)', built.replace("'https://dromologue.ai/'", '').replace('"https://dromologue.ai/"', ''))
    assert re.search(r'https://dromologue\.ai/(?!ns/)', 'x https://dromologue.ai/elsewhere/')  # planted
    ttl = tmp_path / 'a.ttl'
    ttl.write_text('<https://example.org/a> <http://www.w3.org/2000/01/rdf-schema#label> "A" .\n')
    planted = {'brand': 'Elsewhere', 'groups': [{'label': 'Go', 'links': [{'href': '/library', 'label': 'Skills'}]}]}
    assert Session({'a': ttl}, tmp_path / 'cache', read_only=True, frame=planted).frame is None
    assert '.brand-menu:hover .menu-panel' in CSS and '.menu-panel.sites' in CSS


# Change 069: a dark theme. The light look's tokens as they stood before it, which the light side must keep exactly.
LIGHT_BEFORE = {'bg': '#ffffff', 'surface': '#ffffff', 'raised': '#f6f5f3', 'rail': '#f8f5fa', 'line': '#e7e4e0',
                'line-strong': '#d4d0ca', 'ink': '#1d1b19', 'muted': '#55504a', 'faint': '#6f6962', 'gold': '#c2410c',
                'gold-ink': '#b23c0b', 'gold-soft': '#fdf1ea', 'on-gold': '#ffffff', 'plum': '#4a2660', 'plum-soft': '#efe7f3',
                'band': '#4a2660', 'on-band': '#ffffff', 'on-band-muted': '#efe7f3', 'green': '#2f7d4f', 'red': '#b42318',
                'term': '#2b2825', 'focus-ring': '#c2410c'}
HIGH_BEFORE = {'line': '#6b6b6b', 'line-strong': '#3d3d3d', 'muted': '#000000', 'faint': '#1f1f1f', 'ink': '#000000',
               'gold-ink': '#8a2e07', 'plum': '#33183f', 'term': '#000000', 'band': '#33183f'}
# The diagrams' light sheet and the notations' own colours, which keep their values in both themes (P-11), and shadows.
SHEET = re.compile(r'\.diagram-svg|\.diagram-zoom|\.heat-|--arc-')


def stray_colours(css: str) -> list[tuple[str, str]]:
    """Every colour written in the stylesheet outside a token, other than on the diagrams' sheet or in a shadow. Such a
    colour has one value for both themes, so it is how a light surface is left behind in dark."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    stray = []
    for selector, body in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
        if SHEET.search(selector):
            continue
        for declaration in body.split(';'):
            prop, _, value = declaration.partition(':')
            prop = prop.strip()
            if prop.startswith('--') or prop in ('box-shadow', 'text-shadow'):
                continue
            for colour in re.findall(r'#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|(?<![-\w])(?:white|black)\b', value):
                stray.append((selector.strip(), colour))
    return stray


def test_every_colour_token_has_a_light_and_a_dark_value_and_the_light_look_is_unchanged():
    written = dict(re.findall(r'--([\w-]+):\s*([^;]+);', block(':root {')))
    for name in LIGHT_BEFORE:
        assert written[name].startswith('light-dark('), name
    assert root() == {**root(), **LIGHT_BEFORE} and all(root()[k] == v for k, v in LIGHT_BEFORE.items())
    high = tokens(block('body.high-contrast {'))
    assert {k: high[k].lower() if len(high[k]) == 7 else high[k] for k in HIGH_BEFORE} == HIGH_BEFORE
    assert set(tokens(block('body.high-contrast {'), 'dark')) >= set(HIGH_BEFORE)


def test_the_page_follows_the_device_unless_a_theme_is_chosen():
    assert 'color-scheme: light dark;' in block(':root {')
    assert ':root[data-theme="light"] { color-scheme: light; }' in CSS
    assert ':root[data-theme="dark"] { color-scheme: dark; }' in CSS
    assert 'color-scheme: light;' not in block(':root {')


def failing_pairs(t: dict[str, str]) -> list[tuple[str, str]]:
    """The pairs of PAIRS under 4.5:1, and the focus ring and the selected line under 3:1 against the ground, which are not
    text but must still be seen (WCAG 2.2, 1.4.11)."""
    failing = [(text, ground) for text, ground in PAIRS if ratio(t[text], t[ground]) < 4.5]
    return failing + [(part, 'bg') for part in ('focus-ring', 'gold') if ratio(t[part], t['bg']) < 3]


def test_every_text_and_ground_pair_meets_aa_in_dark():
    t = root('dark')
    assert t != root() and t['bg'] != '#ffffff'
    assert failing_pairs(t) == [], [(a, b, round(ratio(t[a], t[b]), 2)) for a, b in failing_pairs(t)]


def test_high_contrast_stays_light_on_dark():
    high = high_contrast('dark')
    for text, ground in PAIRS:
        assert ratio(high[text], high[ground]) >= 7 or text in ('on-gold', 'on-green-fill', 'on-band', 'on-band-muted', 'gold-ink', 'red', 'green'), (text, ground)
        assert ratio(high[text], high[ground]) >= 4.5, (text, ground)
    assert high['ink'] == '#ffffff'


def test_no_colour_is_written_outside_the_tokens_but_on_the_diagrams_sheet():
    assert stray_colours(CSS) == []


def test_the_dark_checks_catch_a_failing_pair_and_a_stray_colour():
    """Planted defects: the light look's plum on the dark ground fails, and a panel given a white of its own is named."""
    assert ('plum', 'bg') in failing_pairs({**root('dark'), 'plum': LIGHT_BEFORE['plum']})
    # The two pairs the first review found failing: white on the light orange of a hovered action, and on the light green.
    assert ('on-gold', 'gold-deep') in failing_pairs({**root('dark'), 'gold-deep': root('dark')['gold-ink']})
    assert ('on-green-fill', 'green-fill') in failing_pairs({**root('dark'), 'green-fill': root('dark')['green']})
    assert ('focus-ring', 'bg') in failing_pairs({**root('dark'), 'focus-ring': '#4a2660'})
    assert stray_colours('.detail { background: #ffffff; color: var(--ink); }') == [('.detail', '#ffffff')]
    assert stray_colours('.detail { box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2); } .diagram-svg .dg-text { fill: #1d1b19; }') == []
    assert stray_colours('.ring-node.vowl { border: 2px solid #1d1b19; }') == [('.ring-node.vowl', '#1d1b19')]


def canvas_colours(source: str, name: str) -> list[str]:
    """The colours a constant in the client's TypeScript holds, written as fractions of one, as hex."""
    start = source.index(f'const {name}')
    body = source[start:source.index(';', start)]
    triples = re.findall(r'\[\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)', body)
    return ['#' + ''.join(f'{round(float(v) * 255):02x}' for v in t) for t in triples]


def test_the_canvas_colours_are_seen_in_dark():
    """The radial picture's dots and lines and the map's tiles are drawn on a canvas, out of the stylesheet's reach
    (change 069, found by the first review). In dark, every dot and line meets 3:1 against the picture's ground, and no
    tile is a light surface: each sits at 4.5:1 or more under the dark ink."""
    ring = (ROOT / 'client/src/ring.ts').read_text()
    tiles = (ROOT / 'client/src/map.ts').read_text()
    ground, ink = root('dark')['surface'], root('dark')['ink']
    for colour in canvas_colours(ring, 'DARK_COLOURS') + canvas_colours(ring, 'INK = [0.32, 0.3, 0.27, 1], DARK_INK')[1:]:
        assert ratio(colour, ground) >= 3, (colour, round(ratio(colour, ground), 2))
    assert canvas_colours(tiles, 'DARK_PALETTE') and all(ratio(c, ink) >= 4.5 for c in canvas_colours(tiles, 'DARK_PALETTE'))
    # Planted: the light theme's line ink and plum dot vanish on the dark ground, and its pale tiles are light surfaces.
    light_ring = canvas_colours(ring, 'COLOURS') + canvas_colours(ring, 'INK = [0.32, 0.3, 0.27, 1], DARK_INK')[:1]
    assert [c for c in light_ring if ratio(c, ground) < 3] == ['#4a2660', '#524c45']
    assert all(ratio(c, ink) < 4.5 for c in canvas_colours(tiles, 'PALETTE'))
    assert stray_colours('.x { color: white; }') == [('.x', 'white')]
