"""The colours a host gives the page, so that it sits in the host's own site (change 103, spec 011 V-69 to V-71).

A host names up to seven things: the scheme it is drawn in, and the ground, the panels, the text, the lines, the bar and the
one accent, each as # and six hexadecimal digits. Every other colour of the page's surfaces is worked out from those, and
moved towards the text until it can be read. A pair that WCAG 2.2 AA would fail is refused and named. What carries meaning,
such as the colours of VOWL, of the archetypes and of the status marks, and the white sheet everything is drawn on, is never touched.
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

SCHEMES = ('light', 'dark')
COLOUR = re.compile(r'#[0-9a-fA-F]{6}')
# What a host may name, with the stylesheet's token that gives its value where the host leaves it out.
PARTS = {'ground': 'bg', 'panel': 'surface', 'text': 'ink', 'line': 'line', 'bar': 'band', 'accent': 'gold-ink'}
# The stylesheet's own values of those, and of the two status marks, which a host's ground must leave readable;
# tests/test_host_look.py holds them to app.css.
OWN = {
    'light': {'ground': '#ffffff', 'panel': '#ffffff', 'text': '#1d1b19', 'line': '#e7e4e0', 'bar': '#4a2660', 'accent': '#b23c0b',
              'green': '#2f7d4f', 'red': '#b42318'},
    'dark': {'ground': '#17151a', 'panel': '#1c1a20', 'text': '#ece8f1', 'line': '#38343d', 'bar': '#4a2660', 'accent': '#ff9a5c',
             'green': '#7fd09c', 'red': '#ff8f84'},
}
STATUS = {'green': "ProntoView's mark for what passes", 'red': "ProntoView's mark for what fails"}
WHITE, BLACK = '#ffffff', '#000000'
SHEET_INK, SHEET_GREY = '#1d1b19', '#f6f5f3'    # the ink of what is drawn, and the deepest grey its accent is written on
AA = 4.5


def _rgb(colour: str) -> tuple[int, ...]:
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def luminance(colour: str) -> float:
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 255 for v in _rgb(colour)))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    """The contrast of two colours, from 1 to 21 (WCAG 2.2)."""
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _mix(start: str, towards: str, share: float) -> str:
    return '#' + ''.join(f'{round(a + (b - a) * share):02x}' for a, b in zip(_rgb(start), _rgb(towards)))


def _tint(panel: str, towards: str, share: float, texts: list[str]) -> str:
    """The panel, tinted by at most `share`, as far as every one of `texts` can still be read on it."""
    for step in range(20, 0, -1):
        tint = _mix(panel, towards, share * step / 20)
        if all(ratio(t, tint) >= AA for t in texts):
            return tint
    return panel


def _quieter(text: str, ground: str, share: float, grounds: list[str]) -> str:
    """The text, faded towards the ground by at most `share`, as far as it can still be read on every one of `grounds`."""
    for step in range(20, 0, -1):
        faded = _mix(text, ground, share * step / 20)
        if all(ratio(faded, g) >= AA for g in grounds):
            return faded
    return text


def _on(fill: str) -> str:
    """White or black, whichever reads better on the fill: one of them always meets AA."""
    return max((WHITE, BLACK), key=lambda ink: ratio(ink, fill))


def _checked(look: dict) -> tuple[str, dict[str, str]]:
    if not isinstance(look, dict):
        raise ValueError('look is a dictionary of a scheme and colours')
    for name in look:
        if name != 'scheme' and name not in PARTS:
            raise ValueError(f'look has no {name!r}: it takes scheme, {", ".join(PARTS)}')
    scheme = look.get('scheme')
    if scheme not in SCHEMES:
        raise ValueError(f"look needs a scheme, 'light' or 'dark', not {scheme!r}")
    given = {name: colour for name, colour in look.items() if name != 'scheme'}
    for name, colour in given.items():
        if not isinstance(colour, str) or not COLOUR.fullmatch(colour):
            raise ValueError(f'look: {name} is written as # and six hexadecimal digits, such as #2a6f97, not {colour!r}')
    return scheme, {name: colour.lower() for name, colour in given.items()}


def _refuse_unreadable(scheme: str, given: dict[str, str], own: dict[str, str], c: dict[str, str]):
    def said(name: str) -> str:
        return f'{STATUS[name]} ({own[name]})' if name in STATUS else f'{name} ({c[name]})' if name in given else f"{name} ({c[name]}, the {scheme} scheme's own)"
    if ratio(c['text'], c['ground']) >= AA and (luminance(c['text']) > luminance(c['ground'])) != (scheme == 'dark'):
        raise ValueError(f"look: the scheme is {scheme!r}, and {said('text')} on {said('ground')} is a "
                         f"{'light' if scheme == 'dark' else 'dark'} one")
    failing = []
    for name in ('text', 'accent', 'green', 'red'):
        for ground in ('ground', 'panel'):
            r = ratio(own[name] if name in STATUS else c[name], c[ground])
            if r < AA:
                failing.append(f'{said(name)} on {said(ground)} is {int(r * 100) / 100}:1')
    if failing:
        raise ValueError('look: ' + '; '.join(failing) + f'. WCAG 2.2 AA asks for at least {AA}:1')


def dress(look: dict | None) -> dict | None:
    """What the page is told of a host's look: its scheme, and a value for each token of the stylesheet it changes. None
    when no look is given. ValueError, in words for the host, when it cannot be worn."""
    if look is None:
        return None
    scheme, given = _checked(look)
    own = OWN[scheme]
    c = {**own, **given}
    _refuse_unreadable(scheme, given, own, c)
    tokens: dict[str, str] = {}
    if given.keys() - {'bar'}:
        ground, panel, text, line, accent = (c[n] for n in ('ground', 'panel', 'text', 'line', 'accent'))
        # The accent and the status marks are written on these too, so each is tinted only as far as all can be read.
        read = [text, accent, own['green'], own['red']]
        raised, hover = _tint(panel, text, 0.06, read), _tint(panel, text, 0.1, read)
        soft = _tint(panel, accent, 0.16, read)
        under = [ground, panel, raised, hover, soft]
        faint = _quieter(text, ground, 0.4, under)
        on_accent = _on(accent)
        deep = next(d for d in (_mix(accent, BLACK, step / 20) for step in range(21)) if ratio(d, SHEET_GREY) >= AA)
        tokens |= {
            'bg': ground, 'surface': panel, 'raised': raised, 'rail': panel, 'hover': hover,
            'ink': text, 'term': text, 'muted': _quieter(text, ground, 0.22, under), 'faint': faint,
            'line': line, 'line-strong': _mix(line, text, 0.25), 'tree-line': line, 'ring-line': _mix(line, text, 0.25),
            'gold': accent, 'gold-ink': accent, 'gold-soft': soft, 'focus-ring': accent, 'on-gold': on_accent,
            'gold-deep': _mix(accent, BLACK if on_accent == WHITE else WHITE, 0.15), 'notice-line': _mix(panel, accent, 0.4),
            # One accent: what ProntoView draws in plum beside its orange is drawn in the accent.
            'plum': accent, 'plum-soft': soft, 'map-label-bg': panel + 'e6', 'glow': accent + '40',
            # What is drawn is drawn on white, so the accent is deepened there until it can be read, on the sheet and its greys.
            'look-sheet-accent': deep,
            **{f'look-tile-{i}': _tint(WHITE, towards, share, [SHEET_INK, deep]) for i, (towards, share) in enumerate(
                [(deep, 0.14), (SHEET_INK, 0.06), (SHEET_INK, 0.03), (deep, 0.22), (deep, 0.07), (SHEET_INK, 0.1)], 1)},
        }
    if 'bar' in given:
        bar = given['bar']
        on_bar = c['text'] if ratio(c['text'], bar) >= AA else _on(bar)
        tokens |= {
            'band': bar, 'band-deep': _tint(bar, on_bar, 0.12, [on_bar]), 'on-band': on_bar, 'on-band-muted': _quieter(on_bar, bar, 0.15, [bar]),
            'on-band-rule': _mix(bar, on_bar, 0.25), 'on-band-line': _mix(bar, on_bar, 0.45), 'on-band-faint': _mix(bar, on_bar, 0.55),
            'on-band-wash': _tint(bar, on_bar, 0.12, [on_bar]),
        }
    if given:
        # The bar may be the colour of the page under it, so a line parts them, and what is pressed in a panel wears the accent.
        accent = tokens.get('gold', c['accent'])
        tokens |= {'look-bar-line': c['line'], 'look-pressed': accent, 'look-on-pressed': _on(accent)}
    return {'scheme': scheme, 'tokens': tokens}


def page(dressed: dict | None) -> str:
    """The page itself, with no token, and with the look in it where there is one, so that it is worn from the start."""
    written = (Path(__file__).resolve().parent / 'static' / 'index.html').read_text(encoding='utf-8').replace('{{token}}', '')
    if dressed is None:
        return written
    mark = '<meta name="prontoview-token" content="">'
    told = escape(json.dumps(dressed, separators=(',', ':')))
    return written.replace(mark, f'{mark}\n<meta name="prontoview-look" content="{told}">')
