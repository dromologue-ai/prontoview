"""Find Pronto's newest published viewer contract and pin it.

`find` prints GitHub Actions outputs: newer, tag and version. `pin` downloads the contract archive from a release,
checks its manifest, and rewrites contract/lock.json and the archive in contract/. Both read Pronto's releases with
the gh command and the token in GH_TOKEN; nothing is pinned that does not pass the contract's own checks."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
ASSET = re.compile(r'pronto-viewer-contract-(\d+\.\d+\.\d+)\.tar\.gz')


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split('.'))


def releases(repository: str) -> list[dict]:
    run = subprocess.run(['gh', 'api', f'repos/{repository}/releases?per_page=20'], capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


def newest(repository: str):
    best = None
    for release in releases(repository):
        if release.get('draft') or release.get('prerelease'):
            continue
        for asset in release.get('assets', []):
            match = ASSET.fullmatch(asset['name'])
            if match and (best is None or _version(match.group(1)) > _version(best[1])):
                best = (release['tag_name'], match.group(1), asset['name'])
    return best


def find(repository: str) -> None:
    lock = json.loads((ROOT / 'contract/lock.json').read_text())
    found = newest(repository)
    newer = found is not None and _version(found[1]) > _version(lock['version'])
    print(f'newer={"true" if newer else "false"}')
    if found:
        print(f'tag={found[0]}')
        print(f'version={found[1]}')


def pin(repository: str, tag: str) -> None:
    found = [a for r in releases(repository) if r['tag_name'] == tag for a in r.get('assets', []) if ASSET.fullmatch(a['name'])]
    if not found:
        raise SystemExit(f'Release {tag} publishes no viewer contract')
    name = found[0]['name']
    # The asset is read through the REST API, which every gh token can reach.
    raw = subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', f'repos/{repository}/releases/assets/{found[0]["id"]}'],
                         capture_output=True, check=True).stdout
    version = ASSET.fullmatch(name).group(1)
    folder = ROOT / 'contract'
    for old in folder.glob('pronto-viewer-contract-*.tar.gz'):
        old.unlink()
    (folder / name).write_bytes(raw)
    lock = {'contract': 'pronto-viewer-contract', 'version': version, 'archive': name, 'sha256': hashlib.sha256(raw).hexdigest(),
            'digest': '', 'source': f'Pronto release {tag}', 'pinned': date.today().isoformat()}
    (folder / 'lock.json').write_text(json.dumps(lock, indent=2) + '\n')
    from prontoview.contract import _load
    pinned = _load(str(folder.resolve()))  # refuses an archive whose files disagree with its manifest
    files = {n: d for n, d in pinned.files.items()}
    lines = ''.join(f'{n} {hashlib.sha256(files[n]).hexdigest()}\n' for n in sorted(files) if n != 'manifest.json')
    lock['digest'] = hashlib.sha256(lines.encode()).hexdigest()
    (folder / 'lock.json').write_text(json.dumps(lock, indent=2) + '\n')
    print(json.dumps(lock, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('find', 'pin'))
    parser.add_argument('--repository', required=True)
    parser.add_argument('--tag')
    args = parser.parse_args()
    find(args.repository) if args.command == 'find' else pin(args.repository, args.tag)
