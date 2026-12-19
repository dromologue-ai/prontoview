"""The README's pictures: taken from the page as it is, in light and dark, and held to the look they show (spec 012 R-17,
change 072).

The README shows three pictures of the Riverside Community Pantry rota, the ontology the wizard builds from its own step
examples: the Links perspective on Shift, the rules said in plain words, and the sample records checked against the
rules. Each has a light picture and a dark one, and the README offers the dark one to a reader whose GitHub is dark.

    python3 tools/readme_pictures.py take    build the rota, serve it and take all six pictures (needs Node with Playwright)
    python3 tools/readme_pictures.py check   exit 1 if the README and its pictures disagree, or the look changed since

`take` writes `docs/images/pictures.json`, which records the SHA-256 of the page's stylesheet, markup and script the
pictures were taken from (the script with its release number set aside) and of each picture. `check` fails when any of
them has changed since, so a change to the
look cannot reach `main` with pictures of the look before it.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / 'README.md'
IMAGES = ROOT / 'docs' / 'images'
RECORD = IMAGES / 'pictures.json'
LOOK = ('src/prontoview/static/app.css', 'src/prontoview/static/index.html', 'src/prontoview/static/app.js')
NAMES = ('focus', 'rules', 'data')
SIZE = (2800, 2520)
# A light picture's page ground is near white and a dark one's near black; these bounds sit well clear of both.
LIGHT_AT_LEAST, DARK_AT_MOST = 180, 80

PICTURE = re.compile(r'<picture>\s*<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)">\s*'
                     r'<img src="([^"]+)" alt="([^"]*)"[^>]*>\s*</picture>')
MARKDOWN_IMAGE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)\)')


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _version(root: Path) -> str:
    found = re.search(r'__version__ = "([^"]+)"', (root / 'src/prontoview/__init__.py').read_text(encoding='utf-8'))
    return found.group(1) if found else ''


def _look_digest(root: Path, name: str) -> str:
    """The SHA-256 of one file of the look. The page's script names the release it belongs to, which moves with every
    release without changing what the page shows, so the release number is set aside before the script is hashed."""
    data = (root / name).read_bytes()
    version = _version(root)
    if name.endswith('.js') and version:
        data = data.replace(f"'{version}'".encode(), b"'RELEASE'").replace(f'"{version}"'.encode(), b'"RELEASE"')
    return hashlib.sha256(data).hexdigest()


def look(root: Path = ROOT) -> dict[str, str]:
    return {name: _look_digest(root, name) for name in LOOK}


def png_size(data: bytes) -> tuple[int, int]:
    if data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise ValueError('not a PNG')
    return int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')


def ground(data: bytes, top: int = 220, bottom: int = 330) -> float:
    """The mean brightness, 0 to 255, of a band of rows under the masthead, at the right edge of the page, where only the
    page's own ground shows. Reads an 8-bit RGB or RGBA PNG without interlacing, and only the rows it needs."""
    width, _ = png_size(data)
    depth, colour, interlace = data[24], data[25], data[28]
    if depth != 8 or colour not in (2, 6) or interlace:
        raise ValueError('expected an 8-bit RGB or RGBA PNG without interlacing')
    step = 3 if colour == 2 else 4
    stream, at = b'', 8
    while at < len(data):
        length = int.from_bytes(data[at:at + 4], 'big')
        kind = data[at + 4:at + 8]
        if kind == b'IDAT':
            stream += data[at + 8:at + 8 + length]
        at += 12 + length
    stride = width * step
    raw = zlib.decompressobj().decompress(stream, (stride + 1) * bottom)
    previous = bytearray(stride)
    total = count = 0
    for row in range(bottom):
        kind, line = raw[row * (stride + 1)], bytearray(raw[row * (stride + 1) + 1:(row + 1) * (stride + 1)])
        for i in range(stride):
            left = line[i - step] if i >= step else 0
            up = previous[i]
            corner = previous[i - step] if i >= step else 0
            if kind == 1:
                line[i] = (line[i] + left) & 255
            elif kind == 2:
                line[i] = (line[i] + up) & 255
            elif kind == 3:
                line[i] = (line[i] + (left + up) // 2) & 255
            elif kind == 4:
                p = left + up - corner
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
                line[i] = (line[i] + (left if pa <= pb and pa <= pc else up if pb <= pc else corner)) & 255
        if row >= top:
            for x in range(width - 40, width - 8):
                total += sum(line[x * step:x * step + 3]) / 3
                count += 1
        previous = line
    return total / count


def pictures_in(readme: str) -> list[dict]:
    """Every picture the README shows: its light file, its dark file (None if it has none) and its words. A picture
    written in any other form is returned with `unread` set, so that no picture escapes the check by its spelling."""
    found = [{'light': light, 'dark': dark, 'alt': alt} for dark, light, alt in PICTURE.findall(readme)]
    bare = PICTURE.sub('', readme)
    found += [{'light': src, 'dark': None, 'alt': alt} for alt, src in MARKDOWN_IMAGE.findall(bare)]
    rest = MARKDOWN_IMAGE.sub('', bare)
    found += [{'unread': tag} for tag in re.findall(r'<(?:img|picture|source)\b[^>]*>', rest, re.I)]
    return found


def check(root: Path = ROOT) -> list[str]:
    """What is wrong with the README's pictures, in words; empty when nothing is."""
    problems: list[str] = []
    readme = (root / 'README.md').read_text(encoding='utf-8')
    shown = pictures_in(readme)
    if not shown:
        return ['the README shows no picture']
    record_path = root / 'docs' / 'images' / 'pictures.json'
    record = json.loads(record_path.read_text()) if record_path.exists() else None
    if record is None:
        problems.append('docs/images/pictures.json is missing: run tools/readme_pictures.py take')
    else:
        held = record.get('look', {})
        for name in LOOK:
            if name not in held:
                problems.append(f'docs/images/pictures.json does not record {name}: run tools/readme_pictures.py take')
            elif not (root / name).exists() or _look_digest(root, name) != held[name]:
                problems.append(f'{name} has changed since the pictures were taken: run tools/readme_pictures.py take')
    for picture in shown:
        if 'unread' in picture:
            problems.append(f'the README shows a picture the check cannot read: {picture["unread"]}; write it as the others are')
            continue
        if not picture['alt'].strip():
            problems.append(f'{picture["light"]} has no words for a reader who cannot see it')
        if picture['dark'] is None:
            problems.append(f'{picture["light"]} has no dark picture for a reader whose GitHub is dark')
        for theme in ('light', 'dark'):
            name = picture[theme]
            if name is None:
                continue
            path = root / name
            if not path.exists():
                problems.append(f'{name} is shown but does not exist')
                continue
            data = path.read_bytes()
            try:
                size = png_size(data)
                brightness = ground(data) if size == SIZE else 0.0
            except (ValueError, zlib.error, IndexError, ZeroDivisionError) as e:
                problems.append(f'{name} cannot be read as the tool writes a picture: {e}')
                continue
            if size != SIZE:
                problems.append(f'{name} is {size}, not {SIZE}')
                continue
            if theme == 'light' and brightness < LIGHT_AT_LEAST:
                problems.append(f'{name} is shown to light readers but its page is dark ({brightness:.0f})')
            if theme == 'dark' and brightness > DARK_AT_MOST:
                problems.append(f'{name} is shown to dark readers but its page is light ({brightness:.0f})')
            if record is not None and record.get('pictures', {}).get(name) != _sha(path):
                problems.append(f'{name} is not the picture docs/images/pictures.json records')
    return problems


def _node_path() -> str:
    """Where Node finds Playwright: the NODE_PATH given, as CI gives the browser tests' own lockfile, else the global
    packages."""
    return os.environ.get('NODE_PATH') or subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True,
                                                          check=True).stdout.strip()


