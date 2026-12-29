#!/usr/bin/env python3
"""The six ontology skills ProntoView ships, held to the latest set their source publishes (change 075).

The skills are maintained outside this repository and published, with a manifest of each skill's version and the
SHA-256 of each of its files, at https://ontology.dromologue.ai/downloads/. ProntoView carries exact copies.

    python3 tools/ontology_skills.py check                  exit 1 if a copy differs from the latest published
    python3 tools/ontology_skills.py check --if-release BASE  check only when the package version differs from BASE's, or has no release tag
    python3 tools/ontology_skills.py update                 replace the copies with the latest published, then relock

Every file of the update is checked, by name and by digest, before anything is written. The release workflow runs
`check` before it builds anything, and ci runs it on any change that raises the version or follows one not yet released, so
no release ships skills older than the latest published. `update` takes the zip of all six, checks every file against
the manifest before writing, and rewrites builder/KIT-LOCK.json.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://ontology.dromologue.ai'
MANIFEST = '/downloads/skills.json'
LIMIT = 20 * 1024 * 1024  # bytes read from the source at most: the manifest and the zip are far smaller


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={'User-Agent': 'prontoview-ontology-skills', 'Cache-Control': 'no-cache'})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 (a fixed https address, or a test's)
            data = response.read(LIMIT + 1)
    except (urllib.error.URLError, TimeoutError) as error:
        raise SystemExit(f'{url} could not be read: {error}') from None
    if len(data) > LIMIT:
        raise SystemExit(f'{url} is larger than {LIMIT} bytes')
    return data


def skills_dir(root: Path) -> Path:
    return root / 'skills'


def local_files(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}


def problems(manifest: dict, root: Path = ROOT) -> list[str]:
    """Each way the copies in root/skills differ from the manifest, in words; empty when they are the latest."""
    out = []
    published = manifest.get('skills') or {}
    if not published:
        return ['the manifest lists no skills']
    pack = (skills_dir(root) / 'pack.yaml').read_text(encoding='utf-8')
    listed = re.findall(r'^  - ([a-z0-9-]+)$', pack, re.M)
    if sorted(listed) != sorted(published):
        out.append(f'skills/pack.yaml lists {sorted(listed)}, but the latest published are {sorted(published)}')
    for name, entry in sorted(published.items()):
        folder = skills_dir(root) / name
        if not folder.is_dir():
            out.append(f'{name} {entry.get("version")} is published but not here')
            continue
        have, want = local_files(folder), entry.get('files') or {}
        for path in sorted(set(have) | set(want)):
            if path not in have:
                out.append(f'{name}/{path} is in the latest {name} {entry.get("version")} but not here')
            elif path not in want:
                out.append(f'{name}/{path} is here but not in the latest {name} {entry.get("version")}')
            elif have[path] != want[path]:
                out.append(f'{name}/{path} differs from the latest {name} {entry.get("version")}')
    return out


def version_changed(base: str, root: Path = ROOT) -> bool:
    """Whether the package version differs from BASE's; true when there is no base to compare with."""
    def version(text: str) -> str | None:
        match = re.search(r'^__version__ = "([^"]+)"$', text, re.M)
        return match.group(1) if match else None
    if not base or set(base) == {'0'}:
        return True
    path = 'src/prontoview/__init__.py'
    try:
        before = subprocess.run(['git', 'show', f'{base}:{path}'], cwd=root, capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError:
        return True
    return version(before) != version((root / path).read_text(encoding='utf-8'))


def unreleased(root: Path = ROOT) -> bool:
    """Whether the package version has no release tag here, so that the next merge releases it (change 102)."""
    match = re.search(r'^__version__ = "([^"]+)"$', (root / 'src/prontoview/__init__.py').read_text(encoding='utf-8'), re.M)
    tag = f'refs/tags/v{match.group(1) if match else ""}'
    return subprocess.run(['git', 'rev-parse', '--verify', '--quiet', tag], cwd=root, capture_output=True).returncode != 0


def update(source: str, root: Path = ROOT) -> list[str]:
    """Replace the copies with the latest published, each file checked against the manifest first."""
    manifest = json.loads(fetch(source + MANIFEST))
    bundle = manifest.get('bundle', '')
    if not re.fullmatch(r'/downloads/[\w.-]+\.zip', bundle):
        raise SystemExit(f'the manifest names {bundle!r} as its zip; nothing was changed')
    pack = re.findall(r'^  - ([a-z0-9-]+)$', (skills_dir(root) / 'pack.yaml').read_text(encoding='utf-8'), re.M)
    for name, entry in manifest['skills'].items():
        if name not in pack:
            raise SystemExit(f'the manifest names {name!r}, which skills/pack.yaml does not list; nothing was changed')
        for path in entry['files']:
            parts = Path(path).parts
            if Path(path).is_absolute() or not parts or any(part in ('..', '') for part in parts) or '\\' in path:
                raise SystemExit(f'the manifest names {name}/{path}, outside its skill; nothing was changed')
    archive = zipfile.ZipFile(io.BytesIO(fetch(source + bundle)))
    staged: dict[str, dict[str, bytes]] = {}
    for name, entry in manifest['skills'].items():
        staged[name] = {}
        for path, digest in entry['files'].items():
            data = archive.read(f'{name}/{path}')
            if hashlib.sha256(data).hexdigest() != digest:
                raise SystemExit(f'{name}/{path} in the zip does not match the manifest; nothing was changed')
            staged[name][path] = data
    for name, files in staged.items():
        folder = skills_dir(root) / name
        if folder.exists():
            shutil.rmtree(folder)
        for path, data in files.items():
            target = folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    return [f'{name} {entry["version"]}' for name, entry in sorted(manifest['skills'].items())]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('command', choices=['check', 'update'])
    parser.add_argument('--source', default=SOURCE, help='where the skills are published (default: %(default)s)')
    parser.add_argument('--if-release', metavar='BASE', help='check only when the package version differs from BASE, or has no release tag')
    args = parser.parse_args(argv)
    if args.command == 'update':
        for line in update(args.source):
            print(f'took {line}')
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'builder_kit.py'), '--lock'], check=True)
        return 0
    if args.if_release is not None and not version_changed(args.if_release) and not unreleased():
        print('the version is unchanged and released, so this is no release: not checked')
        return 0
    found = problems(json.loads(fetch(args.source + MANIFEST)))
    for line in found:
        print(line)
    print(f'ontology skills: {len(found)} difference(s) from the latest published at {args.source}')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
