"""Copy the site's three typefaces from the pinned @fontsource packages into the page's static files, with the SIL Open
Font Licence they are under, so the page shows the dromologue.ai type and loads nothing from elsewhere.

Writes src/prontoview/static/fonts.css (the licence, then one @font-face per file) and the .woff2 files beside it.
Run after changing the pinned font packages in client/package.json: `python tools/fonts.py`."""
from __future__ import annotations

from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / 'client/node_modules/@fontsource'
STATIC = ROOT / 'src/prontoview/static'
# (package, family, weight, style)
FACES = (('newsreader', 'Newsreader', 400, 'normal'), ('newsreader', 'Newsreader', 500, 'normal'), ('newsreader', 'Newsreader', 400, 'italic'),
         ('ibm-plex-sans', 'IBM Plex Sans', 400, 'normal'), ('ibm-plex-sans', 'IBM Plex Sans', 500, 'normal'),
         ('ibm-plex-mono', 'IBM Plex Mono', 400, 'normal'), ('ibm-plex-mono', 'IBM Plex Mono', 500, 'normal'))


def main() -> None:
    for old in STATIC.glob('*.woff2'):
        old.unlink()
    notices, rules = [], []
    for package in sorted({p for p, *_ in FACES}):
        meta = json.loads((PACKAGES / package / 'package.json').read_text())
        licence = (PACKAGES / package / 'LICENSE').read_text().replace('*/', '* /')
        notices.append(f'{meta["name"]} {meta["version"]}\n\n{licence.strip()}')
    for package, family, weight, style in FACES:
        name = f'{package}-latin-{weight}-{style}.woff2'
        shutil.copyfile(PACKAGES / package / 'files' / name, STATIC / name)
        rules.append(f'@font-face {{ font-family: "{family}"; font-style: {style}; font-weight: {weight}; font-display: swap; '
                     f'src: url("{name}") format("woff2"); }}')
    text = ('/* The typefaces of dromologue.ai, the Latin subset, shipped with ProntoView under the SIL Open Font Licence 1.1.\n\n'
            + '\n\n'.join(notices) + '\n*/\n' + '\n'.join(rules) + '\n')
    (STATIC / 'fonts.css').write_text(text)
    print(f'{len(FACES)} faces written')


if __name__ == '__main__':
    main()
