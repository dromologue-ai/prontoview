"""Write and check ProntoView's own site, which each release publishes from its own commit (change 061).

The site is built only from the release being made, so it cannot drift from the repository: its front page names that
release, offers the skills that release carries, shows its guides as pages of the site (change 068), and opens the viewer, a
published view (`prontoview publish`) of two fictional examples with that release's page: Calderbank, a made-up firm's
ontology and records (`examples/calderbank/`, change 066), and the builder kit's small tool library, each one source
with its records in it (issue #52). A file, `release.json`, names the release and the SHA-256 of the viewer's script and of each guide's page, so the check that ends
each release can tell that the live site serves exactly what was built.

Every page carries the viewer's mark and name, a menu of the site's pages and the mark as the tab's icon (issue #54,
change 077). A Downloads page lists every file the release publishes, with what it is, its format and its size: all the
skills in one zip, each skill's zip, both examples as Turtle, and SHA256SUMS, the digest of each (issue #55).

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
KIT = ROOT / 'builder/kit'
CALDERBANK = ROOT / 'examples/calderbank'
CALDERBANK_ONTOLOGY = ('vocabulary.ttl.gz', 'graph.ttl.gz', 'shapes.ttl.gz')
SKILLS = [('create-an-agent-skill', 'Package one part of the ontology and one role as a skill an AI app can use.'),
          ('create-an-ontology', 'Build an ontology with you from a blank page, in seven tasks and one of five designs.'),
          ('create-an-ontology-from-documents', 'Draw the terms from your own documents, then build the ontology from them.'),
          ('extend-an-ontology', 'Add to an ontology you already have, and set the version the change needs.'),
          ('map-an-ontology-to-data', 'Map the ontology onto your data sources, with provenance and a check against its rules.'),
          ('prontoview-ontology-wizard', "Run ProntoView's wizard with you and show you the result."),
          ('test-an-ontology', 'Check an ontology project and report every finding with its place and its fix.')]
# Each guide the site shows as a page, in the order the front page lists them. A guide's page is guides/NAME.html, where
# NAME is its file's name, or its folder's for a skill's SKILL.md (see page_name).
GUIDES = [('docs/introduction.md', 'An introduction to ontologies: what they are, why agents need them, and the standards'),
          ('docs/build-your-own.md', 'Build your own ontology: a step-by-step guide'),
          ('docs/wizard.md', 'The wizard, one question at a time'),
          ('docs/using.md', 'Using ProntoView: every view and form'),
          ('docs/hosting.md', 'Show ontologies on your own site'),
          ('skills/create-an-ontology/SKILL.md', 'The create-an-ontology method in full'),
          ('docs/worked-example.md', "Worked example: an implementer's records, viewed and edited"),
          ('docs/data-authoring.md', 'The data authoring interface'),
          ('docs/agents.md', 'ProntoView for an AI agent')]

STYLE = """
body { margin: 0; font-family: "IBM Plex Sans", "Helvetica Neue", Arial, sans-serif; color: #1d1b19; background: #fff; line-height: 1.55; }
.site-header { background: #4a2660; color: #fff; padding: 12px 24px; }
.mast { max-width: 880px; margin: 0 auto; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px; }
.site-header a { color: #fff; text-decoration: none; }
.brand { display: flex; align-items: center; gap: 10px; font-weight: 600; font-size: 1.05rem; }
.mark { width: 14px; height: 14px; margin: 0 4px; flex: none; background: #c2410c; border: 2px solid #fff; transform: rotate(45deg); }
.site-nav { display: flex; flex-wrap: wrap; gap: 4px 18px; font-size: 0.95rem; }
.site-nav a { color: #e6dbef; padding: 4px 0; }
.site-nav a:hover { color: #fff; text-decoration: underline; text-underline-offset: 3px; }
.site-nav a[aria-current="page"] { color: #fff; box-shadow: inset 0 -2px 0 #fff; }
.site-header a:focus-visible { outline-color: #fff; }
.size, .format { white-space: nowrap; }
main { max-width: 880px; margin: 0 auto; padding: 24px; }
h1 { font-size: 2.2rem; margin: 0.4em 0 0.2em; } h2 { margin-top: 1.8em; border-top: 1px solid #e7e4e0; padding-top: 0.8em; }
.lead { font-size: 1.15rem; color: #55504a; }
.buttons { display: flex; flex-wrap: wrap; gap: 10px; margin: 18px 0; }
.button { display: inline-block; padding: 10px 16px; border-radius: 6px; border: 1px solid #c2410c; color: #c2410c; text-decoration: none; font-weight: 500; }
.button.primary { background: #c2410c; color: #fff; }
.button:focus-visible, a:focus-visible { outline: 3px solid #c2410c; outline-offset: 2px; }
a { color: #b23c0b; }
nav { font-size: 0.95rem; color: #6f6962; margin-top: 8px; }
code { background: #f6f5f3; border-radius: 4px; padding: 0 3px; font-size: 0.92em; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; display: block; overflow-x: auto; margin: 1em 0; }
th, td { border: 1px solid #e7e4e0; padding: 6px 10px; text-align: left; vertical-align: top; }
th { background: #f6f5f3; }
img { max-width: 100%; height: auto; border: 1px solid #e7e4e0; border-radius: 6px; }
blockquote { margin: 1em 0; padding: 0 1em; border-left: 4px solid #e7e4e0; color: #55504a; }
.guide-source { color: #6f6962; font-size: 0.9rem; }
pre { background: #f6f5f3; border: 1px solid #e7e4e0; border-radius: 6px; padding: 10px; white-space: pre-wrap; overflow-wrap: anywhere; }
footer { max-width: 880px; margin: 0 auto; padding: 24px; color: #6f6962; font-size: 0.9rem; }
"""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# The pages of the site, as its menu lists them: the key, the address from the site's top, and the words shown.
MENU = [('viewer', 'viewer/', 'Viewer'), ('guides', 'guides/', 'Guides'), ('downloads', 'downloads/', 'Downloads')]
# The mark the viewer draws beside its name, an orange diamond edged in white, as the tab's icon.
ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#4a2660"/><rect x="9" y="9" width="14" height="14" fill="#c2410c" stroke="#fff" stroke-width="2.5" transform="rotate(45 16 16)"/></svg>
"""


def _head(up: str, title: str, version: str, current: str = '', description: str = '') -> str:
    """The head every page shares: its release, its title, the tab's icon and the site's style. UP leads to the top."""
    e = html.escape
    about = f'\n<meta name="description" content="{e(description)}">' if description else ''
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
</head>
<body>
{_masthead(up, current)}"""


def _masthead(up: str, current: str = '') -> str:
    """The viewer's mark and name, leading to the front page, then the menu of the site's pages and its source."""
    items = [f'<a href="{up}{href}"{' aria-current="page"' if key == current else ''}>{words}</a>' for key, href, words in MENU]
    items.append(f'<a href="{REPOSITORY}">GitHub</a>')
    return ('<header class="site-header"><div class="mast">'
            f'<a class="brand" href="{up or "./"}"><span class="mark" aria-hidden="true"></span><span class="brand-word">ProntoView</span></a>'
            f'<nav class="site-nav" aria-label="Site">{"".join(items)}</nav></div></header>')


def front_page(version: str) -> str:
    e = html.escape
    tag = f'v{version}'
    install = f"uv tool install 'prontoview[validate] @ git+{REPOSITORY}@{tag}'"
    skills = '\n'.join(f'<li><a href="skills/{e(name)}.zip" data-skill="{e(name)}">{e(name)}.zip</a>: {e(words)}</li>'
                       for name, words in SKILLS)
    guides = _guide_list()
    head = _head('', 'ProntoView: an open ontology viewer and editor', version, description=(
        'ProntoView is an open-source ontology viewer, ontology editor and SHACL validator. Build your own ontology in the '
        'browser, with an AI app or on your computer.'))
    return f"""{head}
<main>
<h1>ProntoView</h1>
<p class="lead">An open-source ontology viewer, ontology editor and SHACL validator. It reads OWL 2, RDF and RDFS, draws an
ontology in the VOWL 2 notation, browses SKOS taxonomies and checks records against SHACL rules. Every picture has a text
view usable by keyboard and screen reader.</p>
<p>Release <strong data-release>{e(tag)}</strong>. This site is published by that release, from the same commit.</p>
<div class="buttons">
<a class="button primary" href="viewer/">Open the viewer</a>
<a class="button" href="viewer/#build">Build your own</a>
<a class="button" href="guides/introduction.html">An introduction to ontologies</a>
<a class="button" href="{e(REPOSITORY)}">Source on GitHub</a>
</div>
<p>New to ontologies? <a href="guides/introduction.html">An introduction to ontologies</a> says what they are, why an
agent needs one and which open standards they are written in.</p>
<h2>Build your own ontology</h2>
<p>There are three ways. Each gives you Turtle files, the standard text form of an ontology, that open in ProntoView anywhere.</p>
<ol>
<li><strong>In the browser.</strong> <a href="viewer/#build">Open the viewer</a> and choose Build your own. What you make stays in your browser until you download it.</li>
<li><strong>With an AI app.</strong> Download the skills below and add them to an AI app that takes Agent Skills, such as Claude. Then ask it: "Build an ontology with me."</li>
<li><strong>On your computer.</strong> Install ProntoView and run its wizard.</li>
</ol>
<h2>Download the skills</h2>
<p>Take <a href="downloads/prontoview-skills.zip">all seven skills in one zip</a>, or one at a time below. The
<a href="downloads/">Downloads</a> page lists every file of this release, with its size and its SHA-256.</p>
<ul>
{skills}
</ul>
<h2>Install</h2>
<p>You need Python 3.11 or later and <a href="https://docs.astral.sh/uv/getting-started/installation/">uv</a>.</p>
<pre><code>{e(install, quote=False)}
prontoview wizard my-ontology --workspace ~/ontologies --open</code></pre>
<p>Every file of this release, with its digests and provenance, is on the <a href="{e(REPOSITORY)}/releases/tag/{e(tag)}">release page</a>.</p>
<h2>Guides</h2>
{guides}
</main>
<footer>ProntoView is open source under the Apache License 2.0. The examples in the viewer, Calderbank and a tool library, are fictional.</footer>
</body>
</html>
"""


def page_name(path: str) -> str:
    """The name of a guide's page: its file's name, or its folder's for a skill's SKILL.md."""
    source = Path(path)
    return source.parent.name if source.name == 'SKILL.md' else source.stem


def _guide_list(prefix: str = 'guides/') -> str:
    e = html.escape
    items = '\n'.join(f'<li><a href="{e(prefix + page_name(path))}.html">{e(words)}</a></li>' for path, words in GUIDES)
    return f'<ul class="guides">\n{items}\n</ul>'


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
    return f"""{_head('../', f'{title} | ProntoView', version, 'guides')}
<main>
<nav aria-label="Where you are"><a href="../">ProntoView</a> / <a href="./">Guides</a></nav>
{body}
<p class="guide-source">This guide is <a href="{e(source)}">{e(path)}</a> in release {e(tag)}.</p>
</main>
<footer>ProntoView is open source under the Apache License 2.0. <a href="./">Every guide</a> · <a href="../viewer/">Open the viewer</a></footer>
</body>
</html>
"""


def guides_index(version: str) -> str:
    e = html.escape
    return f"""{_head('../', 'Guides | ProntoView', version, 'guides')}
<main>
<nav aria-label="Where you are"><a href="../">ProntoView</a> / Guides</nav>
<h1>Guides</h1>
<p class="lead">Every guide of release v{e(version)}, from what an ontology is to how an agent uses ProntoView.</p>
{_guide_list('')}
</main>
<footer>ProntoView is open source under the Apache License 2.0.</footer>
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


def _calderbank(work: Path) -> Path:
    """Calderbank as one Turtle file, the form `prontoview publish` reads: its three ontology files joined as written, then
    its records, taken out of their named graphs and written as Turtle with the same prefixes. The page tells the two
    apart by its layers, so the records are what the example's Data switch shows (issue #52). The ontology files name
    no blank node, so the records' own cannot meet one of theirs. The statements are the files' own, unchanged."""
    import gzip
    import pyoxigraph as ox
    texts = [gzip.decompress((CALDERBANK / name).read_bytes()).decode('utf-8') for name in CALDERBANK_ONTOLOGY]
    prefixes = dict(re.findall(r'^@prefix ([\w-]*): <([^>]*)> \.$', texts[0], re.M))
    triples = sorted({ox.Triple(q.subject, q.predicate, q.object) for q in
                      ox.parse(gzip.decompress((CALDERBANK / 'records.nq.gz').read_bytes()), ox.RdfFormat.N_QUADS)}, key=str)
    records = ox.serialize(triples, format=ox.RdfFormat.TURTLE, prefixes=prefixes).decode('utf-8')
    merged = work / 'calderbank.ttl'
    merged.write_text('\n'.join([*texts, records]), encoding='utf-8')
    return merged


# The examples the viewer shows, offered as Turtle on the Downloads page: the file's name, then what it is.
EXAMPLES = [('calderbank.ttl', "Calderbank, a made-up firm: its ontology, its rules and its records, in one file"),
            ('tool-library.ttl', "A small lending library, the builder kit's example: its ontology, its rules and its records")]
ALL_SKILLS = 'prontoview-skills.zip'


def _size(n: int) -> str:
    """A file's size in the words the Downloads page uses: whole kilobytes, or megabytes to one place past 1 MB."""
    return f'{n / 1_000_000:.1f} MB' if n >= 1_000_000 else f'{max(1, round(n / 1000))} KB'


def all_skills_zip(skills: Path, target: Path) -> None:
    """Every skill in one zip: each skill's zip copied in whole, its one top folder named as the skill, so the zip
    unpacks into a skills folder as the separate zips do. Entries keep their own dates, so the same skills give the same bytes."""
    import zipfile
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as whole:
        for name, _ in SKILLS:
            with zipfile.ZipFile(skills / f'{name}.zip') as one:
                for info in one.infolist():
                    whole.writestr(info, one.read(info))


def downloads_page(version: str, out: Path) -> str:
    """The Downloads page: every file the release publishes, with what it is, its format and its size."""
    e = html.escape
    tag = f'v{version}'

    def row(href: str, path: Path, words: str, kind: str) -> str:
        return (f'<tr><td><a href="{e(href)}">{e(path.name)}</a></td><td>{e(words)}</td>'
                f'<td class="format">{e(kind)}</td><td class="size">{_size(path.stat().st_size)}</td></tr>')

    head = '<thead><tr><th scope="col">File</th><th scope="col">What it is</th><th scope="col">Format</th><th scope="col">Size</th></tr></thead>'
    skills = [row(ALL_SKILLS, out / 'downloads' / ALL_SKILLS, 'All seven skills in one zip', 'Agent Skills')]
    skills += [row(f'../skills/{name}.zip', out / 'skills' / f'{name}.zip', words, 'Agent Skills') for name, words in SKILLS]
    examples = [row(name, out / 'downloads' / name, words, 'Turtle (OWL, SHACL)') for name, words in EXAMPLES]
    examples.append(row('SHA256SUMS', out / 'downloads/SHA256SUMS', 'The SHA-256 of every file on this page', 'Text'))
    return f"""{_head('../', 'Downloads | ProntoView', version, 'downloads')}
<main>
<nav aria-label="Where you are"><a href="../">ProntoView</a> / Downloads</nav>
<h1>Downloads</h1>
<p class="lead">Every file release {e(tag)} publishes on this site: the skills that build an ontology with you, and the
two fictional examples the viewer shows.</p>
<h2>Ontology skills</h2>
<p>Each skill is an Agent Skills skill that an AI app such as Claude can load and run with you. Unzip a skill into your
app's skills folder, or upload its zip as a skill. Most of them use test-an-ontology, so the zip of all seven is the
simplest start.</p>
<table>{head}<tbody>
{chr(10).join(skills)}
</tbody></table>
<h2>Examples and digests</h2>
<p>Both examples are made up. Open either in ProntoView, or in any tool that reads Turtle.</p>
<table>{head}<tbody>
{chr(10).join(examples)}
</tbody></table>
<p>Check a download with <code>sha256sum -c SHA256SUMS</code> from the top of a copy of this site. The Python package,
with its digests and provenance, is on the <a href="{e(REPOSITORY)}/releases/tag/{e(tag)}">release page</a>; install
it with uv as the <a href="../">front page</a> shows.</p>
</main>
<footer>ProntoView is open source under the Apache License 2.0. The examples are fictional.</footer>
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
        calderbank = _calderbank(work)
        tools = work / 'tool-library.ttl'
        tools.write_text('\n'.join((KIT / name).read_text() for name in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl')))
        from prontoview.cli import main as prontoview
        # One source for each example, its records in it: the page's Data switch shows them (issue #52).
        code = prontoview(['publish', str(viewer), '--source', f'calderbank={calderbank}', '--source', f'tool-library={tools}',
                           '--title', 'calderbank=Calderbank, a fictional example',
                           '--description', 'calderbank=A made-up firm: its ontology, its rules and its records, checked against them.',
                           '--title', 'tool-library=A tool library, a fictional example',
                           '--description', 'tool-library=A small lending library: its ontology, its rules and its records.',
                           '--home', '../', '--home-label', 'ProntoView', '--page-title', 'ProntoView viewer'])
        if code:
            raise SystemExit(f'publishing the viewer failed ({code})')
        downloads.mkdir()
        shutil.copyfile(calderbank, downloads / 'calderbank.ttl')
        shutil.copyfile(tools, downloads / 'tool-library.ttl')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    (out / 'skills').mkdir()
    for name, _ in SKILLS:
        source = skills / f'{name}.zip'
        if not source.is_file():
            raise SystemExit(f'{source} is missing: write the skills with `prontoview skills --zip` first')
        shutil.copyfile(source, out / 'skills' / source.name)
    all_skills_zip(out / 'skills', downloads / ALL_SKILLS)
    files = [f'skills/{name}.zip' for name, _ in SKILLS] + [f'downloads/{name}' for name in (ALL_SKILLS, *(n for n, _ in EXAMPLES))]
    (downloads / 'SHA256SUMS').write_text(''.join(f'{_sha((out / f).read_bytes())}  {f}\n' for f in files))
    from prontoview import __version__
    (downloads / 'index.html').write_text(downloads_page(__version__, out))
    (out / 'mark.svg').write_text(ICON)
    (out / 'index.html').write_text(front_page(__version__))
    guides = write_guides(out, __version__)
    (out / 'site.css').write_text(STYLE.lstrip())
    (out / '.nojekyll').write_text('')
    record = {'release': __version__, 'app.js': _sha((viewer / 'static/app.js').read_bytes()),
              'skills': {name: _sha((out / 'skills' / f'{name}.zip').read_bytes()) for name, _ in SKILLS},
              'guides': guides,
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
