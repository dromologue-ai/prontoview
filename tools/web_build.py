"""Write the read-only web build a host serves: the page, its script and style, and a manifest naming the version, the
contract it was built against, each file's digest and the read-only API the host must answer. Bytes depend only on
content, so the same commit gives the same archive."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from prontoview import __version__  # noqa: E402
from prontoview.contract import load  # noqa: E402

STATIC = ROOT / 'src/prontoview/static'
FILES = ('index.html', 'app.js', 'formats.js', 'app.css', 'fonts.css', *sorted(p.name for p in STATIC.glob('*.woff2')))
# What the page asks of its host: every one a GET answered as JSON, as ProntoView's own server answers it.
READ_ONLY_API = {
    'api/session': [], 'api/overview': ['source'], 'api/search': ['source', 'q', 'limit', 'kind', 'namespace', 'layer', 'table', 'offset', 'class',
                                                                       'columns', 'sort', 'where'],
    'api/roots': ['source', 'offset'], 'api/children': ['source', 'iri', 'offset'], 'api/focus': ['source', 'iri'],
    'api/groups': ['source', 'iri', 'predicate', 'direction', 'start', 'end', 'depth', 'class'], 'api/term': ['source', 'iri', 'page', 'key', 'offset'],
    'api/map': ['source', 'iri', 'limit'], 'api/operations': ['source'],
    'api/questions': ['source'], 'api/question': ['source', 'iri'], 'api/facets': ['source'],
    'api/file': ['source', 'iri', 'address'], 'api/compare': ['source', 'other', 'offset'],
    'api/taxonomy': ['source', 'offset', 'letter', 'q', 'by'],
}


def build() -> dict[str, bytes]:
    files = {name: (STATIC / name).read_bytes() for name in FILES}
    files['index.html'] = files['index.html'].replace(b'{{token}}', b'')
    manifest = {'name': 'prontoview-web', 'version': __version__, 'contract': load().version, 'read_only': True,
                'files': {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())},
                'api': READ_ONLY_API,
                'note': 'Serve index.html at the viewer address and the other files under static/ beside it; answer each api '
                        'path with JSON and refuse every write. Scripts come only from this archive.'}
    files['manifest.json'] = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    return files


def write(out: Path) -> Path:
    files = build()
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buffer, mtime=0) as packed:
        with tarfile.open(fileobj=packed, mode='w', format=tarfile.PAX_FORMAT) as archive:
            for name in sorted(files):
                path = name if name in ('index.html', 'manifest.json') else 'static/' + name
                info = tarfile.TarInfo(path)
                info.size, info.mtime, info.mode, info.uid, info.gid, info.uname, info.gname = len(files[name]), 0, 0o644, 0, 0, '', ''
                archive.addfile(info, io.BytesIO(files[name]))
    out.mkdir(parents=True, exist_ok=True)
    target = out / f'prontoview-web-{__version__}.tar.gz'
    target.write_bytes(buffer.getvalue())
    return target


def notes() -> str:
    return (f'ProntoView {__version__}, built against Pronto viewer contract {load().version}.\n\n'
            'Assets: the wheel for running ProntoView locally, the read-only web build for a host, the conformance kit '
            'report, and SHA256SUMS. See docs/hosting.md for serving the web build.\n\n'
            'Each wheel, web build and skill carries a provenance attestation made by the release workflow. Check one with '
            '`gh attestation verify FILE --repo dromologue-ai/prontoview`.\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path)
    parser.add_argument('--notes', action='store_true')
    args = parser.parse_args()
    if args.notes:
        print(notes())
    else:
        print(write(args.out))
