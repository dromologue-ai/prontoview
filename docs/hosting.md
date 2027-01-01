# Hosting the read-only web build

A site that wants to show a few small sources, such as a worked example, needs none of what follows: `prontoview publish`
writes a static site any host can serve as it is, and the page answers every view in the browser. See "Publishing a
static view" at the end of this page.

The only hosted ProntoView is the read-only view on the Pronto site. Viewing and editing your own ontologies happens on your own machine. This page describes what a host serves, so that a site can show its own content in ProntoView without running its local server.

## What each release publishes

Every release publishes these files:
- `prontoview-web-VERSION.tar.gz`: `index.html`, `static/app.js`, `static/formats.js` (the reader of RDF/XML and JSON-LD files, loaded only when a visitor opens one), `static/app.css` and a `manifest.json` that names the version, the contract it was built against, each file's SHA-256 digest, and the read-only API the page calls;
- the Python wheel;
- `conformance.json`, the kit's report for that release;
- `SHA256SUMS`.

The archive's bytes depend only on its content, so anyone can rebuild it from the tagged commit and compare.

## What the host does

1. Fetch the release's web build and check its digest against `SHA256SUMS` and the release event.
2. Serve `index.html` at the viewer's address and the other files under `static/` beside it, from the host's own origin. Set a content security policy that allows scripts from that origin only.
3. Answer each `api/...` path that `manifest.json` lists with JSON, and refuse every other path. The simplest way is to export the content the person may see as RDF and answer with ProntoView's own code:

```python
from prontoview.hosted import ReadOnlyViewer

viewer = ReadOnlyViewer({'library': exported_path})
status, body = viewer.answer('api/focus', {'iri': 'https://example.org/riverside#fiction-01'})
```

A host that keeps its records in its own vocabulary passes its vocabulary declaration (`declaration.schema.json` in the
contract) as `ReadOnlyViewer(sources, vocabulary=declaration)`: its hierarchy, definitions, provenance and shapes are
then read with every source, as they are for an implementer's records on the local server.

The host decides who may see what before it exports the content. ProntoView holds no rules about who may see what.

The host may also say what each source is and give the page a way home. `about` takes a title, a description and a kind (`ontology`, `taxonomy`, `vocabulary` or `data`) for any source, and these win over what the source says about itself; a vocabulary opens as a table of its terms. For data, `about` may name the source it is mapped onto with `ontology`: the data is then read with that ontology, counted by class and checked against its rules, all through the same read-only paths. A host that shows each visitor only what they may see exports the data for each kind of visitor and opens one viewer for each. `home` is the link back to the host's site, shown in the page's masthead, by default `../`, one level above the viewer:

```python
viewer = ReadOnlyViewer({'demo': demo_path, 'demo-data': demo_data_path, 'terms': vocabulary_path},
                        about={'demo': {'title': 'Our ontology', 'kind': 'ontology'},
                               'demo-data': {'title': 'Our records', 'ontology': 'demo'},
                               'terms': {'title': 'Our vocabulary', 'kind': 'vocabulary'}},
                        home='../', home_label='Back to our site')
```

The page's masthead is always ProntoView's own. Its brand opens a menu of three sites, Dromopronto, Skill-O and dromologue.ai, and the page names no other site, because the same build runs on people's own machines. A host's `frame` argument is still accepted, so older hosts keep working, but it is not drawn (change 028). The host's own way back is `home` and `home_label`, shown in the page.

The page ships its own typefaces as `.woff2` files beside `app.css`. Serve them as `font/woff2` and allow `font-src 'self'` in the page's content security policy.

The table is answered on the same read-only `api/search` path, with `table=1`, so every path the page asks for is in the web build's manifest. From 0.18.0 the manifest also lists `api/questions`, `api/question`, `api/facets`, `api/file` and `api/compare`, which `ReadOnlyViewer` answers: a source's questions and their answers, its facets and start points, a picture or document that lies beside the source and that one of its terms names (`api/file` refuses any other, and every address on the web), and two data sources on one ontology compared. Since change 049 it also lists `api/taxonomy`, a source's taxonomy of concepts and classes, or the one inferred from its distinct terms (change 049), which since change 052 takes a `letter` and words (`q`) to browse a large taxonomy, and since change 094 `by=scheme`, which answers with the concepts on their own, gathered by scheme. `about` takes `open`, with the one value `data`, to open a data source on its facets, tables and items with the ontology one link away; those are answered on `api/search` with `columns=1` (and `sort` and `where`) and on `api/term` with `page=1` (or a `key` and `offset`), so a host serves no new path (change 082). `about` also takes a `note` for a data source, such as `simulated`, shown above each of its items.

