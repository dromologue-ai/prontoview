# NNN NAME

## Purpose

One paragraph: what the ontology is for, and the decisions or work it supports.

## Users

Who writes records with it, who reads them, and which agents will act on it.

## Boundaries

What it covers, and what it deliberately leaves out.

## Competency questions

Each question the ontology must answer, numbered. Each becomes `tests/competency/NAME.rq` with an `# expect:` line.

- **CQ-01** Which ... ?
- **CQ-02** Does every ... ?

## Requirements

- **ON-01** Every class sits in a concept under the Dromologue top-level concepts, and carries its colour archetype.
- **ON-02** Each competency question gives its expected answer over the examples.
- **ON-03** Valid examples conform to the shapes and each invalid example breaks one.
- **ON-04** Examples hold only made-up data.

## Acceptance evidence

| Requirement | Evidence |
|---|---|
| ON-01 to ON-04 | the test-an-ontology skill, run with `--strict` |
| CQ-01 | `tests/competency/...rq` |