def take(folder: Path = IMAGES, node_path: str | None = None) -> list[Path]:
    """Build the rota from the wizard's step examples, serve it as the wizard says to, and take every picture into
    FOLDER. Into the repository's own folder, also record the look and the pictures in `docs/images/pictures.json`."""
    sys.path.insert(0, str(ROOT / 'src'))
    from prontoview import wizard
    with tempfile.TemporaryDirectory() as work:
        workspace = Path(work) / 'ws'
        steps = wizard._path_of({'answers': {'way': {'way': 'colours'}}})
        answers = {s['step']: s['example'] for s in wizard.STEPS if s['step'] in steps}
        (Path(work) / 'answers.json').write_text(json.dumps(answers))
        run = [sys.executable, '-c', 'import sys; from prontoview.cli import main; sys.exit(main(sys.argv[1:]))']
        subprocess.run([*run, 'wizard', 'pantry-rota', '--workspace', str(workspace), '--answers',
                        str(Path(work) / 'answers.json')], check=True, capture_output=True)
        server = subprocess.Popen([*run, 'serve', str(workspace / 'pantry-rota.ttl'), str(workspace / 'pantry-rota-records.ttl'),
                                   '--map', 'pantry-rota-records.ttl=pantry-rota.ttl', '--port', '0', '--no-browser',
                                   '--cache', str(Path(work) / 'cache')],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        # A server that never prints its address is stopped after a minute, so the tool cannot hang.
        watchdog = threading.Timer(60, server.kill)
        watchdog.start()
        try:
            url = None
            for line in server.stdout:
                found = re.search(r'(http://127\.0\.0\.1:\d+/\?token=\S+)', line)
                if found:
                    url = found.group(1)
                    break
            watchdog.cancel()
            if url is None:
                raise RuntimeError('the server printed no address within a minute')
            written: list[str] = []
            env = dict(os.environ, NODE_PATH=node_path or _node_path())
            for scheme in ('light', 'dark'):
                out = subprocess.run(['node', str(ROOT / 'tools/readme_pictures.cjs'), url, scheme, str(folder)],
                                     capture_output=True, text=True, env=env, timeout=300)
                if out.returncode:
                    raise RuntimeError(out.stdout + out.stderr)
                written += json.loads(out.stdout.strip().splitlines()[-1])['written']
        finally:
            watchdog.cancel()
            server.terminate()
            server.wait()
    paths = sorted(Path(p) for p in written)
    if folder == IMAGES:
        names = [p.relative_to(ROOT).as_posix() for p in paths]
        RECORD.write_text(json.dumps({'look': look(ROOT), 'pictures': {n: _sha(ROOT / n) for n in names}}, indent=2) + '\n')
    return paths


def main(argv: list[str]) -> int:
    if argv[:1] == ['take']:
        for path in take():
            print('took', path.relative_to(ROOT).as_posix())
        argv = ['check']
    if argv[:1] == ['check']:
        problems = check()
        for problem in problems:
            print('README pictures:', problem)
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
