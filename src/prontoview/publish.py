"""Publish a few small sources as a static site (change 027).

`prontoview publish OUT --source NAME=FILE ...` writes the page, its script, style and typefaces, each source's Turtle
and a `sources.json` that names them, into OUT. Any static host serves OUT as it is, with no ProntoView server behind it:
the page reads the files and answers every view in the browser, as it answers a draft. Published sources are read-only.
The page works out each answer afresh, so publish small sources (thousands of statements, not millions); a large
source needs a host that runs ProntoView's reading code, as docs/hosting.md describes.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pyoxigraph as ox

from . import __version__

STATIC = Path(__file__).resolve().parent / 'static'
NAME = re.compile(r'^[a-z0-9][a-z0-9-]*$')
KINDS = ('ontology', 'taxonomy', 'vocabulary', 'data')
LIMIT = 50_000  # statements across every published source
PUBLISHED = 'sources.json'


class PublishError(ValueError):
    """A source or setting the page could not show, with the reason."""


def _pairs(values: list[str], what: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for value in values:
        name, sep, rest = value.partition('=')
        if not sep or not name or not rest:
            raise PublishError(f'Give {what} as NAME=VALUE, not {value!r}')
        found[name] = rest
    return found


def publish(out: Path, sources: list[str], about: list[str] = (), titles: list[str] = (), descriptions: list[str] = (),
            maps: list[str] = (), home: str | None = None, home_label: str = 'Back to the site', title: str = 'ProntoView') -> dict:
    """Write the static site into `out` and return what `sources.json` says. Each source is NAME=FILE; a name given
    more than once merges its files into one source, in the order given."""
    files: dict[str, list[Path]] = {}
    for value in sources:
        name, sep, path = value.partition('=')
        if not sep or not NAME.match(name):
            raise PublishError(f'Give each source as NAME=FILE with a name in lower-case letters, digits and hyphens, not {value!r}')
        if not Path(path).is_file():
            raise PublishError(f'There is no file {path} for the source {name}')
        files.setdefault(name, []).append(Path(path))
    if not files:
        raise PublishError('Give at least one source to publish')
    kinds, named, described, mapped = _pairs(list(about), '--about'), _pairs(list(titles), '--title'), \
        _pairs(list(descriptions), '--description'), _pairs(list(maps), '--map')
    for option, given in (('--about', kinds), ('--title', named), ('--description', described), ('--map', mapped)):
        for name in given:
            if name not in files:
                raise PublishError(f'{option} names {name}, which is not a source given with --source')
    for name, kind in kinds.items():
        if kind not in KINDS:
            raise PublishError(f'{name} must be one of {", ".join(KINDS)}, not {kind}')
    for data, ontology in mapped.items():
        if ontology not in files or ontology in mapped:
            raise PublishError(f'{data} is mapped onto {ontology}, which must be a source given with --source and not itself mapped')
    if home is not None and not re.match(r'^(https?://|/|\.{0,2}/)', home):
        raise PublishError('--home must be an http(s) address or a relative one')

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'sources').mkdir(exist_ok=True)
    total, listed = 0, []
    for name, paths in files.items():
        text = ''.join(p.read_text(encoding='utf-8') + '\n' for p in paths)
        store = ox.Store()
        for path in paths:
            try:
                store.load(path.read_bytes(), ox.RdfFormat.TURTLE, base_iri=path.resolve().as_uri())
            except SyntaxError as exc:
                raise PublishError(f'{path} is not valid Turtle: {exc}') from None
        total += len(store)
        # Several files merged into one are written as N-Triples, since their prefixes may clash; one file is kept as written.
        if len(paths) > 1:
            text = store.dump(format=ox.RdfFormat.N_TRIPLES, from_graph=ox.DefaultGraph()).decode('utf-8')
            target = f'sources/{name}.nt'
        else:
            target = f'sources/{name}.ttl'
        (out / target).write_text(text, encoding='utf-8')
        kind = 'data' if name in mapped else kinds.get(name, 'ontology')
        entry = {'name': name, 'file': target, 'title': named.get(name, name), 'kind': kind}
        if name in described:
            entry['description'] = described[name]
        if name in mapped:
            entry['ontology'] = mapped[name]
        listed.append(entry)
    if total > LIMIT:
        raise PublishError(f'The sources hold {total} statements; publish no more than {LIMIT}, or host ProntoView\'s reading code')

    from . import builder
    from .contract import load
    pinned = load()
    told = {'prontoview': __version__, 'contract': {'version': pinned.version, 'vocabulary': {'version': pinned.manifest['vocabulary']['version']}},
            'home': {'href': home, 'label': home_label} if home else None, 'kit': builder.kit(), 'sources': listed}
    (out / PUBLISHED).write_text(json.dumps(told, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    page = (STATIC / 'index.html').read_text(encoding='utf-8').replace('{{token}}', '')
    page = page.replace('<meta name="prontoview-token" content="">',
                        f'<meta name="prontoview-token" content="">\n<meta name="prontoview-published" content="{PUBLISHED}">')
    page = page.replace('<title>ProntoView</title>', f'<title>{_escape(title)}</title>')
    (out / 'index.html').write_text(page, encoding='utf-8')
    (out / 'static').mkdir(exist_ok=True)
    for asset in STATIC.iterdir():
        if asset.name != 'index.html' and asset.suffix in ('.js', '.css', '.woff2'):
            shutil.copyfile(asset, out / 'static' / asset.name)
    return told


def _escape(text: str) -> str:
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
