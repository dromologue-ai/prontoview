# Hosting the read-only web build

A site that wants to show a few small sources, such as a worked example, needs none of what follows: `prontoview publish`
writes a static site any host can serve as it is, and the page answers every view in the browser. See "Publishing a
static view" at the end of this page.

The only hosted ProntoView is the read-only view on the Pronto site. Viewing and editing your own ontologies happens on your own machine. This page describes what a host serves, so that a site can show its own content in ProntoView without running its local server.

## What each release publishes

Every release publishes these files:
- `prontoview-web-VERSION.tar.gz`: `index.html`, `static/app.js`, `static/app.css` and a `manifest.json` that names the version, the contract it was built against, each file's SHA-256 digest, and the read-only API the page calls;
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
status, body = viewer.answer('api/focus', {'iri': 'https://dromologue.ai/ns/pronto#Practice'})
```

The host decides who may see what before it exports the content. ProntoView holds no rules about who may see what.

The host may also say what each source is and give the page a way home. `about` takes a title, a description and a kind (`ontology`, `taxonomy`, `vocabulary` or `data`) for any source, and these win over what the source says about itself; a vocabulary opens as a table of its terms. For data, `about` may name the source it is mapped onto with `ontology`: the data is then read with that ontology, counted by class and checked against its rules, all through the same read-only paths. A host that shows each visitor only what they may see exports the data for each kind of visitor and opens one viewer for each. `home` is the link back to the host's site, shown in the page's masthead, by default `../`, one level above the viewer:

```python
viewer = ReadOnlyViewer({'demo': demo_path, 'demo-data': demo_data_path, 'terms': vocabulary_path},
                        about={'demo': {'title': 'Calderbank, a fictional example', 'kind': 'ontology'},
                               'demo-data': {'title': 'Calderbank records', 'ontology': 'demo'},
                               'terms': {'title': 'Our vocabulary', 'kind': 'vocabulary'}},
                        home='../', home_label='Back to our site')
```

To make the viewer sit inside the host's own navigation, pass `frame`: the brand, the product, the brand's link, the site's sections and the pages of the section the viewer is in, each a label and an address, with the current one marked. The page draws them as the site's masthead. Only relative and http(s) addresses become links.

```python
frame = {'brand': 'Dromologue', 'product': 'Pronto', 'href': '../',
         'nav': [{'href': '../overview', 'label': 'Overview'}, {'href': '../explore', 'label': 'Explore', 'current': True},
                 {'href': '../build', 'label': 'Build'}, {'href': '../account', 'label': 'Account'}],
         'section': [{'href': '../explore', 'label': 'Library'}, {'href': './', 'label': 'Ontology viewer', 'current': True}]}
viewer = ReadOnlyViewer(sources, frame=frame, home_label='Back to our site')
```

The page ships its own typefaces as `.woff2` files beside `app.css`. Serve them as `font/woff2` and allow `font-src 'self'` in the page's content security policy.

The table is answered on the same read-only `api/search` path, with `table=1`, so every path the page asks for is in the web build's manifest.

## Taking each release automatically

When a release is published, its workflow sends a `viewer-released` event to the host's repository with the version, the address of the web build, its digest and the contract version. The host's own workflow then fetches the build, checks the digest, runs the conformance kit against it, and deploys only if the kit passes. That way the host always runs the latest release that passes. The host keeps the release address only in its deployment configuration, so its own files need not name the viewer.

## The site as ProntoView's acceptance test

The Pronto site's viewer, at https://dromologue.ai/pronto/viewer/, is checked by `.github/workflows/site.yml` every day, by hand and after each release, with `tests/site/site.cjs`: the page answers, scripts come only from the site, every source is read-only and no edit path or form exists, the Calderbank demo is offered, a search opens a term whose picture and text twin agree, no source text becomes markup, and the console shows no errors. While the site has a preview password, the `PRONTO_PREVIEW_PASSWORD` secret is sent as the `X-Pronto-Preview` header. Any host can run the same script against its own address.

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
against its ontology's rules. Published sources are read-only. Give a name twice to merge files into one source. The
command refuses more than 50,000 statements in all; a larger source needs a host that runs the reading code, as above.
