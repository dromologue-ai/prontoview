"""Change 071 (spec 012 R-16): the README's pictures show the page as it is, in light for a light reader and in dark for a
dark one; each says in words what it shows; and a change to the page's look cannot reach `main` with pictures of the
look before it."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

import pytest

from test_page import node_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import readme_pictures  # noqa: E402


def copy_of_the_repository(tmp_path: Path) -> Path:
    """The README, its pictures, their record and the look, in a folder of their own, to plant faults in."""
    root = tmp_path / 'repo'
    (root / 'docs').mkdir(parents=True)
    shutil.copy(ROOT / 'README.md', root / 'README.md')
    shutil.copytree(ROOT / 'docs/images', root / 'docs/images')
    for name in readme_pictures.LOOK:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, root / name)
    return root


def test_the_readme_shows_each_picture_in_light_and_dark_as_taken():
    assert readme_pictures.check() == []
    shown = readme_pictures.pictures_in((ROOT / 'README.md').read_text(encoding='utf-8'))
    assert [p['light'] for p in shown] == [f'docs/images/pantry-{n}.png' for n in readme_pictures.NAMES]
    assert all(p['dark'] == p['light'].replace('.png', '-dark.png') and p['alt'] for p in shown)


def test_each_planted_fault_is_found(tmp_path):
    root = copy_of_the_repository(tmp_path)
    readme = (root / 'README.md').read_text(encoding='utf-8')
    assert readme_pictures.check(root) == []

    def planted(text: str) -> list[str]:
        (root / 'README.md').write_text(text, encoding='utf-8')
        try:
            return readme_pictures.check(root)
        finally:
            (root / 'README.md').write_text(readme, encoding='utf-8')

    focus, focus_dark = 'docs/images/pantry-focus.png', 'docs/images/pantry-focus-dark.png'
    # A picture with no dark one, as the README had before this change.
    bare = readme.replace(
        f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="{focus_dark}">\n  <img src="{focus}" alt="A shift',
        '![A shift', 1)
    bare = bare.replace('its definition">\n</picture>', f'its definition]({focus})', 1)
    assert bare != readme
    assert f'{focus} has no dark picture for a reader whose GitHub is dark' in planted(bare)
    # The light and dark pictures swapped, so each reader sees the other's.
    swapped = readme.replace(f'srcset="{focus_dark}"', 'srcset="SWAP"').replace(f'src="{focus}"', f'src="{focus_dark}"')
    swapped = swapped.replace('srcset="SWAP"', f'srcset="{focus}"')
    found = planted(swapped)
    assert any(p.startswith(f'{focus_dark} is shown to light readers but its page is dark') for p in found)
    assert any(p.startswith(f'{focus} is shown to dark readers but its page is light') for p in found)
    # A picture with no words.
    assert f'{focus} has no words for a reader who cannot see it' in planted(readme.replace('alt="A shift', 'alt="" data-was="A shift', 1))
    # A picture named that does not exist.
    assert 'docs/images/pantry-gone.png is shown but does not exist' in planted(readme.replace(f'src="{focus}"', 'src="docs/images/pantry-gone.png"'))
    # The look changed after the pictures were taken: the fault this change was made for.
    css = root / 'src/prontoview/static/app.css'
    css.write_text(css.read_text(encoding='utf-8') + '\n.banner h1 { letter-spacing: 1px; }\n', encoding='utf-8')
    assert 'src/prontoview/static/app.css has changed since the pictures were taken: run tools/readme_pictures.py take' in readme_pictures.check(root)
    shutil.copy(ROOT / 'src/prontoview/static/app.css', css)
    # A picture replaced by hand, not by the tool.
    shutil.copy(root / 'docs/images/pantry-rules.png', root / focus)
    assert f'{focus} is not the picture tools/readme_pictures.py took' in readme_pictures.check(root)
    shutil.copy(ROOT / focus, root / focus)
    # No record of what the pictures were taken from.
    (root / 'docs/images/pictures.json').unlink()
    assert 'docs/images/pictures.json is missing: run tools/readme_pictures.py take' in readme_pictures.check(root)


def test_the_record_names_every_picture_shown_and_the_whole_look():
    record = json.loads((ROOT / 'docs/images/pictures.json').read_text())
    assert set(record['look']) == set(readme_pictures.LOOK)
    shown = readme_pictures.pictures_in((ROOT / 'README.md').read_text(encoding='utf-8'))
    assert set(record['pictures']) == {p[t] for p in shown for t in ('light', 'dark')}


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_the_tool_takes_every_picture_from_the_wizards_rota(tmp_path):
    taken = readme_pictures.take(tmp_path)
    assert sorted(p.name for p in taken) == sorted(f'pantry-{n}{s}.png' for n in readme_pictures.NAMES for s in ('', '-dark'))
    for path in taken:
        data = path.read_bytes()
        assert readme_pictures.png_size(data) == readme_pictures.SIZE
        brightness = readme_pictures.ground(data)
        if path.stem.endswith('-dark'):
            assert brightness <= readme_pictures.DARK_AT_MOST, path.name
        else:
            assert brightness >= readme_pictures.LIGHT_AT_LEAST, path.name
    assert not (tmp_path / 'pictures.json').exists()