## Taking each release automatically

A release tells no host about itself (change 034). Each release carries the web build, its digest in `SHA256SUMS`, the viewer contract and the contract version, so a host checks ProntoView's latest release on its own schedule, fetches the build, checks the digest, runs the conformance kit against its own service, and deploys only if the kit passes. The host keeps the release it serves pinned in its own files.

## The site as ProntoView's acceptance test

The Pronto site's viewer, at https://dromologue.ai/pronto/viewer/, is checked by `.github/workflows/site.yml` every day, by hand and after each release, with `tests/site/site.cjs`: the page answers, scripts come only from the site, every source is read-only and no edit path or form exists, the demo ontology is offered, a search opens a term whose picture and text twin agree, no source text becomes markup, and the console shows no errors. While the site has a preview password, the `PRONTO_PREVIEW_PASSWORD` secret is sent as the `X-Pronto-Preview` header. Any host can run the same script against its own address.

## Publishing a static view

For a few small sources, no reading code is needed on the host. `prontoview publish` writes the page and the sources into
a folder that any static host serves as it is, such as GitHub Pages:

```sh
prontoview publish site/viewer \
  --source actions=ontology.ttl --title 'actions=Meeting actions' \
  --source records=records.ttl --title 'records=The records' --map records=actions \
  --home ../ --home-label 'Back to the example'
```

