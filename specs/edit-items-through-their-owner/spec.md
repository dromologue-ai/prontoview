# Feature specification: edit the data mapped onto an ontology, through the data's own owner

Feature folder: `specs/edit-items-through-their-owner`. Created 13 December 2026. Status: accepted (the owner's brief is the request). Change record: [changes/030](../../changes/030-edit-items-through-their-owner.md). The requirements this feature adds to the living specification are I-01 to I-09 in [specs/002-first-release/spec.md](../002-first-release/spec.md); this folder holds the feature's stories, plan and tasks.

## Request

The owner, 13 December 2026, 11:25: "Feature request: edit the data mapped onto an ontology, through the data's own owner." The brief names an extensions brief (`prontoview-extensions-brief.md`, X1 to X8). That file is in neither this repository nor the project's shared folder, so this specification is written from the request itself and the repository's practice (AGENTS.md, changes/README.md).

## Terms

- **Item**: a named term in the data layer of a source (V-14), an instance of one or more of the ontology's classes.
- **Field**: one property shape that applies to an item, shown as one control in a form.
- **Change set**: the statements to add and the statements to remove, each with an IRI subject and predicate, stated against the revision of the source it was read at. In an N-Quads or TriG source each statement names its graph.
- **Revision**: the SHA-256 of the source file's bytes as ProntoView read it (E-02), or for a folder its index digest.
- **Data authoring service**: a program the person or host names that receives change sets for one data source and decides what happens to them. It answers applied, proposed or refused.
- **Owner**: whoever decides what happens to a change set: a data authoring service when one is named, otherwise the person's own Turtle or N-Triples file opened with `--edit`.

## User stories

### Story 1: edit an item with a form built from the rules (priority P1)

A person looking at an item of their mapped data opens Edit and changes its values in a form whose fields are the property shapes that apply to the item, so they change the data in the ontology's terms without writing statements.

Why P1: every other story needs the form and the change set it makes.

Independent test: open an item of the fixture, compare the form's fields with the shapes, change one value, and read the change set the form makes.

Acceptance scenarios:

1. Given an item of a class with shapes, when the person opens Edit, then the form has exactly one field per property shape that applies (its label, its datatype or class, whether it is required, whether it takes at most one value, an allowed list as a choice, a reference to another item chosen by search among the items of the right class), each filled with the item's present values.
2. Given a property the item uses that no shape describes, when the form opens, then the statement is listed apart as a plain statement that can be removed, and a plain statement can be added, as E-05 does.
3. Given a class with shapes, when the person chooses Add an item, then the form is the same fields, empty, for a new item of that class.
4. Given a field the shapes do not state, when a change names it, then the change is refused.

### Story 2: a change that breaks a rule never leaves (priority P1)

Before anything is sent, ProntoView checks the item as it would be after the change against every rule that applies, with the V-16 checker.

Independent test: plant a change that removes a required value and one that sets a value outside an allowed list; both are blocked with the rule's words and the owner receives nothing.

Acceptance scenarios:

1. Given a change that breaks a violation-level rule, when the person sends it, then it is blocked, the rule's words are shown beside the field and in a summary announced to a screen reader, and the owner receives nothing.
2. Given a change that breaks only a warning-level rule, when the person sends it, then the warning is shown and the change goes.
3. Given the same blocked change over MCP, when `edit_item` is called, then the answer is an error with the same rule's words, and the owner receives nothing.

### Story 3: the change goes to the data's owner (priority P1)

A person whose data lives elsewhere (a database, another file format, an approval process) names a data authoring service for the source. ProntoView sends it the change set as documented JSON and shows its answer in its own words.

Independent test: a stand-in service in each of three modes, apply, propose and refuse.

Acceptance scenarios:

1. Given a service in apply mode, when a valid change is sent, then the service receives the documented JSON, the source is reopened, and the page shows the item at the new revision with the service's words.
2. Given a service in propose mode, when a valid change is sent, then the item lists the pending change with its reference and approver, and what the page shows of the data is unchanged.
3. Given a service in refuse mode, when a valid change is sent, then the reason is shown in the service's words and nothing changes: no pending entry, no history, no file change.
4. Given a service is named for a source, when a change is sent, then no file is written, even when the source is a Turtle file opened with `--edit`.
5. Given no service is named and the source is the person's own Turtle file opened with `--edit`, when a valid change is sent, then it is applied to the file as E-02 and E-03 apply one, with history and undo.

### Story 4: named graphs are kept (priority P2)

Independent test: an N-Quads source with a service receives statements that name their graphs; an N-Quads source with no service is refused with the reason, and the file is unchanged.

Acceptance scenarios:

1. Given an N-Quads or TriG source with a service, when a change is sent, then every statement names the graph it is in (removals the graph they were read from, additions the graph of the item's type statement).
2. Given an N-Quads or TriG file with no service, when a change is sent, then it is refused with the reason and the file is not flattened.

### Story 5: the same over MCP (priority P1)

Independent test: the same edit from the page and from `edit_item` reaches the stand-in service as the same bytes.

Acceptance scenarios:

1. Given the same edit, when it is made in the page and with `edit_item`, then the service receives byte-for-byte the same JSON.
2. `item_form` gives the fields the page shows; `add_item` makes a new item as Add an item does; each answer is the service's answer unchanged.

### Story 6: no edit where there should be none (priority P1)

Acceptance scenarios:

1. Given the hosted web build or a published view, when any item or class is opened, then no Edit or Add an item is offered, no item path exists, and the content security policy is the one S-03 states.
2. Given a source with a service named in a published or hosted configuration, then the service is ignored and never called.
3. A service's address comes only from the person or host (`--authoring NAME=URL`, `Session(about={NAME: {'authoring': URL}})`), never from a source.

### Edge cases

- The source changed since the form was read: refused as stale, nothing sent.
- A change that adds and removes nothing: refused, nothing sent.
- A new item whose IRI is already used: refused.
- A service that cannot be reached, redirects, answers something unreadable or answers an outcome it does not name: shown as a refusal by ProntoView, not by the service, and nothing changes.
- A service answer longer than ProntoView shows: cut, and shown as text only.
- A property shape with an inverse path describes other items' statements: shown in the form as read-only, never changed from this item.
- A blank-node value: shown as a plain statement and not editable, as E-02 says.

## Requirements

Functional requirements, numbered as the living specification numbers them:

- **I-01** Forms for items, from the rules.
- **I-02** Checked before it is sent.
- **I-03** The data authoring interface and its schema.
- **I-04** Sent to the data's owner: applied, proposed, refused.
- **I-05** The person's own file when no service is named.
- **I-06** Named graphs.
- **I-07** The same over MCP.
- **I-08** Security and where edits are never offered.
- **I-09** Measured: building a form and checking an item, on the benchmark data.

Their full text is in [specs/002-first-release/spec.md](../002-first-release/spec.md#editing-items-through-their-owner), with the evidence for each in its acceptance table.

## Key entities

- Field: path, label, description, kind (text, number, whole, decimal, date, date and time, yes or no, web address, link, choice, any), datatype, class, required, single, choices, pattern, read-only, present values.
- Change set: source, revision, item, new or not, note, statements to add and to remove.
- Answer: outcome (applied, proposed, refused), with the new revision, the reference and approver, or the reason; the service's own message.
- Pending change: item, reference, approver, note, when, the change set.

## Success criteria

- SC-1: For the fixture's two classes, the form's fields equal the shapes' property shapes exactly, for edit and for add.
- SC-2: Both planted defects are blocked in the page and over MCP, and the stand-in service's log is empty afterwards.
- SC-3: The page's and MCP's request bodies for the same edit are equal byte for byte.
- SC-4: In each mode the outcome is as Story 3 says, checked against the data file's bytes and the pending list.
- SC-5: No Edit or Add an item in the hosted build or a published view; the content security policy string is unchanged.
- SC-6: The form, its errors and its outcome are reachable and operable by keyboard alone, announced through a live region or an alert, and meet WCAG 2.2 AA in both looks.
- SC-7: `prontoview bench` reports the 95th percentile time to build a form and to check an item.

## Assumptions

- The pre-send check runs in ProntoView's own checker (V-16, `conform.py`) on the local server, which the page calls before it sends and which the server runs again when it sends; a draft kept in the browser is not edited through an owner, so the browser's copy of the checker (`conform.ts`) is not needed here. The page shows the check's words before anything leaves ProntoView.
- The revision is ProntoView's: the SHA-256 of the export it read. A service may name its own revision in its answer; ProntoView shows it and reopens the source either way.
- A pending change is remembered on the person's machine, in ProntoView's cache, until the person marks it settled (Forget in the page, `forget_pending` over MCP); ProntoView does not ask the service whether it was approved.
