# Hosting the read-only web build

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

## Taking each release automatically

When a release is published, its workflow sends a `viewer-released` event to the host's repository with the version, the address of the web build, its digest and the contract version. The host's own workflow then fetches the build, checks the digest, runs the conformance kit against it, and deploys only if the kit passes. That way the host always runs the latest release that passes. The host keeps the release address only in its deployment configuration, so its own files need not name the viewer.
