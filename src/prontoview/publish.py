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
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

import pyoxigraph as ox

from . import __version__, look as look_module

STATIC = Path(__file__).resolve().parent / 'static'
NAME = re.compile(r'^[a-z0-9][a-z0-9-]*$')
KINDS = ('ontology', 'taxonomy', 'vocabulary', 'data')
LIMIT = 200_000  # statements across every published source, measured in a browser by tests/test_published_size.py (change 045)
PUBLISHED = 'sources.json'
FRAMINGS = ('none', 'same-origin')   # who may show a published page in a frame, where its publisher sets a limit (V-67)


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
            maps: list[str] = (), home: str | None = None, home_label: str = 'Back to the site', title: str = 'ProntoView',
            opens: list[str] = (), start: bool = False, saving: dict | None = None,
            framing: str | None = None, look: dict | None = None) -> dict:
    """Write the static site into `out` and return what `sources.json` says. Each source is NAME=FILE; a name given
    more than once merges its files into one source, in the order given. With `start`, the page opens at its start page
    (create, open a file, carry on, or take a copy of a source) and not at the first source (V-57). With `saving`, a person can sign in to the
    service it names and save their own drafts there (spec 016, docs/saving.md).
    With `framing` 'none' the page refuses to be shown in a frame, and with 'same-origin' it is shown in one only by pages of
    the site's own origin; with neither, any page may frame it, as before (V-67).
    With `look` the page wears the colours of the site it belongs to, and a pair that could not be read is refused (V-69)."""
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
    opened = _pairs(list(opens), '--open')
    for option, given in (('--open', opened), ('--about', kinds), ('--title', named), ('--description', described), ('--map', mapped)):
        for name in given:
            if name not in files:
                raise PublishError(f'{option} names {name}, which is not a source given with --source')
    for name, kind in kinds.items():
        if kind not in KINDS:
            raise PublishError(f'{name} must be one of {", ".join(KINDS)}, not {kind}')
    for name, how in opened.items():
        if how != 'data':
            raise PublishError(f'{name} can only be opened as data, not {how}')
    for data, ontology in mapped.items():
        if ontology not in files or ontology in mapped:
            raise PublishError(f'{data} is mapped onto {ontology}, which must be a source given with --source and not itself mapped')
    if home is not None and not re.match(r'^(https?://|/|\.{0,2}/)', home):
        raise PublishError('--home must be an http(s) address or a relative one')

    if framing not in (None, *FRAMINGS):
        raise PublishError(f'--framing must be one of {", ".join(FRAMINGS)}')

    try:
        dressed = look_module.dress(look)
    except ValueError as exc:
        raise PublishError(str(exc)) from None

    saves_at = _saving(saving) if saving else ''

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
        if name in opened:
            entry['open'] = opened[name]
        listed.append(entry)
    if total > LIMIT:
        raise PublishError(f'The sources hold {total} statements; publish no more than {LIMIT}, or host ProntoView\'s reading code')
    _readings(out, files, mapped, listed, opened)

    from . import builder
    from .contract import load
    pinned = load()
    told = {'prontoview': __version__, 'contract': {'version': pinned.version},
            'home': {'href': home, 'label': home_label} if home else None, 'kit': builder.kit(), 'sources': listed,
            **({'saving': {k: v for k, v in saving.items() if v}} if saving else {})}
    (out / PUBLISHED).write_text(json.dumps(told, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    page = look_module.page(dressed)
    page = page.replace('<meta name="prontoview-token" content="">',
                        f'<meta name="prontoview-token" content="">\n<meta name="prontoview-published" content="{PUBLISHED}">'
                        + ('\n<meta name="prontoview-start" content="yes">' if start else '')
                        + (f'\n<meta name="prontoview-framing" content="{framing}">' if framing else '')
                        + (f'\n<meta http-equiv="Content-Security-Policy" content="{_policy(saves_at)}">' if saves_at else ''))
    page = page.replace('<title>ProntoView</title>', f'<title>{_escape(title)}</title>')
    (out / 'index.html').write_text(page, encoding='utf-8')
    (out / 'static').mkdir(exist_ok=True)
    for asset in STATIC.iterdir():
        if asset.name != 'index.html' and asset.suffix in ('.js', '.css', '.woff2'):
            shutil.copyfile(asset, out / 'static' / asset.name)
    return told


def _saving(told: dict) -> str:
    """The origin of the service that keeps what people save, when what the host says of it can be used."""
    for part, what in (('resource', '--save-to'), ('label', '--save-label'), ('client', '--save-client')):
        if not told.get(part):
            raise PublishError(f'Saving needs {what}: give --save-to, --save-label and --save-client together')
    for part in ('resource', 'client'):
        address = urlsplit(told[part])
        if not (address.scheme == 'https' or (address.scheme == 'http' and address.hostname in ('127.0.0.1', 'localhost'))) \
                or not re.fullmatch(r'[A-Za-z0-9.-]+(:[0-9]+)?', address.netloc) or address.query or address.fragment:
            raise PublishError(f'{told[part]} must be a plain https address')
    address = urlsplit(told['resource'])
    return f'{address.scheme}://{address.netloc}'


def _policy(origin: str) -> str:
    """A page that holds a key to somebody's account runs no script but its own and speaks to no address but its host's and
    that service's, whatever headers a static host sends (A-06). A policy written in a page cannot refuse frames, so the script does where the publisher asks (V-67)."""
    from .server import SECURITY_HEADERS
    rules = [rule for rule in SECURITY_HEADERS['Content-Security-Policy'].split('; ') if not rule.startswith('frame-ancestors')]
    return '; '.join(f'{rule} {origin}' if rule.startswith('connect-src') else rule for rule in rules)


LINKED_LIMIT = 64 * 1024 * 1024  # the most bytes of pictures and documents a site copies beside it


def _readings(out: Path, files: dict[str, list[Path]], mapped: dict[str, str], listed: list[dict], opened=()):
    """Work out, with ProntoView's reading code, what the page cannot work out itself, and write it beside each source:
    its questions and their answers, its facets and start points, and its terms' pictures and documents, each file that
    lies beside the source copied into the site (changes 040 to 043)."""
    from . import index as index_module, readings
    copied, budget = {}, [LINKED_LIMIT]
    with tempfile.TemporaryDirectory() as cache:
        for entry in listed:
            name = entry['name']
            ontology = files[mapped[name]] if name in mapped else None
            ix = index_module.open_source(files[name], Path(cache), ontology=ontology)
            try:
                every = files[name] + (ontology or [])
                asked = readings.question_list(ix)
                told = {'questions': asked, 'answers': {q['iri']: readings.answer(ix, q['iri']) for q in asked['items']},
                        'facets': readings.facets(ix), 'linked': {}}
                subjects = sorted({q.subject.value for p in readings.PICTURES + readings.DOCUMENTS
                                   for q in ix.store.quads_for_pattern(None, ox.NamedNode(p), None, None) if isinstance(q.subject, ox.NamedNode)})
                for subject in subjects:
                    shown = readings.linked(ix, subject, every)
                    for f in shown:
                        if f['where'] == 'local':
                            f['url'] = _copy(out, name, f, every, copied, budget)
                            if f['url'] is None:
                                f['where'] = 'unavailable'
                                del f['url']
                        # The publisher's own folders never reach the site: a file is named by its place in the site.
                        if f['address'].startswith('file:'):
                            f['address'] = f.get('url') or f['name']
                    told['linked'][subject] = shown
            finally:
                ix.close()
            if not (asked['total'] or told['facets']['facets'] or told['facets']['start'] or (told['facets']['others'] and name in opened) or told['linked']):
                continue  # nothing to read: the page asks for no more than the source
            (out / 'readings').mkdir(exist_ok=True)
            (out / 'readings' / f'{name}.json').write_text(json.dumps(told, ensure_ascii=False) + '\n', encoding='utf-8')
            entry['readings'] = f'readings/{name}.json'


def _copy(out: Path, name: str, f: dict, every: list[Path], copied: dict, budget: list[int]) -> str | None:
    """Copy one file that lies beside a source into the site, once, and give its address in the site."""
    from . import readings
    path = readings._local_path(f['address'], readings._roots(every))
    if path is None or not path.is_file():
        return None
    if path in copied:
        return copied[path]
    size = path.stat().st_size
    if size > readings.FILE_LIMIT or size > budget[0]:
        return None
    budget[0] -= size
    folder = out / 'files' / name
    folder.mkdir(parents=True, exist_ok=True)
    target = f'{len(copied) + 1}{path.suffix.lower()}'
    shutil.copyfile(path, folder / target)
    copied[path] = f'files/{name}/{target}'
    return copied[path]


def _escape(text: str) -> str:
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
