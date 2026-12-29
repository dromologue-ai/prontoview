"""Write and check ProntoView's own site, which each release publishes from its own commit (change 061).

The site is built only from the release being made, so it cannot drift from the repository: its front page names that
release, offers the skills that release carries, shows its guides as pages of the site (change 068), and opens the viewer, a
published view (`prontoview publish`) of two examples with that release's page: the Dromologue ontology, a framework
with no business in it (its top concepts, its method vocabulary and its Operators core, as the ontology skills carry
them, change 101), and the builder kit's small, fictional tool library, each one source with its records in it (issue #52). A file, `release.json`, names the release and the SHA-256 of the viewer's script and of each guide's page, so the check that ends
each release can tell that the live site serves exactly what was built.

Every page carries the mark and name, a menu of the site's pages and the mark as the tab's icon (issue #54,
change 077). A Downloads page lists every file the release publishes, with what it is, its format and its size: the
viewer's install line and ProntoView's own skill, both examples as Turtle, and SHA256SUMS, the digest of each (issue
#55). The ontology skills are downloaded from the ontology site, which the site links to and never copies (change 078).
Every page takes the look of its sibling, https://ontology.dromologue.ai/, in light and dark (issue #58, change 079).

Each guide is a Markdown file of the repository, written into `guides/NAME.html` in the site's own style. Raw HTML in a
guide is shown as text, never as markup. A link to another guide leads to its page, a picture is copied beside the pages,
and a link to any other file of the repository leads to that file at the release's tag.

    python tools/official_site.py write OUT --skills dist        write the site into OUT
    python tools/official_site.py check URL RECORD               fail unless URL serves the site RECORD (its release.json) names
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path
import shutil
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))


REPOSITORY = 'https://github.com/dromologue-ai/prontoview'
SITE = 'https://prontoview.ai/'  # the site's one preferred address, whichever copy a visitor reached
# The addresses it had before change 099 and, before change 092, first. Both forward here, all but the pages that bring
# across what a browser kept there: the first gives it to the second (handover/), and the second to this one (moving/).
FORMER = 'https://prontoview.dromologue.ai/'
FIRST = 'https://dromologue.ai/prontoview/'
HANDOVER = ('handover/index.html', 'handover/handover.js')
MOVING = ('moving/index.html', 'moving/moving.js', 'moving/moving.css')
STATIC = ROOT / 'tools/site'  # the site's own script and the picture a shared link shows
KIT = ROOT / 'builder/kit'
PICTURES = {'editor.png': 'pantry-focus.png', 'editor-dark.png': 'pantry-focus-dark.png'}
# Each example the viewer shows, in the order it lists them, with the Turtle files that are joined to make its one source.
# The first is the Dromologue ontology as its publisher gives it: the three files the ontology skills carry, which every
# release holds to the latest published (change 075). Nothing is added to them and no copy is kept elsewhere (change 101).
DROMOLOGUE = [ROOT / 'skills/create-an-ontology/references' / name for name in ('dromologue.ttl', 'method.ttl', 'operators.ttl')]
TOOL_LIBRARY = [KIT / name for name in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl')]
# ProntoView's own skills, each a zip the site serves. The ontology skills are not among them: the ontology site
# publishes those, and this site links there rather than serve a second copy (change 078).
SKILLS = [('prontoview-ontology-wizard', "Run ProntoView's wizard with you and show you the result, where an AI app can run ProntoView.")]
# Where a person who signs in saves their ontologies (spec 016, change 090), and what this site tells that service of itself.
SAVING = {'to': 'https://dromopronto.ai/api/saved', 'label': 'Dromopronto', 'ways': 'Claude, Google or GitHub',
          'privacy': 'https://dromopronto.ai/privacy'}
CLIENT = {'client_id': f'{SITE}client.json', 'client_name': 'ProntoView', 'client_uri': SITE, 'redirect_uris': [f'{SITE}editor/'],
          'grant_types': ['authorization_code', 'refresh_token'], 'response_types': ['code'], 'token_endpoint_auth_method': 'none'}
ONTOLOGY_SKILLS = 'https://ontology.dromologue.ai/downloads/'
# Each guide the site shows as a page, in the order the front page lists them. A guide's page is guides/NAME.html, where
# NAME is its file's name, or its folder's for a skill's SKILL.md (see page_name).
GUIDES = [('docs/introduction.md', 'An introduction to ontologies: what they are, why agents need them, and the standards'),
          ('docs/build-your-own.md', 'Build your own ontology: a step-by-step guide'),
          ('docs/wizard.md', 'The wizard, one question at a time'),
          ('docs/using.md', 'Using ProntoView: every view and form'),
          ('docs/databases.md', 'A graph kept in a database: open it, and save your changes there'),
          ('docs/hosting.md', 'Show ontologies on your own site'),
          ('skills/create-an-ontology/SKILL.md', 'The create-an-ontology method in full'),
          ('docs/worked-example.md', "Worked example: an implementer's records, viewed and edited"),
          ('docs/data-authoring.md', 'The data authoring interface'),
          ('docs/agents.md', 'ProntoView for an AI agent')]

STYLE = """
/* ProntoView's site in the look it shares with its sibling, https://ontology.dromologue.ai/ (issue #58, change 079): a white page with
   thin warm-grey lines, a plum masthead, burnt orange for links and what is current, IBM Plex Sans throughout and IBM Plex
   Mono for names and identifiers. The typefaces ship with the viewer (fonts.css); only analytics.js loads anything from elsewhere.
   Colours follow the device's light or dark theme. The tokens and the masthead are the sibling's own, value for value. */
