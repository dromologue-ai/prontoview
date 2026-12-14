# 038 References with a placeholder, and sources rebuilt by their owner

Tier: small. 14 December 2026. Version 0.17.0, released with changes 039 to 045 as 0.18.0. Spec 008-editing (I-10 and I-11 added).

## Scope

Makes true that a person can change every reference of an item whose owner rebuilds its export after each change, and sees the new value once the export is rebuilt, without restarting ProntoView.

Two things stopped that. Many exported records state a reference as `sh:or ( [ sh:node X ] [ sh:hasValue "unknown" ] )`, where `X` is a node shape that is itself `sh:or ( [ sh:class C1 ] [ sh:class C2 ] )`: a value is an item of one of those classes, or the word `unknown` until it is known. The form read such a field as text, so a chosen item was sent as a literal and the check before sending refused it. And after an `applied` answer ProntoView reopened the source at once, while the owner rebuilt its export a minute later, so the view kept the old value until it was restarted.

1. **A reference with a placeholder is a reference field** (I-10). `items.fields` reads the alternatives of `sh:or`, following `sh:node` and nested `sh:or`, and when each is a class or a stated value the field is a link with `classes` (every class named) and `placeholders` (each stated value). The page searches the items of every class and offers each stated value as one more choice; a stated value is sent as itself.
2. **A changed source is read again** (I-11). The session keeps the size and modification time of each file a source is read from, and of its ontology's when it is mapped. At the next request that reads the source, no more than once a second, a change in them reads the source again, with the data mapped onto it. A file that cannot be read as it stands keeps the last good reading.

Would be wrong if: a reference of this form were offered as text, an item of another class or a word other than the stated value were sent, a shape with another kind of alternative were read as a reference, a rebuilt file were shown only after a restart, an unchanged source were read again, or a half-written file emptied the view.

Builds on: change 030 (editing items through their owner). Extends: `src/prontoview/items.py`, `src/prontoview/server.py`, `client/src/items.ts`, `client/src/api.ts`.

## Oracle

`tests/test_references.py`: the cost centre's owner is a link field with both classes and the placeholder; an item of either class is accepted, and a planted item of a third class and a stray word are refused before sending; an `sh:or` with a datatype alternative is read as text; a rebuilt data file and a rebuilt ontology are both shown at the next request; a half-written file keeps the last good reading; an unchanged source keeps its index; the form's revision follows the file.

## Specify

Spec 008: I-10 and I-11 with their acceptance rows, tasks T121 to T124, and the register in `specs/README.md`.

## Ship

Released in 0.18.0 with changes 039 to 045.
