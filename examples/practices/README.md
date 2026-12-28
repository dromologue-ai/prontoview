# The Dromologue practices

This is the ontology that ties the Dromologue practices together: what a discipline, a practice, a skill and a decision
right are, and how they connect. Its records are the nine disciplines and the 111 practices they state. It is small
enough to read in one sitting, and it is real: the same practices are published on
[Dromopronto](https://dromopronto.ai/).

| File | What it holds |
| --- | --- |
| `ontology.ttl` | The terms, version 1.0.0: classes, links and lists of values, each with its definition |
| `shapes.ttl` | The rules, in SHACL: what each kind of record must have |
| `practices.ttl` | The records: each discipline with its domain, and each practice with its title, its statement, its discipline, and the classes and fields its test reads |

The terms and rules are those published at version 1.0.0; only a note about how they are kept is left out. The ontology imports the archetypes of modelling
in colour, which are in the [builder kit](../../builder/kit/README.md). Nothing here records a run of a skill, a person
or a decision, so those classes have no items.

ProntoView's own site opens this example first in its viewer, beside the smaller tool library of the builder kit.
`tools/official_site.py` joins the kit's archetypes and these three files into one Turtle file, and
`tests/test_official_site.py` checks that no statement is lost on the way and that every record meets the rules.

These files are under the [Creative Commons Attribution 4.0 licence](https://creativecommons.org/licenses/by/4.0/), not
the Apache License 2.0 that covers the rest of this repository. Credit dromologue.ai when you share or adapt them.