:root {
  color-scheme: light dark;
  --bg: light-dark(#ffffff, #17151a); --raised: light-dark(#f6f5f3, #25222a);
  --line: light-dark(#e7e4e0, #38343d); --line-strong: light-dark(#d4d0ca, #5a5461);
  --ink: light-dark(#1d1b19, #ece8f1); --muted: light-dark(#55504a, #c2bbc9); --faint: light-dark(#6f6962, #a8a0b0);
  --gold: #c2410c; --gold-ink: light-dark(#b23c0b, #ff9a5c); --gold-soft: light-dark(#fdf1ea, #3b2216);
  --plum: light-dark(#4a2660, #d3b5ea); --plum-soft: light-dark(#efe7f3, #2e2238); --band: #4a2660;
  --on-band: #ffffff; --on-band-muted: #efe7f3; --on-band-rule: rgba(255, 255, 255, 0.25);
  --focus-ring: light-dark(#c2410c, #ff9a5c);
  --sans: "IBM Plex Sans", "Helvetica Neue", Arial, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace;
  --measure: 960px;
}
* { box-sizing: border-box; }
html { scroll-padding-top: 90px; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.6 var(--sans); -webkit-font-smoothing: antialiased; }
a { color: var(--gold-ink); text-decoration: none; } a:hover { text-decoration: underline; text-underline-offset: 3px; }
h1, h2, h3 { font-weight: 500; letter-spacing: -0.01em; }
code { font-family: var(--mono); font-size: 0.9em; overflow-wrap: anywhere; }
.skip { position: absolute; left: -999px; }
.skip:focus { left: 16px; top: 12px; z-index: 30; background: var(--gold); color: #ffffff; padding: 8px 12px; border-radius: 2px; }
:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 3px; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition: none !important; animation: none !important; } }

.site-header { position: sticky; top: 0; z-index: 20; background: var(--band); border-bottom: 1px solid var(--on-band-rule); }
.mast { max-width: var(--measure); margin: 0 auto; padding: 14px 32px; display: flex; align-items: center; gap: 28px; flex-wrap: wrap; }
.brand { display: flex; align-items: center; gap: 10px; }
.brand:hover { text-decoration: none; }
.mark { width: 16px; height: 16px; border: 2px solid var(--gold); transform: rotate(45deg); margin: 0 4px; flex: none; }
.brand-word { font-family: var(--mono); font-size: 13px; font-weight: 500; letter-spacing: 0.2em; text-transform: uppercase; color: var(--on-band); }
.brand-product { font-family: var(--mono); font-size: 13px; letter-spacing: 0.2em; text-transform: uppercase; color: #ff9a5c; padding-left: 14px; border-left: 1px solid var(--on-band-rule); }
.site-nav { display: flex; gap: 4px; margin-left: auto; flex-wrap: wrap; }
.site-nav a { color: var(--on-band-muted); font-size: 15px; padding: 6px 12px; border-radius: 2px; }
.site-nav a:hover { color: var(--on-band); text-decoration: none; }
.site-nav a[aria-current="page"] { color: var(--on-band); box-shadow: inset 0 -2px 0 var(--gold); }

main { max-width: var(--measure); margin: 0 auto; padding: 40px 32px 64px; }
.eyebrow { font-family: var(--mono); font-size: 12px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--plum); margin: 0; }
.eyebrow a { color: var(--plum); }
h1 { font-size: clamp(1.8rem, 1.2rem + 1.6vw, 2.6rem); line-height: 1.1; margin: 8px 0 16px; }
h2 { font-size: 1.3rem; margin: 40px 0 12px; padding-top: 16px; border-top: 1px solid var(--line); }
.lede { font-size: 1.1rem; color: var(--muted); max-width: 46rem; }
.concepts { list-style: none; padding: 0; margin: 24px 0; display: grid; gap: 12px; }
.concept { border: 1px solid var(--line); border-left: 3px solid var(--plum); border-radius: 2px; padding: 14px 18px; background: var(--bg); }
.concept .code { font-family: var(--mono); font-size: 12px; color: var(--faint); margin-left: 8px; }
.concept p { margin: 4px 0 0; color: var(--muted); }
main .concepts li { margin-bottom: 0; }
main ol li, main ul li { margin-bottom: 6px; }
@media (max-width: 600px) { .mast, main { padding-left: 18px; padding-right: 18px; } }
.site-footer { border-top: 1px solid var(--line); background: var(--raised); }
.site-footer p { max-width: var(--measure); margin: 0 auto; padding: 20px 32px; font-size: 14px; color: var(--muted); }
.cookie-choice { font: inherit; color: var(--gold-ink); background: none; border: 0; padding: 0; cursor: pointer; }
.cookie-choice:hover { text-decoration: underline; text-underline-offset: 3px; }
.consent { position: fixed; left: 16px; right: 16px; bottom: 16px; z-index: 25; max-width: 760px; margin: 0 auto; display: flex; flex-wrap: wrap;
  align-items: center; gap: 10px; padding: 14px 18px; background: var(--bg); border: 1px solid var(--line-strong); border-left: 3px solid var(--plum); border-radius: 2px; }
.consent[hidden] { display: none; }
.consent p { flex: 1 1 320px; margin: 0; font-size: 14px; color: var(--muted); }
.consent button { font: inherit; font-size: 14px; min-height: 36px; padding: 6px 14px; color: var(--ink); background: var(--raised); border: 1px solid var(--line-strong); border-radius: 2px; cursor: pointer; }
.table { overflow-x: auto; margin: 16px 0 24px; }
main table { border-collapse: collapse; width: 100%; font-size: 15px; }
main th, main td { text-align: left; vertical-align: top; padding: 8px 12px; border-bottom: 1px solid var(--line); }
main th { font-family: var(--mono); font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--plum); font-weight: 500; }
.table td:last-child, .table th:last-child { white-space: nowrap; }
main > table { display: block; overflow-x: auto; }

/* What the sibling has no need of: the guides' code, pictures and quotations. */
pre { background: var(--raised); border: 1px solid var(--line); border-radius: 2px; padding: 12px 14px; white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { font-size: 0.85em; }
:not(pre) > code { background: var(--raised); border-radius: 2px; padding: 0 3px; }
img { max-width: 100%; height: auto; border: 1px solid var(--line); border-radius: 2px; }
blockquote { margin: 1em 0; padding: 0 1em; border-left: 3px solid var(--plum); color: var(--muted); }
/* The front page (change 089): the editor and its three ways in, beside a picture of it. */
main:has(> .hero), body:has(.hero) :is(.mast, .site-footer p) { max-width: 1120px; }
.hero { display: grid; grid-template-columns: 1fr 1.1fr; gap: 44px; align-items: start; }
main:has(> .hero) h1 { font-size: clamp(2rem, 1.3rem + 2.2vw, 2.75rem); }
.ways { display: flex; flex-wrap: wrap; gap: 10px; margin: 22px 0 14px; }
.button { display: inline-block; padding: 12px 18px; border: 1px solid var(--line-strong); border-radius: 4px; font-weight: 500; color: var(--ink); background: var(--bg); }
.button:hover { border-color: var(--gold); text-decoration: none; }
.button.first { background: var(--gold); border-color: var(--gold); color: #ffffff; } .button.first:hover { background: #9a3412; }
.drop { border: 1.5px dashed var(--line-strong); border-radius: 4px; padding: 14px 18px; color: var(--muted); background: var(--raised); }
.drop.over { border-color: var(--gold); background: var(--gold-soft); }
.said:empty { display: none; }
.small { font-size: 14px; color: var(--muted); }
.shot img { display: block; width: 100%; height: auto; aspect-ratio: 1400 / 960; object-fit: cover; object-position: top; border-radius: 6px; }
.three { display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; } .two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 44px; }
.three h3 { font-size: 1.1rem; margin: 0 0 4px; } .three p { margin: 0; color: var(--muted); }
@media (max-width: 800px) { .hero, .three, .two { grid-template-columns: minmax(0, 1fr); gap: 20px; } }
.guide-source { color: var(--faint); font-size: 14px; }
"""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# The pages of the site, as its menu lists them: the key, the address from the site's top, and the words shown.
MENU = [('editor', 'editor/', 'Editor'), ('viewer', 'viewer/', 'Examples'), ('guides', 'guides/', 'Learn'),
        ('downloads', 'downloads/', 'Downloads')]
# The mark beside the name, a hollow orange diamond on the plum band as the sibling site draws it, as the tab's icon.
ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#4a2660"/><rect x="10" y="10" width="12" height="12" fill="none" stroke="#c2410c" stroke-width="3" transform="rotate(45 16 16)"/></svg>
"""


def _head(up: str, title: str, version: str, current: str = '', *, description: str, path: str = '') -> str:
    """The head every page shares: its release, its title, what search engines and shared links show, the tab's icon and
    the site's style. UP leads to the top. PATH is the page's place in the site, from which its one preferred address is
    made, so the copy at GitHub Pages' own address is not taken for a second site (R-18)."""
    e = html.escape
    address = SITE + path
    tags = [('name', 'description', description), ('property', 'og:type', 'website'), ('property', 'og:site_name', 'ProntoView'),
            ('property', 'og:locale', 'en_GB'), ('property', 'og:title', title), ('property', 'og:description', description),
            ('property', 'og:url', address), ('property', 'og:image', SITE + 'share.png'),
            ('property', 'og:image:alt', 'ProntoView, an online ontology editor and viewer, showing an ontology as a diagram'),
            ('name', 'twitter:card', 'summary_large_image')]
    about = ''.join(f'\n<meta {kind}="{name}" content="{e(words)}">' for kind, name, words in tags)
    about += f'\n<link rel="canonical" href="{e(address)}">'
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="prontoview-release" content="{e(version)}">
<title>{e(title)}</title>{about}
<link rel="icon" href="{up}mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}viewer/static/fonts.css">
<link rel="stylesheet" href="{up}site.css">
<script src="{up}analytics.js" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
{_masthead(up, current)}"""


def _masthead(up: str, current: str = '') -> str:
    """The masthead as the sibling site draws it: the mark, the maker and the product, leading to the front page, then
    the menu of the site's pages, the source and the maker's site."""
    current_page = ' aria-current="page"'
    items = [f'<a href="{up + href if up + href else "./"}"{current_page if key == current else ""}>{words}</a>'
             for key, href, words in MENU]
    items += [f'<a href="{REPOSITORY}">GitHub</a>', '<a href="https://dromologue.ai/">dromologue.ai</a>']
    return ('<header class="site-header"><div class="mast">'
            f'<a class="brand" href="{up or "./"}"><span class="mark" aria-hidden="true"></span>'
            '<span class="brand-word">Dromologue</span><span class="brand-product">ProntoView</span></a>'
            f'<nav class="site-nav" aria-label="Primary">{"".join(items)}</nav></div></header>')


def _footer(up: str) -> str:
    """The footer every page shares, as the sibling writes its own: who publishes it, its licence, and where every file is."""
    return ('<footer class="site-footer"><p>Published by <a href="https://dromologue.ai/">Dromologue</a> under the '
            '<a href="https://www.apache.org/licenses/LICENSE-2.0">Apache License 2.0</a>. The examples are under CC BY 4.0. Every '
            f'file is on the <a href="{up}downloads/">Downloads</a> page. '
            '<button type="button" class="cookie-choice" data-cookie-choice hidden>Cookie preferences</button></p></footer>')


def front_page(version: str) -> str:
    """The front page (R-19): the editor first, with the three ways in, then what else the release offers."""
    e = html.escape
    tag = f'v{version}'
    install = f"uv tool install 'prontoview[validate] @ git+{REPOSITORY}@{tag}'"
    skills = '\n'.join(f'<li><a href="skills/{e(name)}.zip" data-skill="{e(name)}">{e(name)}.zip</a>: {e(words)}</li>'
                       for name, words in SKILLS)
    head = _head('', 'Online ontology editor and viewer | ProntoView', version, 'overview', description=(
        'Create, open, edit and view ontologies in your browser, free. Download them, or sign in to save them. ProntoView is '
        'open source and works with OWL, RDF, SKOS and SHACL.'))
    return f"""{head}
<main id="main">
<p class="eyebrow">Open source, for OWL, RDF, SKOS and SHACL</p>
<h1>Create, edit and view ontologies online</h1>
<div class="hero">
<div>
<p class="lede">Open a file or start a new one. See it as a diagram, a table or a tree, change it, and download it as a standard file.</p>
<p class="ways"><a class="button first" href="editor/#new" data-start="create">Create new</a>
<a class="button" href="editor/" data-start="open" data-open>Open a file</a>
<a class="button" href="viewer/" data-start="example">Try an example</a></p>
<p class="drop" data-drop hidden>Or drop a file on this page: an ontology or a graph in Turtle, TriG, RDF/XML (.owl), JSON-LD, N-Triples or N-Quads</p>
<p class="said" role="status" data-said></p>
<p class="small">Free. <a href="editor/#account" data-start="account">Sign in</a> with {e(SAVING['ways'])} to save your ontologies and come back to them on any
computer. We store what you save in your {e(SAVING['label'])} account until you delete it (<a href="{e(SAVING['privacy'])}">privacy</a>). If you do not sign in,
your work is kept only in this browser and we store none of it.</p>
<p class="small">Did you work at our old address? <a href="{e(FORMER)}moving/">Bring that work here</a>.</p>
</div>
<picture class="shot"><source srcset="editor-dark.png" media="(prefers-color-scheme: dark)"><img src="editor.png" width="1400" height="1260" alt="The editor showing a small ontology: a diagram of the class Shift and what it links to, with its details beside it"></picture>
</div>
<h2>What you can do here</h2>
<div class="three">
<div><h3>Start or open</h3><p>Begin a vocabulary, a taxonomy or an ontology, or open one made in Protégé or another tool.</p></div>
<div><h3>Edit and check</h3><p>Add classes, links, details and rules in plain words. Undo any change. Check records against the rules.</p></div>
<div><h3>Keep it</h3><p>Your work is there when you come back in the same browser. Sign in with {e(SAVING['ways'])} to save it in a {e(SAVING['label'])} account and open it on any computer. Download it as a file, in Turtle or another open format, at any time.</p></div>
</div>
<div class="two">
<section><h2>Use it on your own computer</h2>
<p>The same editor, with a guided wizard, larger files and changes proposed on GitHub. You need Python 3.11 or later and
<a href="https://docs.astral.sh/uv/getting-started/installation/">uv</a>.</p>
<pre><code>{e(install, quote=False)}
prontoview wizard my-ontology --workspace ~/ontologies --open</code></pre>
<p><a href="downloads/" data-start="downloads">Download the viewer and every other file</a></p></section>
<section><h2>Build with an AI app</h2>
<p>Add the ontology skills to an AI app that takes Agent Skills, such as Claude, and ask it: "Build an ontology with me."
Then open the result here.</p>
<p><a href="{e(ONTOLOGY_SKILLS)}" data-skills-site>Get the six ontology skills</a> from the ontology site.</p>
<p>If the app can run ProntoView on your computer, add ProntoView's own skill too:</p>
<ul>
{skills}
</ul></section>
</div>
<h2>New to ontologies?</h2>
<p>Read <a href="guides/introduction.html">an introduction</a>, follow <a href="guides/build-your-own.html">a step-by-step
guide to building your own</a>, or see <a href="guides/">every guide</a>.</p>
<p class="small">Release <strong data-release>{e(tag)}</strong>. This site is published by that release, from the same commit. The
source is on <a href="{e(REPOSITORY)}">GitHub</a>.</p>
</main>
{_footer('')}
<script src="start.js" defer></script>
</body>
</html>
"""


def page_name(path: str) -> str:
    """The name of a guide's page: its file's name, or its folder's for a skill's SKILL.md."""
    source = Path(path)
    return source.parent.name if source.name == 'SKILL.md' else source.stem


def _guide_list(prefix: str = 'guides/') -> str:
    """The guides as the sibling lists its concepts: a card each, its title linked and its summary beneath."""
    e = html.escape
    items = []
    for path, words in GUIDES:
        title, _, summary = words.partition(': ')
        more = f'<p>{e(summary[:1].upper() + summary[1:])}.</p>' if summary else ''
        items.append(f'<li class="concept"><a href="{e(prefix + page_name(path))}.html">{e(title)}</a>{more}</li>')
    return '<ul class="concepts guides">\n' + '\n'.join(items) + '\n</ul>'


def _summary(path: str) -> str:
    """What the guide at PATH holds, in a sentence for search engines, from the words the list of guides uses."""
    return f'{dict(GUIDES)[path]}. A guide from ProntoView, the open-source ontology editor and viewer.'


def sitemap() -> str:
    """The site's pages for search engines, each at its preferred address."""
    paths = ['', 'editor/', 'viewer/', 'guides/', *(f'guides/{page_name(p)}.html' for p, _ in GUIDES), 'downloads/']
    rows = '\n'.join(f'<url><loc>{html.escape(SITE + p)}</loc></url>' for p in paths)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}\n</urlset>\n'


def _slug(words: str, taken: dict[str, int]) -> str:
    """A heading's anchor, made as GitHub makes it, so a link written for the repository finds the same heading here."""
    base = re.sub(r'[^\w\- ]', '', words.strip().lower()).replace(' ', '-')
    count = taken.get(base, 0)
    taken[base] = count + 1
    return base if count == 0 else f'{base}-{count}'


def _target(href: str, source: str, tag: str, pictures: set[str]) -> str:
    """Where a link in the guide at SOURCE leads on the site: another guide's page, a picture copied beside the pages, or
    the repository's file at the release's tag. An address with a scheme, or an anchor in the same page, is kept."""
    if not href or href.startswith('#') or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', href):
        return href
    path, _, anchor = href.partition('#')
    resolved = (Path('/') / Path(source).parent / path).resolve().relative_to('/').as_posix()
    anchor = f'#{anchor}' if anchor else ''
    pages = {p: page_name(p) for p, _ in GUIDES}
    if resolved in pages:
        return f'{pages[resolved]}.html{anchor}'
    if resolved.startswith('docs/images/'):
        pictures.add(resolved)
        return 'images/' + resolved[len('docs/images/'):]
    kind = 'tree' if (ROOT / resolved).is_dir() else 'blob'
    return f'{REPOSITORY}/{kind}/{tag}/{resolved}{anchor}'


def render_guide(path: str, version: str, pictures: set[str]) -> str:
    """The guide at PATH as a page of the site. Raw HTML in the Markdown is shown as text, never as markup."""
    from markdown_it import MarkdownIt
    e = html.escape
    tag = f'v{version}'
    text = (ROOT / path).read_text(encoding='utf-8')
    if text.startswith('---\n'):
        text = text[text.index('\n---\n', 4) + 5:]
    md = MarkdownIt('commonmark', {'html': False}).enable('table')
    tokens = md.parse(text)
    taken: dict[str, int] = {}
    title = page_name(path)
    for i, token in enumerate(tokens):
        if token.type == 'heading_open':
            words = ''.join(c.content for c in tokens[i + 1].children or [] if c.type in ('text', 'code_inline'))
            token.attrSet('id', _slug(words, taken))
            if token.tag == 'h1' and title == page_name(path):
                title = words
        for child in [token, *(token.children or [])]:
            if child.type == 'link_open':
                child.attrSet('href', _target(str(child.attrGet('href')), path, tag, pictures))
            elif child.type == 'image':
                child.attrSet('src', _target(str(child.attrGet('src')), path, tag, pictures))
    body = md.renderer.render(tokens, md.options, {})
    source = f'{REPOSITORY}/blob/{tag}/{path}'
    return f"""{_head('../', f'{title} | ProntoView', version, 'guides', description=_summary(path), path=f'guides/{page_name(path)}.html')}
<main id="main">
<p class="eyebrow"><a href="./">Guides</a></p>
{body}
<p class="guide-source">This guide is <a href="{e(source)}">{e(path)}</a> in release {e(tag)}.</p>
</main>
{_footer('../')}
</body>
</html>
"""


def guides_index(version: str) -> str:
    e = html.escape
    return f"""{_head('../', 'Ontology guides | ProntoView', version, 'guides', path='guides/', description=(
        'Guides to ontologies and to ProntoView: what an ontology is, how to build one step by step, and every view and form.'))}
<main id="main">
<p class="eyebrow">Guides</p>
<h1>Guides</h1>
<p class="lede">Every guide of release v{e(version)}, from what an ontology is to how an agent uses ProntoView.</p>
{_guide_list('')}
</main>
{_footer('../')}
</body>
</html>
"""


def write_guides(out: Path, version: str) -> dict[str, str]:
    """Write every guide's page, the list of guides and the pictures they show; return each page's SHA-256 by name."""
    folder = out / 'guides'
    folder.mkdir(parents=True, exist_ok=True)
    pictures: set[str] = set()
    digests = {}
    for path, _ in GUIDES:
        page = render_guide(path, version, pictures).encode('utf-8')
        (folder / f'{page_name(path)}.html').write_bytes(page)
        digests[page_name(path)] = _sha(page)
    (folder / 'index.html').write_text(guides_index(version), encoding='utf-8')
    for picture in sorted(pictures):
        target = folder / 'images' / picture[len('docs/images/'):]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / picture, target)
    return digests


# The examples the viewer shows, offered as Turtle on the Downloads page: the file's name, then what it is.
EXAMPLES = [('dromologue.ttl', "The Dromologue ontology, a framework with no business in it: its top concepts, its method vocabulary and its Operators core with their rules"),
            ('tool-library.ttl', "A small, made-up lending library, the builder kit's example: its ontology, its rules and its records")]


def _size(n: int) -> str:
    """A file's size in the words the Downloads page uses: whole kilobytes, or megabytes to one place past 1 MB."""
    return f'{n / 1_000_000:.1f} MB' if n >= 1_000_000 else f'{max(1, round(n / 1000))} KB'


def downloads_page(version: str, out: Path) -> str:
    """The Downloads page: every file the release publishes, with what it is, its format and its size."""
    e = html.escape
    tag = f'v{version}'

    def row(href: str, path: Path, words: str, kind: str) -> str:
        return (f'<tr><td><a href="{e(href)}">{e(path.name)}</a></td><td>{e(words)}</td>'
                f'<td class="format">{e(kind)}</td><td class="size">{_size(path.stat().st_size)}</td></tr>')

    head = '<thead><tr><th scope="col">File</th><th scope="col">What it is</th><th scope="col">Format</th><th scope="col">Size</th></tr></thead>'
    install = f"uv tool install 'prontoview[validate] @ git+{REPOSITORY}@{tag}'"
    skills = [row(f'../skills/{name}.zip', out / 'skills' / f'{name}.zip', words, 'Agent Skills') for name, words in SKILLS]
    examples = [row(name, out / 'downloads' / name, words, 'Turtle (OWL, SHACL)') for name, words in EXAMPLES]
    examples.append(row('SHA256SUMS', out / 'downloads/SHA256SUMS', 'The SHA-256 of every file on this page', 'Text'))
    return f"""{_head('../', 'Downloads | ProntoView', version, 'downloads', path='downloads/', description=(
        'Download ProntoView, the open-source ontology editor and viewer, to run on your own computer, with its skill for AI '
        'apps and its example ontologies.'))}
<main id="main">
<p class="eyebrow">Downloads</p>
<h1>Downloads</h1>
<p class="lede">The viewer, release {e(tag)}, and the files it publishes on this site.</p>
<h2>The viewer</h2>
<p>You need Python 3.11 or later and <a href="https://docs.astral.sh/uv/getting-started/installation/">uv</a>. Install
this release with:</p>
<pre><code>{e(install, quote=False)}</code></pre>
<p>The Python package, with its digests and provenance, is on the <a href="{e(REPOSITORY)}/releases/tag/{e(tag)}">release
page</a>. If your AI app can run ProntoView on your computer, add ProntoView's own skill, which runs the viewer's wizard
with you:</p>
<div class="table"><table>{head}<tbody>
{chr(10).join(skills)}
</tbody></table></div>
<h2>Ontology skills</h2>
<p>The skills that build, test, extend and map an ontology with you are published, at their latest, on
<a href="{e(ONTOLOGY_SKILLS)}" data-skills-site>the ontology site</a>. Download them there: ProntoView does not offer a
second copy.</p>
<h2>Examples and digests</h2>
<p>The two examples the viewer shows, both under CC BY 4.0. Open either in ProntoView, or in any tool that reads Turtle.</p>
<div class="table"><table>{head}<tbody>
{chr(10).join(examples)}
</tbody></table></div>
<p>Check a download with <code>sha256sum -c SHA256SUMS</code> from the top of a copy of this site.</p>
</main>
{_footer('../')}
</body>
</html>
"""


def write(out: Path, skills: Path) -> dict:
    """Write the site into OUT and return what release.json says."""
    if out.exists():
        shutil.rmtree(out)
    viewer = out / 'viewer'
    work = out.parent / f'.{out.name}-sources'
    work.mkdir(parents=True, exist_ok=True)
    downloads = out / 'downloads'
    try:
        dromologue, tools = work / 'dromologue.ttl', work / 'tool-library.ttl'
        for joined, files in ((dromologue, DROMOLOGUE), (tools, TOOL_LIBRARY)):
            joined.write_text('\n'.join(f.read_text(encoding='utf-8') for f in files), encoding='utf-8')
        from prontoview.cli import main as prontoview
        # One source for each example, its records in it: the page's Data switch shows them (issue #52).
        shown = ['--source', f'dromologue={dromologue}', '--source', f'tool-library={tools}',
                 '--title', 'dromologue=The Dromologue ontology',
                 '--description', 'dromologue=A framework with no business in it: the top concepts every ontology sits under, the method vocabulary and the Operators core.',
                 '--title', 'tool-library=A tool library, a fictional example',
                 '--description', 'tool-library=A small lending library: its ontology, its rules and its records.',
                 '--home', '../', '--home-label', 'ProntoView']
        # The same page twice: the viewer opens on the examples, the editor on its start page (change 089).
        for place, about, more in (
                (viewer, 'Two example ontologies to look round, as a diagram, a table, a tree and text: the Dromologue ontology and a small tool library.',
                 ['--page-title', 'Example ontologies | ProntoView']),
                (out / 'editor', 'Create an ontology, a taxonomy or a vocabulary in your browser, or open an OWL, Turtle or JSON-LD file, edit it and download it.',
                 ['--page-title', 'Ontology editor | ProntoView', '--start', '--save-to', SAVING['to'], '--save-label', SAVING['label'],
                  '--save-client', CLIENT['client_id'], '--save-ways', SAVING['ways']])):
            if code := prontoview(['publish', str(place), *shown, *more]):
                raise SystemExit(f'publishing the {place.name} failed ({code})')
            page = (place / 'index.html').read_text(encoding='utf-8')
            if place.name == 'editor':  # the way to what a visitor made at the site's old addresses (R-22)
                page = page.replace('</body>', '<script src="../came.js"></script>\n</body>', 1)
            (place / 'index.html').write_text(page.replace('</title>', '</title>\n'
                f'<meta name="description" content="{html.escape(about)}">\n<link rel="canonical" href="{SITE}{place.name}/">', 1), encoding='utf-8')
        downloads.mkdir()
        shutil.copyfile(dromologue, downloads / 'dromologue.ttl')
        shutil.copyfile(tools, downloads / 'tool-library.ttl')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    (out / 'skills').mkdir()
    for name, _ in SKILLS:
        source = skills / f'{name}.zip'
        if not source.is_file():
            raise SystemExit(f'{source} is missing: write the skills with `prontoview skills --zip` first')
        shutil.copyfile(source, out / 'skills' / source.name)
    files = [f'skills/{name}.zip' for name, _ in SKILLS] + [f'downloads/{name}' for name, _ in EXAMPLES]
    (downloads / 'SHA256SUMS').write_text(''.join(f'{_sha((out / f).read_bytes())}  {f}\n' for f in files))
    from prontoview import __version__
    (downloads / 'index.html').write_text(downloads_page(__version__, out))
    (out / 'mark.svg').write_text(ICON)
    (out / 'index.html').write_text(front_page(__version__))
    guides = write_guides(out, __version__)
    (out / 'site.css').write_text(STYLE.lstrip())
    (out / 'sitemap.xml').write_text(sitemap())
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n')
    (out / 'handover').mkdir()
    (out / 'moving').mkdir()
    for name in ('analytics.js', 'start.js', 'came.js', 'share.png', *HANDOVER, *MOVING):
        shutil.copyfile(STATIC / name, out / name)
    # The front page shows the editor as the README does, in light and dark, from the pictures held to the look (R-17).
    for name, taken in PICTURES.items():
        shutil.copyfile(ROOT / 'docs/images' / taken, out / name)
    (out / 'client.json').write_text(json.dumps(CLIENT, indent=2) + '\n')
    (out / '.nojekyll').write_text('')
    record = {'release': __version__, 'app.js': _sha((viewer / 'static/app.js').read_bytes()),
              'skills': {name: _sha((out / 'skills' / f'{name}.zip').read_bytes()) for name, _ in SKILLS},
              'guides': guides,
              'site': {name: _sha((out / name).read_bytes()) for name in ('analytics.js', 'start.js', 'came.js', *HANDOVER, *MOVING, 'share.png', 'sitemap.xml', 'robots.txt', 'client.json', *PICTURES, 'viewer/static/formats.js',
                                                                          'editor/index.html', 'editor/static/app.js', 'editor/static/formats.js')},
              'downloads': {name: _sha((downloads / name).read_bytes()) for name in sorted(p.name for p in downloads.iterdir())}}
    (out / 'release.json').write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    return record


def problems(fetch, base: str, record: dict) -> list[str]:
    """What the site at BASE serves that differs from RECORD, in words; fetch(url) gives the bytes or raises OSError."""
    base = base if base.endswith('/') else base + '/'
    found = []
    try:
        served = json.loads(fetch(base + 'release.json'))
    except (OSError, ValueError):
        return [f'{base} serves no release.json']
    if served != record:
        found.append(f"{base} names release {served.get('release')}, not the {record['release']} just built")
    checks = [('viewer/static/app.js', record['app.js'], "the viewer's script")]
    checks += [(f'skills/{name}.zip', digest, f'the skill {name}') for name, digest in record['skills'].items()]
    checks += [(f'guides/{name}.html', digest, f'the guide {name}') for name, digest in record.get('guides', {}).items()]
    checks += [(f'downloads/{name}', digest, f'the download {name}') for name, digest in record.get('downloads', {}).items()]
    checks += [(name, digest, f"the site's {name}") for name, digest in record.get('site', {}).items()]
    for path, digest, what in checks:
        try:
            if _sha(fetch(base + path)) != digest:
                found.append(f'{what} at {base + path} is not the release\'s')
        except OSError:
            found.append(f'{what} is missing at {base + path}')
    try:
        page = fetch(base).decode('utf-8', 'replace')
        if f'<meta name="prontoview-release" content="{record["release"]}">' not in page:
            found.append(f'the front page at {base} does not name release {record["release"]}')
    except OSError:
        found.append(f'{base} does not answer')
    return found


def _fetch(url: str) -> bytes:
    # A cache-busting query, so a page cached by the host's network before the deploy is not taken for the new one.
    request = urllib.request.Request(f'{url}?release-check={int(time.time())}', headers={'User-Agent': 'prontoview-release-check'})
    with urllib.request.urlopen(request, timeout=60) as answer:
        return answer.read()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    w = sub.add_parser('write')
    w.add_argument('out', type=Path)
    w.add_argument('--skills', type=Path, required=True, help='The folder `prontoview skills --zip` wrote')
    c = sub.add_parser('check')
    c.add_argument('url')
    c.add_argument('record', type=Path, help="The release.json the site was written with")
    c.add_argument('--wait', type=int, default=300, help='Seconds to keep trying while a new deploy reaches the host')
    args = parser.parse_args(argv)
    if args.command == 'write':
        print(json.dumps(write(args.out, args.skills)))
        return 0
    record = json.loads(args.record.read_text())
    end = time.time() + args.wait
    while True:
        found = problems(_fetch, args.url, record)
        if not found or time.time() >= end:
            break
        time.sleep(15)
    print(json.dumps({'url': args.url, 'release': record['release'], 'problems': found}))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
