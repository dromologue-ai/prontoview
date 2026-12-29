# An introduction to ontologies

This page is for anyone meeting ontologies for the first time: a person who owns a process and knows what its records
mean, an architect who knows where they live, or an engineer who builds agents. It needs no knowledge of RDF. It says
what an ontology is, why an agent needs one, and which open standards an ontology is written in.

## What an ontology is

An **ontology** is a written agreement about the things a business keeps records of, how they link, and the rules every
record must meet. Five words name its parts, and ProntoView uses them throughout.

- A **concept** is a heading or an area that gathers things, such as "paying suppliers", so that people can find their
  way in, or one value of a fixed list, such as "approved". In the file it is a SKOS concept.
- A **thing** is a kind of item the records hold, such as a supplier or an invoice. In the file it is a class.
- A **link** joins one thing to another, such as an invoice's supplier. In the file it is an object property.
- A **detail** is a value a thing carries, such as an invoice's due date. In the file it is a datatype property.
- A **rule** is something every record of a thing must meet, such as "an invoice has exactly one supplier". In the
  file it is a SHACL shape.

An ontology is best built for one **subdomain**: one area of work with its own records and its own handful of questions,
small enough to model in a day, such as booking site visits, approving supplier invoices or rostering volunteers. It
usually holds between five and fifteen things.

## Why agents need ontologies

An **agent** is a language model that acts through tools on someone's behalf. It reads and writes a business's records
through those tools, and the records carry their meaning only in column names, form labels and the heads of the people
who keep them. An agent given only those names guesses what they mean. It joins a customer to the wrong account, counts
a cancelled order as live, or writes a record that a colleague would have refused at once. An ontology removes the guess
in five ways.

1. **Shared meaning.** Each thing has a definition in the business's own words. Two skills that share one ontology mean
   the same thing by "shift" or "approval", so one can read what the other wrote.
2. **A path to the data.** Links say how to get from one thing to another: from a client to its open matters, from a
   matter to its unbilled time. The agent retrieves by following declared links in a query, so it can count, filter and
   report what is missing. Retrieval by similarity of text finds passages that look relevant and does none of those
   three.
3. **Rules to check against.** SHACL turns "an invoice needs an approver" into a check a machine runs. An agent checks
   a record before it writes, and the system of record refuses one that fails.
4. **Provenance.** PROV-O records where each fact came from, so an agent's answer names its source and a person can
   check it.
5. **A stated purpose.** The questions an ontology was built to answer bound what the agent is for. A question outside
   them is one the agent declines or passes to a person.

## Open and closed worlds

Two ideas carry most of the reasoning. OWL reasons in an **open world**: a fact that is absent is unknown, and the
reasoner draws conclusions only from what is stated, such as "every approver is a member of staff". SHACL checks in a
**closed world**: a record that lacks a required value fails. An agent needs both, OWL to infer what follows from the
records and SHACL to know whether a record is complete enough to act on.

## How to design one

The method follows from the reasons above.

- Start from the questions the records must answer, and model only what those questions need.
- Reuse open vocabularies one term at a time, rather than importing whole vocabularies.
- Tell a concept, which gathers things into an area, from a class, whose records are kept one by one.
- Show that every rule can fail, by writing a sample record that breaks it on purpose.
- Keep the whole thing in open standards, so the ontology outlives any one tool or vendor.

## How ProntoView shows one

ProntoView shows an ontology in five perspectives. They are in the order an ontology is built, so reading them from the
first to the last is a way to get to know one you did not write.

| Perspective | What it shows |
| --- | --- |
| **Concepts** | The headings, the areas beneath them, and the lists of values |
| **Vocabulary** | The things in each area, and what each word means |
| **Hierarchy** | Which things are kinds of another thing |
| **Links** | How things are linked, the details kept of each, and how many |
| **Rules** | What every record must meet |

An ontology whose things are placed in areas opens on its concepts; most others open on their hierarchy.

## The standards

The open standards below stack. RDF holds the statements, RDFS and OWL give them meaning, SKOS arranges the areas, SHACL
states the rules, SPARQL asks the questions, and Agent Skills, Skill-O and the Model Context Protocol carry the result
to an agent. ProntoView keeps a pinned copy of each vocabulary in `builder/standards/`.

| Standard | What it does for an agent |
| --- | --- |
| [RDF 1.1](https://www.w3.org/TR/rdf11-concepts/) and [Turtle](https://www.w3.org/TR/turtle/) | Every fact as subject, link and object, with web addresses for names, so records from different systems join |
| [RDF Schema](https://www.w3.org/TR/rdf-schema/) | Classes, subclasses, and a link's domain and range: the simplest inference an agent can rely on |
| [OWL 2](https://www.w3.org/TR/owl2-overview/) and its [profiles](https://www.w3.org/TR/owl2-profiles/) | Richer meaning (equivalent and disjoint classes, inverse links, counts) and the OWL 2 DL profile a reasoner can decide |
| [SKOS](https://www.w3.org/TR/skos-reference/) | Concept schemes: the areas of the work, and fixed lists of values such as statuses |
| [Dublin Core terms](https://www.dublincore.org/specifications/dublin-core/dcmi-terms/), [FOAF](http://xmlns.com/foaf/spec/), [schema.org](https://schema.org/) | Common terms for titles, subjects, people and products, which an ontology reuses |
| [PROV-O](https://www.w3.org/TR/prov-o/) | Where a record came from and who or what made it, so an answer can cite its source |
| [OWL-Time](https://www.w3.org/TR/owl-time/) and [ORG](https://www.w3.org/TR/vocab-org/) | Instants and intervals; organisations, units, posts and memberships |
| [SHACL](https://www.w3.org/TR/shacl/) | Rules a record must meet, checked in a closed world, with a message a person reads |
| [SPARQL 1.1](https://www.w3.org/TR/sparql11-query/) | The query language an agent's retrieval is written in; a question is a SPARQL select the source carries |
| [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) | RDF written as JSON, the usual way records arrive from an application or an API |
| [R2RML](https://www.w3.org/TR/r2rml/) | Maps the tables of a relational database onto an ontology |
| [VOWL 2](http://vowl.visualdataweb.org/v2/) and [OMG ODM](https://www.omg.org/spec/ODM/) | Notations for drawing an ontology, so the people who own a process can review it |
| [Agent Skills](https://agentskills.io) and [Skill-O](https://skill-ontology.ai) | The folder an agent loads to learn a task, and the layout that puts an ontology, its rules and its examples inside it |
| [Model Context Protocol](https://modelcontextprotocol.io) | How an AI app reaches a tool, such as ProntoView's server, on the person's own machine |

R2RML is the one entry ProntoView does not implement. It is in the list because records that sit in a relational
database need a standard route from their tables to an ontology.

## Where next

- See a working example: the viewer opens the Dromologue ontology, a small framework with no business in it: the top
  concepts an organisation's ontology sits under, the method's vocabulary, and the terms for who may act and on what
  authority.
- Build one of your own with the [step-by-step guide](build-your-own.md), which offers three ways: in the browser, with
  an AI app, or on your computer.
- Read the [create-an-ontology method](../skills/create-an-ontology/SKILL.md) in full: the seven tasks an AI app follows
  to build an ontology with you.
