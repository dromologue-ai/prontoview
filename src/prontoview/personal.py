"""A person's own marks on a source: colours, tags and notes on its terms, and how they like it laid out (change 053).

They are kept in a JSON file beside the source, never in the source itself, so the ontology stays exactly as its authors
wrote it. The file for ``clinic.ttl`` is ``clinic.prontoview.json`` in the same folder. Each mark is keyed by the term's
IRI; a mark whose term has gone from the source is kept and reported as absent, so nothing the person wrote is lost when
a term is renamed or removed, and they can forget it themselves.

The file looks like this::

    {
      "prontoview": "personal",
      "version": 1,
      "source": "clinic.ttl",
      "elements": {
        "https://example.org/clinic#Room": {"label": "Room", "colour": "#2a6f97", "tags": ["estate"], "note": "Check with facilities."}
      },
      "layout": {"view": "picture", "pinned": {"https://example.org/clinic#Room": {"up https://example.org/clinic#Place": [0.5, 0.2]}}}
    }

Keys this version does not know are kept as they are when the file is written again. A file of a later version is read
for what this version understands, and never written, so a newer ProntoView's marks are not lost.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

KIND = 'personal'
VERSION = 1
SUFFIX = '.prontoview.json'
RDF_SUFFIXES = {'.ttl', '.nt', '.nq', '.trig', '.rdf', '.owl', '.xml', '.jsonld', '.json', '.n3', '.gz'}

MAX_FILE = 2 * 1024 * 1024      # bytes a personal file may take
MAX_ELEMENTS = 20_000           # terms that may carry a mark
MAX_TAGS = 20                   # tags on one term
MAX_TAG = 40                    # characters in one tag
MAX_NOTE = 4_000                # characters in one note
MAX_LABEL = 200                 # characters of the label kept to name an absent term
MAX_IRI = 2_000
MAX_PINNED_FOCI = 500           # focus terms whose picture keeps moved terms
MAX_PINNED = 100                # moved terms kept for one focus
MAX_KEY = 2_100
# The views a person can open a source in; taxonomy and rules are kept for files written before perspectives (change 060).
VIEWS = {'picture', 'uml', 'outline', 'table', 'taxonomy', 'map', 'text', 'rules', 'questions', 'compare'}
PERSPECTIVES = {'vocabulary', 'hierarchy', 'links', 'rules'}
COLOUR = re.compile(r'^#[0-9a-f]{6}$')


class PersonalError(ValueError):
    """A mark or a file that cannot be kept: the message says why, in words a person can act on."""


def path_for(source: Path) -> Path:
    """The personal file beside a source: ``clinic.ttl`` and ``clinic.ttl.gz`` both have ``clinic.prontoview.json``."""
    source = Path(source)
    stem = source.name
    while Path(stem).suffix.lower() in RDF_SUFFIXES and Path(stem).stem:
        stem = Path(stem).stem
    return source.parent / (stem + SUFFIX)


def is_personal_file(path: Path) -> bool:
    """A personal file is never read as a source, even when it lies in a folder opened as one."""
    return Path(path).name.lower().endswith(SUFFIX)


def empty(source_name: str = '') -> dict:
    return {'prontoview': KIND, 'version': VERSION, 'source': source_name, 'elements': {}, 'layout': {}}


def _clean_text(text: str, limit: int, what: str, single_line: bool) -> str:
    if not isinstance(text, str):
        raise PersonalError(f'{what} must be text')
    text = unicodedata.normalize('NFC', text).strip()
    allowed = {'\n', '\t'} if not single_line else set()
    if any(unicodedata.category(c) == 'Cc' and c not in allowed for c in text):
        raise PersonalError(f'{what} may not hold control characters')
    if len(text) > limit:
        raise PersonalError(f'{what} may be at most {limit} characters')
    return text


def clean_colour(colour) -> str:
    if colour in (None, ''):
        return ''
    if not isinstance(colour, str) or not COLOUR.match(colour.strip().lower()):
        raise PersonalError('A colour is written as # and six hexadecimal digits, such as #2a6f97')
    return colour.strip().lower()


def clean_tags(tags) -> list[str]:
    if tags in (None, ''):
        return []
    if isinstance(tags, str):
        tags = tags.split(',')
    if not isinstance(tags, list):
        raise PersonalError('Tags are a list of words')
    kept: list[str] = []
    for tag in tags:
        tag = ' '.join(_clean_text(tag, MAX_TAG, 'A tag', True).split())
        if tag and tag.casefold() not in {k.casefold() for k in kept}:
            kept.append(tag)
    if len(kept) > MAX_TAGS:
        raise PersonalError(f'A term may carry at most {MAX_TAGS} tags')
    return kept


def clean_element(given: dict) -> dict:
    """One term's marks, checked: a colour, tags and a note, each optional. Unknown keys are refused when sent."""
    if not isinstance(given, dict):
        raise PersonalError('Send the annotations as one object')
    unknown = set(given) - {'colour', 'tags', 'note', 'label'}
    if unknown:
        raise PersonalError(f'Unknown annotations: {", ".join(sorted(unknown))}')
    element = {'label': _clean_text(given.get('label') or '', MAX_LABEL, 'A label', True),
               'colour': clean_colour(given.get('colour')), 'tags': clean_tags(given.get('tags')),
               'note': _clean_text(given.get('note') or '', MAX_NOTE, 'A note', False)}
    return {k: v for k, v in element.items() if v}


