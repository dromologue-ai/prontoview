# The ontology builder's kit

This folder is the home of the ontology builder's kit, its stored standards and its checker, used by the page, the wizard and `prontoview validate`. It is edited here (change 034). `KIT-LOCK.json` also locks the six ontology skills in [`skills/`](../skills/), which are copied in whole from their source (change 074), and each ProntoView release ships the kit and the skills. Anyone who uses them takes them from a ProntoView release, pinned by version.

`KIT-LOCK.json` holds each file's SHA-256. After changing a kit file, run `python3 tools/builder_kit.py --lock`; `prontoview kit` and the tests name any file that differs from the lock, and `python3 tools/builder_kit.py --check` checks that every open term the builder offers is in its stored vocabulary.

The archetypes follow Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML: Enterprise Components and Process* (Prentice Hall, 1999).

Licences: the kit (`kit/`) is under Creative Commons Attribution 4.0 (CC BY 4.0). Each stored vocabulary in `standards/vocabularies/` stays under its publisher's own licence, named in `standards/manifest.yaml`. `ontology_check.py` and `standards.py` are under the Apache License 2.0.
