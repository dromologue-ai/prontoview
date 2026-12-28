# Worked example: an implementer's records, viewed and edited

An **implementer** is any service that serves the authoring interface the viewer contract defines. It keeps its own
records and its own rules, and it declares its vocabulary at `GET /v1/vocabulary`: its namespace and version, which of
its properties define a term, which make a hierarchy and which say where a record came from, the operations it accepts,
where its record files are and its SHACL shapes. ProntoView reads all of that from the declaration and holds none of it.

This example uses the conformance kit's fictional vocabulary, Shelf, in which a library's sections hold books and each
book has chapters. ProntoView's tests run a small reference implementer of it, `tests/reference_service.py`.

## Open it

```sh
export PRONTOVIEW_AUTHORING_TOKEN=...                # the token the implementer issued you, from your own secret store
prontoview serve --records /path/to/records --authoring http://127.0.0.1:8092
```

ProntoView reads the declaration from the service, then opens the record files the declaration names, from the revision
the records folder says is current. The tree starts at the sections, because the declaration says `shelf:holds` makes a
hierarchy, and each book's summary is shown as its definition, because the declaration says `shelf:summary` defines a
term.

Press **Show as text** for the same view as a list that a keyboard or a screen reader can use, and **Map** for the
whole source as tiles.

## Edit a book

Search for a book and open it. The detail panel offers **Save a book** and **Remove a book**, the declared operations whose
classes include `shelf:Book`, with the form filled from the inputs the service gives for that record. Inputs the
service gives no value for are kept apart.

1. Put `person-nobody` in **author** and save. The service refuses: "Unknown person: person-nobody". Nothing changes.
2. Change the summary and save. The service accepts the change as a new revision, and the view shows the new summary
   straight away.

ProntoView passed both requests to the authoring interface as the operation `save-book`, and the implementer made both
decisions.

## Add a book, and change the library

**Menu**, then **Change this source**, lists what can be done with no record chosen, as the implementer declares it:

- **Records**: **Name and version** and **Add books from a pack** change the library as a whole. **Add: Section** and
  **Add: Book** open an empty form for a new record. The same **Add** stands beside the class itself and above the table.
- **Vocabulary**: **Add: Class** adds a kind of thing, with its synonyms.
- **Taxonomy**: **Add: Concept** adds a subject.

A new record comes into view as soon as the service accepts it. A class or a subject that is there is changed as a book is:
open it, and its form is in the details.

## Declare it

An operation says these things in the declaration. Only `name`, `classes` and `input` are needed.

| Field | What it says |
|---|---|
| `classes` | The classes of record it edits. For the vocabulary or the taxonomy, the class of its terms, such as `owl:Class` or `skos:Concept`. None: it changes the source as a whole |
| `adds` | Whether it can add a record. Left out: yes when it names a class and its name does not begin with `remove` |
| `part` | `records`, `vocabulary` or `taxonomy`. Left out: `records` |
| `title`, `description` | What the form is called, and a line above it. An input may have both too |

To start a form from something other than empty, serve `GET /v1/operations/{operation}`:

```json
{"revision": "9f2c...", "values": {"name": "Riverside library", "version": "1.0.0"}, "repeated": {}, "new": false}
```

Add `choices` to offer the values an input takes now: `{"section": [{"value": "fiction", "label": "Fiction"}]}`. They are
read in the answer of `GET /v1/records` too. A service that answers 404 still works: the form starts empty.

## Prove it

An implementer runs its own edit cases through ProntoView, so that it knows ProntoView shows and sends its records as
it expects:

```sh
prontoview conformance --service http://127.0.0.1:8092 --records /path/to/records --edits /path/to/edits.json
```

The edit cases follow `edits.schema.json` in the contract; `tests/reference/edits.json` is the reference implementer's.
