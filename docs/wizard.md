# The ontology wizard

The wizard builds an ontology with you one question at a time. It follows modelling in colour, the default design of the create-an-ontology skill. An ontology is built from nouns, the things your records hold, and verbs, the links between them, and the wizard offers you three ways to find them: from a document you already use, in your own words, or by the four archetypes of modelling in colour, from Peter Coad, Eric Lefebvre and Jeff De Luca, *Java Modeling in Color with UML* (Prentice Hall, 1999). The archetypes are a help, never a requirement. You can run it from an AI app, through ProntoView's MCP server, or in a terminal. Either way it keeps your answers in the workspace, so you can stop and carry on later, and change any answer by giving it again.

## What you get

Two Turtle files in the workspace, rewritten after every answer:

- `NAME.ttl` holds the ontology: the things, their links and details, the open vocabulary terms you chose to reuse, the usual rules of each archetype you used as warnings, and your own rules as violations.
- `NAME-records.ttl` holds your made-up sample records. Each record broken on purpose names the rule it breaks.

At the last step the wizard checks both files against the stored standards and tells you what passed. Then open them in ProntoView to see each thing, in its archetype's colour where it has one, and each record checked against the rules.

## The steps

Each step below gives its name, the question, and the answer as the wizard takes it. In a terminal you type the answer as JSON; in an AI app, you answer in your own words and the app writes the JSON.

### 1. `start`: name the ontology

What is it for, and what web address does your organisation control? Terms are named under that address. Without one, use `https://example.org/` and change it before you share the files.

```json
{"title": "Riverside Community Pantry rota", "namespace": "https://example.org/pantry#", "licence": "CC-BY-4.0"}
```

### 2. `questions`: what the records must answer

Three to six questions is usual. The ontology holds only what these questions need.

```json
{"questions": ["Which shifts next week have fewer volunteers than they need?", "Who coordinates each venue?"]}
```

### 3. `way`: choose how to find the things and links

How shall we find the things your records hold (the nouns) and the links between them (the verbs)?

- `document`: from a document you already use, such as a form, a procedure or a spreadsheet. The AI app reads it, collects its nouns as candidate things and its verbs as candidate links, and asks you to confirm each one. `source` names the document, and is written into the ontology's description.
- `words`: you name them in your own words.
- `colours`: by the four archetypes of modelling in colour, one colour at a time.

```json
{"way": "document", "source": "Riverside Community Pantry volunteer handbook"}
```

`document` and `words` lead to one step, `things`; `colours` leads to four, one for each colour. You can change the way by answering this step again.

### 4. `things`: the things your records hold (document or own words)

Each thing has a name used in the file, your own word for it, and a one-sentence definition. You may give a thing an `archetype` if you want its usual rules, and leave it out if not.

```json
{"things": [
  {"name": "Shift", "label": "Shift", "definition": "A period when a venue is open and needs volunteers."},
  {"name": "Volunteer", "label": "Volunteer", "definition": "Someone who gives time to the pantry."},
  {"name": "Venue", "label": "Venue", "definition": "A place where the pantry hands out food.", "archetype": "Place"}]}
```

Then go on to step 8, the taxonomy. The verbs you collected become links at step 9.

### 4 to 7. The things, by colour (colours way)

Ask about them in this order, because each step makes the next easier:

| Step | Colour | Archetype | Ask |
|---|---|---|---|
| `moments` | Pink | Moment-interval | What happens that you must track: an event, a period, a booking, a sale? |
| `roles` | Yellow | Role | Who or what takes part, and in what capacity? |
| `descriptions` | Blue | Description | What do you describe the same way many times, like a catalogue entry? |
| `parties` | Green | Party, place or thing | Who or what plays the roles? |

Each thing has a name used in the file, your own word for it, and a one-sentence definition. In the `parties` step, say whether each is a `Party` (a person or organisation), a `Place` or a `Thing`.

```json
{"things": [{"name": "Shift", "label": "Shift", "definition": "A period when a venue is open and needs volunteers."}]}
```

A thing is never made a subclass of its archetype. It names the archetype with `arc:archetype`, because the authors say a class follows its archetype "more or less".

### 8. `taxonomy`: sort the things into areas

Name the areas of your team's work in your own words, and say which things fall into each. An area is a SKOS concept: it gathers things and is never a thing itself, so it has no colour. Put a narrower area under a broader one with `broader`. Every thing should fall into an area, and may fall into more than one; the check at the end warns of a thing that falls into none. ProntoView shows the result in its Taxonomy view.

```json
{"concepts": [
  {"name": "Rota", "label": "Rota", "definition": "Running the pantry's shifts.", "things": ["Shift"]},
  {"name": "Volunteering", "label": "Volunteering", "broader": "Rota", "things": ["Volunteer"]}]}
```

### 9. `links`: links, details and how many

A link goes from one thing to another; a detail is a value such as a date or a number. For each, say how many one record has: `exactly one`, `at most one`, `at least one` or `any number`. These become your rules.

- For a thing with an archetype, to use the archetype's usual link or detail, give `use`, such as `startsAt`, `playedBy` or `name`.
- Where your team has its own word for a usual one, give your own `name` and `kind_of`, such as `"kind_of": "participant"` for "booked".
- `min`, `max`, `values` (a list of allowed words) and `pattern` add to the rule. `message` is what a colleague reads when a record breaks it.

```json
{"links": [
  {"from": "Shift", "name": "atVenue", "label": "at venue", "to": "Venue", "how_many": "exactly one",
   "message": "A shift needs exactly one venue"},
  {"from": "Shift", "use": "startsAt", "to": "datetime", "how_many": "exactly one"}]}
```

A detail's `to` is one of `text`, `number`, `whole`, `date`, `datetime`, `boolean` or `web`.

### 10. `open_terms`: reuse open vocabularies

The wizard offers terms from SKOS, PROV-O, ORG, FOAF, schema.org, OWL-Time and Dublin Core that fit each thing: those of its archetype, or, for a thing with none, those of every archetype. For each you choose to `specialise` it (your thing is a kind of it) or `align` with it (it means much the same), or leave it. Nothing is imported whole. Send an empty list to reuse none.

```json
{"reuse": [{"thing": "Shift", "term": "prov:Activity", "mode": "specialise"}]}
```

### 11. `records`: sample records, and one broken for each rule

Make two or three records that meet every rule, and for each thing with rules, one record that breaks a rule on purpose, with one fault. A rule no record breaks has not been shown to work, so the check at the end fails until each has one. The step lists the things still waiting, under `rules_to_break`. Use made-up records only.

```json
{"records": [
  {"id": "st-marks", "thing": "Venue", "values": {"name": "St Mark's Hall"}},
  {"id": "sat", "thing": "Shift", "values": {"atVenue": "st-marks", "startsAt": "2027-03-14T09:00:00"}},
  {"id": "sun", "thing": "Shift", "values": {"startsAt": "2027-03-15T10:00:00"}, "breaks": true, "note": "no venue"}]}
```

### 12. `finish`: write, check and open

Send an empty answer, `{}`. The wizard writes the files and runs every check of `prontoview validate`. It answers with the result of each check and the way to open the files:

- in an AI app, the app calls `view_in_browser` and gives you an address on your own machine;
- in a terminal, `--open` opens them, or run the `prontoview serve` command it prints.

## Changing an answer

Give any step's answer again. The wizard keeps the rest and rewrites the files. In a terminal, put the new answer in an answers file under the step's name and run `prontoview wizard NAME --answers FILE`.