def clean_iri(iri) -> str:
    if not isinstance(iri, str) or not iri or len(iri) > MAX_IRI or any(c.isspace() or c in '<>"{}|\\^`' for c in iri):
        raise PersonalError('Name the term by its IRI')
    return iri


def clean_layout(layout: dict) -> dict:
    """How the person likes the source laid out: the perspective and view it opens in, and the terms they moved in each picture, as
    fractions of the picture's width and height so they land in the same place in a window of another size."""
    if not isinstance(layout, dict):
        raise PersonalError('Send the layout as one object')
    unknown = set(layout) - {'view', 'perspective', 'pinned'}
    if unknown:
        raise PersonalError(f'Unknown layout settings: {", ".join(sorted(unknown))}')
    kept: dict = {}
    if layout.get('view'):
        if layout['view'] not in VIEWS:
            raise PersonalError(f'There is no view called {str(layout["view"])[:40]}')
        kept['view'] = layout['view']
    if layout.get('perspective'):
        if layout['perspective'] not in PERSPECTIVES:
            raise PersonalError(f'There is no perspective called {str(layout["perspective"])[:40]}')
        kept['perspective'] = layout['perspective']
    pinned = layout.get('pinned') or {}
    if not isinstance(pinned, dict) or len(pinned) > MAX_PINNED_FOCI:
        raise PersonalError(f'Moved terms are kept for at most {MAX_PINNED_FOCI} focus terms')
    places: dict = {}
    for focus, moved in pinned.items():
        clean_iri(focus)
        if not isinstance(moved, dict) or len(moved) > MAX_PINNED:
            raise PersonalError(f'At most {MAX_PINNED} moved terms are kept for one focus')
        spots = {}
        for key, where in moved.items():
            if not isinstance(key, str) or not key or len(key) > MAX_KEY:
                raise PersonalError('Each moved term is named by its side and its IRI')
            if (not isinstance(where, list) or len(where) != 2
                    or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in where)):
                raise PersonalError('A moved term\'s place is two fractions between 0 and 1')
            spots[key] = [round(float(where[0]), 4), round(float(where[1]), 4)]
        if spots:
            places[focus] = spots
    if places:
        kept['pinned'] = places
    return kept


