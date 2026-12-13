# The data authoring interface

Version `prontoview-data-authoring/1`. Schema: [data-authoring.schema.json](data-authoring.schema.json). Requirements: I-01 to I-09 in [specs/002-first-release/spec.md](../specs/002-first-release/spec.md#editing-items-through-their-owner).

Many people keep their data somewhere other than the RDF file ProntoView reads: in files of another format, in a database, or in a process where a named person approves each change. The RDF is an export, and the next export overwrites any change made to it. For them ProntoView does not change the export. It says what change the person wants, in the ontology's terms, and hands it to whatever owns the data. This page defines how.

## Terms

An **item** is a named thing in the data layer of a source, an instance of one or more of the ontology's classes. A **change set** is a list of statements to add and statements to remove, each with an IRI subject and predicate, stated against the **revision** of the source it was read at: the SHA-256 of the source file's bytes as ProntoView read it. A **data authoring service** is a program you write or run that receives change sets for one data source and decides what happens to them.

## Naming a service

On the command line, name the service for a source by the source's name, which is its file name:

```sh
prontoview serve team.ttl people.ttl --map people.ttl=team.ttl --authoring people.ttl=http://127.0.0.1:9000/changes
```

The same works for `prontoview mcp`. A host that runs ProntoView's server code names it in the session: `Session(sources, about={'people': {'ontology': 'team', 'authoring': 'https://data.example.org/changes'}})`.

The address must be an http address on this machine (`127.0.0.1`, `localhost` or `::1`) or an https address, with no user name or password in it. ProntoView never follows a redirect from it. When `PRONTOVIEW_DATA_TOKEN` is set, ProntoView sends it as `Authorization: Bearer <token>`. The address comes only from you or your host, never from a source. A read-only server, a hosted web build (`ReadOnlyViewer`) and a published view (`prontoview publish`) ignore any service they are given and offer no edit.

With no service named, a change to your own Turtle or N-Triples file opened with `--edit` is written to the file, with a history and undo, as any other change is. ProntoView refuses to write an N-Quads or TriG file, because writing one back would flatten its graphs; name a service for it.

## The request

ProntoView sends one `POST` to the service's address with `Content-Type: application/json` and `X-ProntoView-Interface: prontoview-data-authoring/1`. The body is one JSON object written with its keys sorted and no spaces, in UTF-8, so the same edit always gives the same bytes, whether it was made in the page or over MCP:

```json
{"add":[{"object":{"value":"member"},"predicate":{"iri":"https://example.org/team#role"},"subject":{"iri":"https://example.org/data/ada"}}],"interface":"prontoview-data-authoring/1","item":"https://example.org/data/ada","new":false,"note":"Ada hands the lead to Bea","remove":[{"object":{"value":"lead"},"predicate":{"iri":"https://example.org/team#role"},"subject":{"iri":"https://example.org/data/ada"}}],"revision":"a68754f8f5432f4d3cab55ee124ab22fcede778a5fd0f5aa29bb9c9cba61d7cb","source":"people"}
```

| Key | What it holds |
|---|---|
| `interface` | `prontoview-data-authoring/1` |
| `source` | The source's name in ProntoView |
| `revision` | The SHA-256 of the source as ProntoView read it, for the service to refuse a change made against an older copy |
| `item` | The IRI of the item the change is about |
| `new` | `true` when the change makes a new item; its type statement is then among the statements to add |
| `note` | What the person wrote about the change, at most 500 characters, possibly empty |
| `add`, `remove` | The statements, sorted. Each has a `subject` and a `predicate` (`{"iri": ...}`) and an `object`: `{"iri": ...}` or `{"value": ..., "language"?: ..., "datatype"?: ...}`. A value with no language and no datatype is plain text (`xsd:string`). In a source with named graphs, a statement in a named graph has `graph: {"iri": ...}`: a removal names the graph it was read from, an addition the graph of the item's type statement (for a new item, the graph holding most items of its class); a statement in the default graph has no `graph`. |

ProntoView sends a change set only after it has checked the item as it would be after the change against every SHACL rule that applies to it. A change that breaks a violation-level rule is never sent. A change that breaks only a warning-level rule is sent, and the person is shown the warning.

## The answer

Answer with one JSON object, at most 64 KiB, with any status code. Its `outcome` is one of three:

| Outcome | Keys | What ProntoView does |
|---|---|---|
| `applied` | `revision`: the source's new revision, as the SHA-256 of the export or your own name for it | Reopens the source, so the person sees the item as it now is |
| `proposed` | `reference`: how you name the proposal; `approver`: who must approve it | Lists the change as waiting for approval against the item, with the reference, approver and note. What the page shows of the data is unchanged. The person removes it from the list (Forget, or `forget_pending` over MCP) once it is decided |
| `refused` | `reason`: why, in your words | Shows the reason. Nothing changes and nothing is kept |

Each may carry a `message` in your words, which ProntoView shows beside the outcome. Every word you send is shown as text, never as markup, and is cut at 2,000 characters. An answer ProntoView cannot read (not JSON, too long, no known outcome, or a missing key), or no answer at all, is shown as ProntoView's own refusal, and nothing changes.

```json
{"outcome": "proposed", "reference": "CR-1042", "approver": "Dana Reyes", "message": "Sent to Dana for approval"}
```

## The same over MCP

`item_form` gives an item's fields as the page shows them. `edit_item` and `add_item` take `values`, which maps each field's property to the whole list of values it should have, as text; fields left out stay as they are. They build, check and send the change set with the same code as the page, and return the service's answer unchanged, beside the request that was sent. `check_only` checks without sending.

## A small service

A service can be a few lines. This one, in Python, proposes every change to whoever approves records:

```python
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

class Changes(BaseHTTPRequestHandler):
    def do_POST(self):
        change = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        # Record the change in your own system here, then say what happened to it.
        answer = {'outcome': 'proposed', 'reference': 'CR-1', 'approver': 'The records team'}
        body = json.dumps(answer).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

HTTPServer(('127.0.0.1', 9000), Changes).serve_forever()
```

The interface is versioned. A change that a version 1 service could not read will come as a new version with a new `interface` value; additions a version 1 service can ignore keep the version.
