# The ontology builder's kit

This folder is the home of the build-an-ontology skill's kit, its stored standards and its checker. It is edited here, together with the skill in [`skills/build-an-ontology`](../skills/build-an-ontology/SKILL.md), and each ProntoView release ships both. dromologue-pronto and dromologue-skills take the skill and the kit from a ProntoView release, pinned by version; nothing here is copied from another repository (change 034, under Justin's one-route rule of 13 December 2026). The kit came from dromologue-practices on that day.

`KIT-LOCK.json` holds each file's SHA-256. After changing a kit file, run `python3 tools/builder_kit.py --lock`; `prontoview kit` and the tests name any file that differs from the lock, and `python3 tools/builder_kit.py --check` checks that every open term the builder offers is in its stored vocabulary.

The archetypes follow Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML: Enterprise Components and Process* (Prentice Hall, 1999).

Licences: the kit (`kit/`) is under Creative Commons Attribution 4.0 (CC BY 4.0). Each stored vocabulary in `standards/vocabularies/` stays under its publisher's own licence, named in `standards/manifest.yaml`. `ontology_check.py` and `standards.py` are under the Apache License 2.0.
