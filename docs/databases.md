# A graph kept in a database

ProntoView works on files, and needs no database. Where a graph is already kept in one, ProntoView can open it from there, and save your changes back when you ask. The database stays where it is, on its owner's own systems, and ProntoView is told of it by whoever starts ProntoView.

Any database that answers the [SPARQL 1.1 Protocol](https://www.w3.org/TR/sparql11-protocol/), the W3C's open standard for asking a graph database questions over the web, will do. ProntoView names no product.

## Open it

```sh
prontoview serve terms.ttl --database fleet=https://graphs.example.org/fleet/query --edit
```

- `--database NAME=URL` opens the graph at that address under the name `NAME`.
- `--database-update NAME=URL` gives the address for changes, where the database has another one for them.
- `--database-graph NAME=IRI` opens one named graph. Without it, ProntoView opens the database's default graph.
- Without `--edit`, the graph is only read.
- `--map fleet=terms.ttl` checks the graph against an ontology you opened beside it. A graph that names its ontology needs no `--map`.

If the database needs a sign-in, put it in the environment before you start ProntoView: a token in `PRONTOVIEW_DATABASE_TOKEN`, or a name and password in `PRONTOVIEW_DATABASE_USER` and `PRONTOVIEW_DATABASE_PASSWORD`. ProntoView never writes these to disk, shows them or gives them to the page. They go to one address only, so with a sign-in every `--database` must be at the same one.

The graph is copied into ProntoView's cache folder, where only you can read it. It then opens, draws, changes and undoes as a [graph file](using.md#graph-files) does. A graph of up to 512 MB can be opened.

## Save your changes

Each change you make is kept in the copy, and the database is told nothing. **About** says how many statements you have added and removed. Press **Review and save** there to see each one, and then **Save to the database**.

ProntoView sends only those statements, and never the graph as a whole. So nothing the copy lacks is lost: neither what was cut out for you, nor what somebody else added meanwhile. All of your changes are saved, or none. If somebody has since removed a statement you changed, nothing is saved, and your changes are still there. **Read it again** takes the graph as the database has it now, and asks first if you have changes to drop.

Changes you have not saved are still there when you start ProntoView again with the same database.

A thing with no name, such as an address inside a person that has no address of its own, is shown but cannot be changed in a database. Its name differs each time the database is read, so a change could not say which thing it means.

## What the database must answer

This is all ProntoView asks. A service in front of a database that does not itself keep the standard needs to answer only these three. Each is a `POST` of a form (`application/x-www-form-urlencoded`), with an `Authorization` header where you gave a sign-in.

**1. The graph.** The field `query` holds the text below. Answer with N-Triples (`application/n-triples`), Turtle or RDF/XML, and give every statement.

```sparql
CONSTRUCT { ?s ?p ?o } WHERE { GRAPH <https://example.org/graphs/fleet> { ?s ?p ?o } }
```

**2. How many statements it holds.** ProntoView compares the count with what it was given, because some databases stop at a limit without saying so. Answer in SPARQL's JSON results (`application/sparql-results+json`).

```sparql
SELECT (COUNT(*) AS ?n) WHERE { GRAPH <https://example.org/graphs/fleet> { ?s ?p ?o } }
```

**3. A change.** The field `update` holds one [SPARQL 1.1 Update](https://www.w3.org/TR/sparql11-update/) request, sent when a person saves. It must be done whole or not at all. The `WHERE` lists every statement to be removed, so the request does nothing when one of them is no longer there. Answer with any success code.

```sparql
DELETE { GRAPH <https://example.org/graphs/fleet> { <https://example.org/cy> <https://example.org/sails> <https://example.org/tern> . } }
INSERT { GRAPH <https://example.org/graphs/fleet> { <https://example.org/cy> <https://example.org/sails> <https://example.org/swan> . } }
WHERE  { GRAPH <https://example.org/graphs/fleet> { <https://example.org/cy> <https://example.org/sails> <https://example.org/tern> . } }
```

With nothing to remove, there is no `DELETE` and the `WHERE` is empty. For the default graph, `GRAPH <...>` is left out of all three.

ProntoView then asks 1 and 2 again, and says that the change is saved only when the graph shows it. A refusal (any 4xx or 5xx code) changes nothing, and its words are shown to the person. Redirects are not followed.

## From an AI app

`prontoview mcp` takes the same options. `graph_changes` lists what was changed, `save_to_database` saves it, and `read_database` reads the graph again.

## Handing over changes without a database

When you hold a file and somebody else holds the graph it came from, choose **See my changes** in **About**, then **Download my changes**. The file lists the statements added and removed as SPARQL 1.1 Update, for them to apply to the whole graph. See [Graph files](using.md#graph-files).
