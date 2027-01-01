"""ProntoView's views for a host that serves the read-only web build, such as a library site.

The host exports the content it may show as RDF files, opens them here, and answers each `api/...` request of the web
build by calling `answer`. Nothing here writes or signs anyone in: the host decides who may see what before the content
is exported, and refuses every write itself. This is the same code the local server runs."""
from __future__ import annotations

from pathlib import Path

from . import contract as contract_module, look as look_module
from .server import Session, security_headers

READ_ONLY = frozenset({'session', 'kit', 'review', 'overview', 'search', 'roots', 'children', 'focus', 'groups', 'term', 'map', 'diagram', 'operations',
                       'questions', 'question', 'facets', 'file', 'compare', 'taxonomy'})


class ReadOnlyViewer:
    """`about` may give each source a title, a description and its kind ('ontology', 'taxonomy', 'vocabulary' or
    'data'), as the host describes it; otherwise they are read from the source. For data, `about` may also name the
    source it is mapped onto, as {'ontology': 'name'}: its items are then read against that ontology's classes and rules. `home` is the link back to the host's own site, shown at the
    top of the page: by default the page one level above the viewer, which is where a host that serves the viewer at
    /site/viewer/ keeps its site. `frame` draws the host's own masthead round the page, so the viewer wears the site's
    navigation: {'brand': 'Example', 'product': 'Library', 'href': '../', 'nav': [{'href': ..., 'label': ...,
    'current': True}, ...], 'section': [...]}, each link a label and an address. `vocabulary` is the host's own vocabulary
    declaration (contract 2, `declaration.schema.json`), as a dictionary: its roles and shapes are read with every source.
    `framing='same-origin'` lets the host's own pages show the viewer in a frame; without it no page may. `headers` are the
    headers to send with the page, which say so to the browser.
    `look` gives the page the host's own colours: {'scheme': 'dark', 'ground': '#0e0e10', 'panel': ..., 'text': ...,
    'line': ..., 'bar': ..., 'accent': ...}, the scheme and any of the colours (docs/hosting.md). A pair that could not be read
    is refused. `page` is `index.html` with the look in it: send it in place of the web build's own, and the page wears
    the look from the start; with the web build's own, it takes the look with its first answer."""

    def __init__(self, sources: dict[str, Path], cache: Path | None = None, about: dict[str, dict] | None = None,
                 home: str | None = '../', home_label: str = 'Back to the site', frame: dict | None = None,
                 vocabulary: dict | None = None, framing: str | None = None, look: dict | None = None):
        self.headers = security_headers(framing)
        dressed = look_module.dress(look)
        self.page = look_module.page(dressed)
        self.session = Session(sources, cache, read_only=True, about=about,
                               home={'href': home, 'label': home_label} if home else None, frame=frame,
                               vocabulary=contract_module.declaration(vocabulary) if vocabulary is not None else None, look=dressed)

    def answer(self, path: str, query: dict[str, str]) -> tuple[int, dict]:
        """(status, JSON body) for one GET of the web build, such as answer('api/focus', {'iri': ...})."""
        name = path.removeprefix('api/')
        if name not in READ_ONLY:
            return 404, {'error': 'Not found'}
        try:
            return 200, self.session.answer(name, query)
        except KeyError:
            return 404, {'error': 'There is no such term or source'}
        except PermissionError as exc:
            return 403, {'error': str(exc)}
        except ValueError as exc:
            return 400, {'error': str(exc)}