def load(path: Path) -> dict:
    """The personal file at ``path``, or an empty one when there is none. Refuses a file that is not a personal file,
    so a file of the same name that holds something else is never taken for one, and never written over."""
    path = Path(path)
    if not path.exists():
        return empty()
    if not path.is_file():
        raise PersonalError(f'{path.name} is not a file')
    if path.stat().st_size > MAX_FILE:
        raise PersonalError(f'{path.name} is larger than {MAX_FILE // (1024 * 1024)} MiB')
    try:
        told = json.loads(path.read_text(encoding='utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PersonalError(f'{path.name} is not JSON: {exc}') from None
    if not isinstance(told, dict) or told.get('prontoview') != KIND or not isinstance(told.get('version'), int):
        raise PersonalError(f'{path.name} is not a ProntoView personal file, so it is left as it is')
    told.setdefault('elements', {})
    told.setdefault('layout', {})
    if not isinstance(told['elements'], dict) or not isinstance(told['layout'], dict):
        raise PersonalError(f'{path.name} is damaged: its elements and layout must be objects')
    return told


def readable(told: dict) -> dict:
    """What this version understands of a file: each term's marks checked one by one, so one bad mark, such as a colour
    edited by hand, drops only itself."""
    elements = {}
    for iri, given in told.get('elements', {}).items():
        try:
            mark = clean_element({k: v for k, v in dict(given).items() if k in ('label', 'colour', 'tags', 'note')})
            if mark:
                elements[clean_iri(iri)] = mark
        except (PersonalError, TypeError, ValueError):
            continue
    try:
        layout = clean_layout({k: v for k, v in told.get('layout', {}).items() if k in ('view', 'pinned')})
    except PersonalError:
        layout = {}
    return {'elements': elements, 'layout': layout}


def _write(path: Path, told: dict):
    if told.get('version', VERSION) > VERSION:
        raise PersonalError(f'{path.name} was written by a later ProntoView (version {told["version"]}); it is read, not written')
    told['version'] = max(int(told.get('version') or VERSION), VERSION)
    body = json.dumps(told, ensure_ascii=False, indent=1, sort_keys=False) + '\n'
    if len(body.encode()) > MAX_FILE:
        raise PersonalError(f'The personal file would be larger than {MAX_FILE // (1024 * 1024)} MiB')
    # Written whole to a file beside it and then moved into place, so a reader never sees half a file.
    handle, temporary = tempfile.mkstemp(prefix='.' + path.name, suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            out.write(body)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def mark(path: Path, source_name: str, iri: str, given: dict) -> dict:
    """Set one term's marks, replacing what it had; with no colour, tags or note left the term's entry goes."""
    iri = clean_iri(iri)
    element = clean_element(given)
    told = load(path)
    told['source'] = told.get('source') or source_name
    kept = told['elements'].get(iri) if isinstance(told['elements'].get(iri), dict) else {}
    # A key a later version added to this term is kept; the marks this version knows are replaced.
    extra = {k: v for k, v in kept.items() if k not in ('label', 'colour', 'tags', 'note')}
    if element.keys() - {'label'}:
        told['elements'][iri] = {**extra, **element}
    elif extra:
        told['elements'][iri] = extra
    else:
        told['elements'].pop(iri, None)
    if len(told['elements']) > MAX_ELEMENTS:
        raise PersonalError(f'At most {MAX_ELEMENTS} terms may carry annotations')
    _write(path, told)
    return told['elements'].get(iri, {})


def forget(path: Path, iri: str) -> bool:
    """Forget every mark on one term, such as one that has gone from the source."""
    told = load(path)
    if iri not in told['elements']:
        raise PersonalError('That term carries no annotations')
    del told['elements'][iri]
    _write(path, told)
    return True


def lay_out(path: Path, source_name: str, layout: dict) -> dict:
    """Keep how the person likes the source laid out, replacing what was kept before."""
    layout = clean_layout(layout)
    told = load(path)
    told['source'] = told.get('source') or source_name
    extra = {k: v for k, v in told.get('layout', {}).items() if k not in ('view', 'pinned')}
    told['layout'] = {**extra, **layout}
    _write(path, told)
    return layout


def describe(path: Path, present, writable: bool, reason: str = '') -> dict:
    """The marks as the page shows them: each term's marks, the terms no longer in the source, every tag with how many
    terms carry it, and whether the file can be written here."""
    told = load(path)
    read = readable(told)
    tags: dict[str, int] = {}
    for element in read['elements'].values():
        for tag in element.get('tags', []):
            tags[tag] = tags.get(tag, 0) + 1
    later = told.get('version', VERSION) > VERSION
    return {'file': path.name, 'version': told.get('version', VERSION), 'writable': writable and not later,
            'reason': 'It was written by a later ProntoView, so it is read and not written.' if later and writable else reason,
            'elements': read['elements'], 'layout': read['layout'],
            'absent': sorted(iri for iri in read['elements'] if not present(iri)),
            'tags': [{'tag': t, 'count': n} for t, n in sorted(tags.items(), key=lambda p: p[0].casefold())]}