The page reads `sources.json` and the files beside it and answers every view in the browser, including the check of data
against its ontology's rules. Add `--open records=data` when the site's readers want the data and not the
ontology: the page then opens on the facets, each class is a table, each item has a page, and the ontology is one link away
([Reading data](using.md#reading-data)). Published sources are read-only; a
visitor can take a copy of one to edit in their own browser. Add `--start` and the page opens at a start page, where a
visitor creates an ontology, opens a file, carries on with earlier work or copies a source. If you have a service that can keep what they make, name it and they can sign
in and save there ([Let people save on your site](saving.md)). Give a name twice to merge files into one source. A
source's questions and their answers, its facets and start points, and its terms' pictures and documents are worked out
when the site is published and written beside it in `readings/`; each picture and document that lies beside the source is
copied into `files/`, up to 64 MB in all, and no folder of your computer is named in the site. Comparing two sources needs
a host that runs the reading code. The command refuses more than 200,000 statements in all, the size measured to open
within its budgets in a browser; a larger source needs a host that runs the reading code, as above.

## Linking from your own pages

A page of yours that explains something step by step can link each step to what it touched. Everything below is written after
the `#` of the viewer's address, which a browser never sends to a server. Write each value with your language's own function
for addresses, such as `URLSearchParams` in JavaScript or `urllib.parse.urlencode` in Python, so that a `#`, `&` or `+` inside
it is kept.

| Part | What it does |
|---|---|
| `source` | The source to open, by its name. Needed with every part below but `back` |
| `items` | Up to 12 items, by their addresses with a space between them. Each is outlined in the drawing, named as marked in its words, and listed under it. The first is the focus. An item the source does not hold is named as not found, and the others are shown |
| `back` | The page to go back to, such as `../steps/3` |
| `back-label` | What the link back says, in up to 80 characters, such as `Back to step 3` |
| `form` | `compact`, for a view inside a page of yours |

```js
const link = 'viewer/#' + new URLSearchParams({
  source: 'records',
  items: ['https://example.org/ada', 'https://example.org/team', 'https://example.org/scans'].join(' '),
  back: '../steps/3', 'back-label': 'Back to step 3',
});
```

Where any of the items is data, the view is the graph of the data; otherwise it is the hierarchy. Add `layer`, `view` or
`perspective`, as the page writes them in its own address, for another. A drawing that cannot hold one of the items says so
beside its name. In a source opened as data the items are listed above the page of the first.

`back` takes the place of your `home` link for that reader, in the bar, on the title and in About. It must be relative and
stay on the viewer's own site: an address with `http:` or any other scheme, one that starts with `//`, and one that hides a
slash, a backslash or a control character are dropped, and `home` is used. The label is shown as plain text.

## Giving the page your own colours

You can give the page the colours of the site it stands in. Name the scheme, `light` or `dark`, and any of six colours, each
written as # and six hexadecimal digits:

| Part | What wears it |
|---|---|
| `ground` | The page itself |
| `panel` | Panels, menus, fields and cards |
| `text` | All text; the quieter texts are worked out from it |
| `line` | The lines between things |
| `bar` | The bar at the top; its text is your `text`, or white or black where that could not be read |
| `accent` | Links, labels, the main action and whatever is chosen |

```python
viewer = ReadOnlyViewer({'records': records_path},
                        look={'scheme': 'dark', 'ground': '#0b0b0c', 'panel': '#131315', 'text': '#f3eee4',
                              'line': '#2c2a27', 'bar': '#0b0b0c', 'accent': '#c49a45'})
send(viewer.page, headers=viewer.headers)
```

`viewer.page` is `index.html` with the look in it. Send it in place of the web build's own `index.html`, from the same release
as the files under `static/`. If you send the web build's own page instead, the look arrives with the page's first answer, and
ProntoView's own colours show for a moment before it. A published site takes the same parts, one option each:

```sh
prontoview publish site/viewer --source records=records.ttl \
  --look scheme=dark --look 'ground=#0b0b0c' --look 'bar=#0b0b0c' --look 'accent=#c49a45'
```

A part you leave out is ProntoView's own for that scheme. With no look, the page wears ProntoView's own colours.

Every text must be readable. If the text, the accent or one of ProntoView's status marks is under 4.5:1 on the ground or the
panels, which is what WCAG 2.2 AA asks for, the look is refused, and the message names each pair and its contrast:

```text
look: accent (#5a3a10) on ground (#0b0b0c) is 1.91:1. WCAG 2.2 AA asks for at least 4.5:1
```

The colours that carry meaning stay as they are: those of VOWL and UML, the
archetypes, the heat map, and the marks for what passes and what fails. A visitor can still choose the light theme, the dark
theme or high contrast in the menu. In the theme your look is not made for, and in high contrast, they see ProntoView's own
colours.

Whatever is drawn is drawn on white, in every theme and every look: the diagrams, the picture of the data and the map. Your
accent marks the chosen shape there, deepened where white needs it.

## Showing the view inside your own page

A host that runs the reading code sends headers that let no page show the viewer in a frame. You can allow pages of the
viewer's own origin, and only those: the same scheme, host and port. A page of another site could lay its own buttons over the view and trick a person into pressing them.

Ask for it, and send the headers you are given with the page:

```python
viewer = ReadOnlyViewer({'records': records_path}, framing='same-origin')
send(index_html, headers=viewer.headers)
```

A host that writes its own content security policy puts `frame-ancestors 'self'` in it, in place of `frame-ancestors 'none'`.

A published site is plain files and sends no headers of its own, so any page may frame it unless you set a limit. Publish it
with `--framing same-origin` to be framed only by pages of its own origin, or with `--framing none` to be framed by none. Its
page then looks for itself, and in any other frame shows only a link to open it in a window of its own. We suggest a limit
where people sign in to save. Where your static host lets you set headers, send `frame-ancestors` as well, so that the browser
refuses first.

Then frame the compact form, which leaves out the masthead, the search and the menus. It keeps the drawing, a button that turns
it into words, and the details of the item in focus:

```html
<iframe title="What this step touched" src="viewer/#source=records&amp;items=https%3A%2F%2Fexample.org%2Fada&amp;form=compact"></iframe>
```

Give the frame a title, for people who use a screen reader. To move the view to the next step, change what follows the `#` in
its `src`: the page is not loaded again. Moving about in the frame adds nothing to your page's history.
