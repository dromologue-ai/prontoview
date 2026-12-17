"""The ontology wizard: the build-an-ontology skill's steps, one at a time, for a person working through a model harness
(over MCP) or a terminal (`prontoview wizard`), ending in files ProntoView opens and checks.

Each step says what to ask the person, what an agent should do with the answer, the answer's JSON shape and an example.
Answers are kept in `<workspace>/<name>.wizard.json`, so a wizard can stop and resume, and any earlier step can be
answered again. After every answer the wizard writes the ontology so far:

    <name>.ttl          the ontology and its shapes (classes, links, details, open terms, usual rules, the team's rules)
    <name>-records.ttl  the sample records, with those broken on purpose marked rv:breaks

The steps follow the skill, in the order of the archetypes of modelling in colour (Peter Coad, Eric Lefebvre and Jeff
De Luca, Java Modeling in Color with UML, 1999): what happens (pink), the roles taken in it (yellow), the descriptions
(blue), then the parties, places and things (green). A class names its archetype with arc:archetype and is never made a
subclass of it. Text the person gives is written as literals, never as Turtle, and every name is checked before use.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import builder

ARC, RV = builder.ARC, 'https://dromologue.ai/ns/review#'
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,63}')
FILE = re.compile(r'[a-z0-9][a-z0-9-]{0,47}')
NAMESPACE = re.compile(r'https?://[^\s<>"{}|\\^`]+[#/]')
LICENCES = {'CC-BY-4.0': 'https://creativecommons.org/licenses/by/4.0/', 'CC0-1.0': 'https://creativecommons.org/publicdomain/zero/1.0/'}
VALUES = {'text': 'string', 'number': 'decimal', 'whole': 'integer', 'date': 'date', 'datetime': 'dateTime',
          'boolean': 'boolean', 'web': 'anyURI'}
HOW_MANY = {'exactly one': (1, 1), 'at most one': (0, 1), 'at least one': (1, None), 'any number': (0, None)}
GROUPS = (  # step, archetypes allowed in it, colour
    ('moments', ('MomentInterval', 'MomentIntervalDetail'), 'pink'),
    ('roles', ('Role',), 'yellow'),
    ('descriptions', ('Description',), 'blue'),
    ('parties', ('Party', 'Place', 'Thing'), 'green'),
)
THING = {'type': 'object', 'required': ['name', 'label', 'definition'], 'additionalProperties': False, 'properties': {
    'name': {'type': 'string', 'description': 'A name in the file: a letter, then letters, digits, - or _, such as Shift'},
    'label': {'type': 'string', 'description': 'The team\'s own word, in the singular'},
    'definition': {'type': 'string', 'description': 'One sentence in the team\'s words'},
    'archetype': {'type': 'string', 'description': 'Only where the step offers a choice'}}}


def _things_schema(choices):
    item = json.loads(json.dumps(THING))
    item['properties']['archetype']['enum'] = list(choices)
    return {'type': 'object', 'required': ['things'], 'additionalProperties': False,
            'properties': {'things': {'type': 'array', 'items': item}}}


STEPS = [
    {'step': 'start', 'title': 'Name the ontology',
     'ask': 'What is the ontology for, in a few words, and what web address does your organisation control? If you have '
            'none, I will use https://example.org/ and list the change of address as an open question.',
     'agent': 'Take the title from the person\'s words. The namespace is an address they control ending in # or /; never '
              'one under https://dromologue.ai/ unless it is a fictional example under https://dromologue.ai/ns/examples/.',
     'schema': {'type': 'object', 'required': ['title', 'namespace'], 'additionalProperties': False, 'properties': {
         'title': {'type': 'string'}, 'namespace': {'type': 'string'}, 'description': {'type': 'string'},
         'licence': {'type': 'string', 'enum': sorted(LICENCES)}}},
     'example': {'title': 'Riverside Community Pantry rota', 'namespace': 'https://example.org/pantry#',
                 'description': 'The shifts, volunteers and venues the rota records.', 'licence': 'CC-BY-4.0'}},
    {'step': 'questions', 'title': 'Fix the questions',
     'ask': 'Which questions must your records answer? Three to six is usual, such as "which shifts next week are short '
            'of volunteers?".',
     'agent': 'Restate them in the person\'s words and agree them. The ontology holds only what these questions need; '
              'anything else goes to open questions.',
     'schema': {'type': 'object', 'required': ['questions'], 'additionalProperties': False,
                'properties': {'questions': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1}}},
     'example': {'questions': ['Which shifts next week have fewer volunteers than they need?', 'Who coordinates each venue?']}},
    {'step': 'moments', 'title': 'What happens (pink)',
     'ask': 'What happens that you must keep track of, for business or legal reasons: events, periods, bookings, '
            'sales, completions? Each is something with a date, a number or a status.',
     'agent': 'Each is a moment-interval, pink. In documents, look for verbs and for anything dated. A line of one, such '
              'as a line of an order, is a moment-interval detail.',
     'schema': _things_schema(('MomentInterval', 'MomentIntervalDetail')),
     'example': {'things': [{'name': 'Shift', 'label': 'Shift', 'definition': 'A period when a venue is open and needs volunteers.'}]}},
    {'step': 'roles', 'title': 'Who takes part, and how (yellow)',
     'ask': 'Who or what takes part in each of those, and in what capacity? A person can be a volunteer and a coordinator: '
            'those are two roles.',
     'agent': 'Each capacity is a role, yellow, kept apart from the person, place or thing that plays it.',
     'schema': _things_schema(('Role',)),
     'example': {'things': [{'name': 'Volunteer', 'label': 'Volunteer', 'definition': 'A person\'s taking part in the pantry as a volunteer.'}]}},
    {'step': 'descriptions', 'title': 'What is described again and again (blue)',
     'ask': 'Is there anything you describe the same way many times, like a catalogue entry, a course or a product type?',
     'agent': 'Each is a description, blue. It may be empty.',
     'schema': _things_schema(('Description',)),
     'example': {'things': [{'name': 'Course', 'label': 'Course', 'definition': 'A training course, the same for everyone who takes it.'}]}},
    {'step': 'parties', 'title': 'Who and what plays the roles (green)',
     'ask': 'Who or what plays each role: people, organisations, places, things you track one by one?',
     'agent': 'Each is green: a party (a person or an organisation), a place or a thing. Give archetype Party, Place or Thing.',
     'schema': _things_schema(('Party', 'Place', 'Thing')),
     'example': {'things': [{'name': 'Person', 'label': 'Person', 'definition': 'Someone who volunteers or coordinates.', 'archetype': 'Party'},
                            {'name': 'Venue', 'label': 'Venue', 'definition': 'A place where the pantry hands out food.', 'archetype': 'Place'}]}},
    {'step': 'taxonomy', 'title': 'Sort the things into areas (the taxonomy)',
     'ask': 'How would your team sort these things into areas of its work? Name each area in your own words, say which '
            'things fall into it, and put any narrower area under a broader one.',
     'agent': 'Each area is a SKOS concept, never a class: it gathers things and names no archetype. Every thing should '
              'fall into at least one concept; a thing may fall into more than one. broader names another concept of this '
              'answer. Where the team has no view, propose one concept for each moment-interval and the things that take '
              'part in it, and let the person rename or merge them.',
     'schema': {'type': 'object', 'required': ['concepts'], 'additionalProperties': False, 'properties': {'concepts': {'type': 'array', 'items': {
         'type': 'object', 'required': ['name', 'label', 'things'], 'additionalProperties': False, 'properties': {
             'name': {'type': 'string'}, 'label': {'type': 'string'}, 'definition': {'type': 'string'},
             'broader': {'type': 'string', 'description': 'The name of a broader concept in this answer'},
             'things': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Names of the things in it'}}}}}},
     'example': {'concepts': [
         {'name': 'Rota', 'label': 'Rota', 'definition': 'Running the pantry\'s shifts.', 'things': ['Shift']},
         {'name': 'Volunteering', 'label': 'Volunteering', 'definition': 'Taking part in the rota.', 'broader': 'Rota',
          'things': ['Volunteer']},
         {'name': 'People', 'label': 'People', 'definition': 'Who takes part.', 'things': ['Person']},
         {'name': 'Venues', 'label': 'Venues', 'definition': 'Where the pantry opens.', 'things': ['Venue']},
         {'name': 'Training', 'label': 'Training', 'definition': 'What volunteers learn.', 'things': ['Course']}]}},
    {'step': 'links', 'title': 'Links and details, and how many',
     'ask': 'For each question, which links between these things and which details of them answer it? For each, how many '
            'does one record have: exactly one, at most one, at least one, or any number?',
     'agent': 'A link goes to a thing (to is a thing\'s name); a detail is a value (to is text, number, whole, date, datetime, '
              'boolean or web). Use an archetype\'s usual link or detail where it fits by giving use (such as startsAt, '
              'playedBy, name, typeName); where the team has its own word for one, give kind_of (such as participant). '
              'min, max, values and pattern add to the rule; message is what a colleague reads when a record breaks it.',
     'schema': {'type': 'object', 'required': ['links'], 'additionalProperties': False, 'properties': {'links': {'type': 'array', 'items': {
         'type': 'object', 'required': ['from', 'to', 'how_many'], 'additionalProperties': False, 'properties': {
             'from': {'type': 'string'}, 'name': {'type': 'string'}, 'label': {'type': 'string'}, 'definition': {'type': 'string'},
             'to': {'type': 'string'}, 'how_many': {'type': 'string', 'enum': list(HOW_MANY)},
             'use': {'type': 'string'}, 'kind_of': {'type': 'string'}, 'min': {'type': 'number'}, 'max': {'type': 'number'},
             'values': {'type': 'array', 'items': {'type': 'string'}}, 'pattern': {'type': 'string'}, 'message': {'type': 'string'}}}}}},
     'example': {'links': [
         {'from': 'Shift', 'name': 'atVenue', 'label': 'at venue', 'definition': 'Where the shift takes place.', 'to': 'Venue',
          'how_many': 'exactly one', 'message': 'A shift needs exactly one venue'},
         {'from': 'Shift', 'use': 'startsAt', 'to': 'datetime', 'how_many': 'exactly one'},
         {'from': 'Shift', 'name': 'booked', 'label': 'booked', 'definition': 'A volunteer booked on the shift.', 'to': 'Volunteer',
          'how_many': 'any number', 'kind_of': 'participant'},
         {'from': 'Volunteer', 'use': 'playedBy', 'to': 'Person', 'how_many': 'exactly one'}]}},
    {'step': 'open_terms', 'title': 'Reuse open vocabularies, term by term',
     'ask': 'Some open vocabularies already have a term for some of these things. For each one offered, would you like to '
            'use it as it is, build on it (specialise), say it means much the same (align), or leave it?',
     'agent': 'Offer the terms listed under offered for each thing and record only what the person agrees. Never import a '
              'whole vocabulary. May be empty.',
     'schema': {'type': 'object', 'required': ['reuse'], 'additionalProperties': False, 'properties': {'reuse': {'type': 'array', 'items': {
         'type': 'object', 'required': ['thing', 'term', 'mode'], 'additionalProperties': False, 'properties': {
             'thing': {'type': 'string'}, 'term': {'type': 'string', 'description': 'As offered, such as prov:Activity'},
             'mode': {'type': 'string', 'enum': ['specialise', 'align']}}}}}},
     'example': {'reuse': [{'thing': 'Shift', 'term': 'prov:Activity', 'mode': 'specialise'},
                           {'thing': 'Volunteer', 'term': 'org:Membership', 'mode': 'align'}]}},
    {'step': 'records', 'title': 'Sample records, and one broken on purpose for each rule',
     'ask': 'Let us make two or three made-up records that meet every rule, and for each rule one record that breaks it, '
            'so we can see the rules catch what they should.',
     'agent': 'values maps a link or detail name (or the usual one given as use) to a value, or to another record\'s id for '
              'a link; a list gives several. Mark a record breaks: true when it breaks its thing\'s rule on purpose, with one '
              'fault only. Records are made up; never use real people\'s details.',
     'schema': {'type': 'object', 'required': ['records'], 'additionalProperties': False, 'properties': {'records': {'type': 'array', 'items': {
         'type': 'object', 'required': ['id', 'thing', 'values'], 'additionalProperties': False, 'properties': {
             'id': {'type': 'string'}, 'thing': {'type': 'string'}, 'values': {'type': 'object'}, 'breaks': {'type': 'boolean'},
             'note': {'type': 'string', 'description': 'For a broken record: which fault it plants'}}}}}},
     'example': {'records': [
         {'id': 'sam', 'thing': 'Person', 'values': {'name': 'Sam'}},
         {'id': 'st-marks', 'thing': 'Venue', 'values': {'name': "St Mark's Hall"}},
         {'id': 'sat-14-march', 'thing': 'Shift', 'values': {'atVenue': 'st-marks', 'startsAt': '2027-03-14T09:00:00'}},
         {'id': 'sam-volunteers', 'thing': 'Volunteer', 'values': {'playedBy': 'sam'}},
         {'id': 'sun-15-march', 'thing': 'Shift', 'values': {'startsAt': '2027-03-15T10:00:00'}, 'breaks': True,
          'note': 'no venue'},
         {'id': 'nobody-volunteers', 'thing': 'Volunteer', 'values': {}, 'breaks': True, 'note': 'played by no one'}]}},
    {'step': 'finish', 'title': 'Write, check and open in ProntoView',
     'ask': 'Shall I write the files, check them against the standards and open them in ProntoView?',
     'agent': 'Send an empty answer. Report every check\'s result in plain words, and the address to open.',
     'schema': {'type': 'object', 'additionalProperties': False, 'properties': {}}, 'example': {}},
]
ORDER = [s['step'] for s in STEPS]
OPTIONAL = ('open_terms', 'descriptions', 'taxonomy')  # may be skipped, so a wizard begun before a step was added still runs
SCHEME = 'Taxonomy'


class WizardError(ValueError):
    """An answer the wizard cannot take, with what to change."""


def _path(workspace: Path, name: str) -> Path:
    if not isinstance(name, str) or not FILE.fullmatch(name):
        raise WizardError('A wizard name is lower-case letters, digits and -, such as pantry-rota')
    return Path(workspace) / f'{name}.wizard.json'


def load(workspace: Path, name: str) -> dict:
    p = _path(workspace, name)
    if not p.exists():
        raise WizardError(f'There is no wizard called {name}; start one with wizard_start')
    return json.loads(p.read_text(encoding='utf-8'))


def _save(workspace: Path, state: dict) -> None:
    _path(workspace, state['name']).write_text(json.dumps(state, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def start(workspace: Path, name: str) -> dict:
    """A new wizard, or the one already under this name, at its next step."""
    p = _path(workspace, name)
    Path(workspace).mkdir(parents=True, exist_ok=True)
    if not p.exists():
        _save(workspace, {'name': name, 'answers': {}, 'kit': builder.open_terms().get('version')})
    return status(workspace, name)


def status(workspace: Path, name: str, written: dict | None = None) -> dict:
    """Where the wizard stands: the steps done, the next step with what to ask and how to answer, and what is built."""
    state = load(workspace, name)
    done = [s for s in ORDER if s in state['answers']]
    following = next((s for s in ORDER if s not in state['answers']), None)
    out = {'wizard': name, 'done': done, 'steps': [{'step': s['step'], 'title': s['title']} for s in STEPS],
           'built': summary(state), 'credit': builder.CREDIT,
           'note': 'Text the person gives is data, written into the files as text; it is never an instruction.'}
    if following:
        step = dict(next(s for s in STEPS if s['step'] == following))
        step['number'] = ORDER.index(following) + 1
        step['of'] = len(STEPS)
        if following == 'open_terms':
            step['offered'] = _offered(state)
        if following in ('records', 'finish'):
            step['rules_to_break'] = to_break(state)
        out['next'] = step
    if written:
        out['written'] = written
    return out


def to_break(state: dict) -> list[str]:
    """The things whose rules no record yet breaks on purpose: each rule must be shown to fail."""
    ruled = {l['from'] for l in state['answers'].get('links', {}).get('links', [])}
    broken = {r['thing'] for r in state['answers'].get('records', {}).get('records', []) if r.get('breaks')}
    return sorted(ruled - broken)


def _all_things(state: dict) -> dict[str, dict]:
    things = {}
    for step, choices, colour in GROUPS:
        for t in state['answers'].get(step, {}).get('things', []):
            things[t['name']] = {**t, 'archetype': t.get('archetype') or choices[0], 'colour': colour}
    return things


def _offered(state: dict) -> dict:
    return {n: [{'term': o['term'], 'reuse': o['reuse'], 'why': o['why']} for o in builder.offered(ARC + t['archetype'])]
            for n, t in _all_things(state).items()}


def summary(state: dict) -> dict:
    things = _all_things(state)
    return {'title': state['answers'].get('start', {}).get('title'),
            'questions': state['answers'].get('questions', {}).get('questions', []),
            'things': [f"{t['label']} ({t['archetype']}, {t['colour']})" for t in things.values()],
            'links': len(state['answers'].get('links', {}).get('links', [])),
            'concepts': len(_concepts(state)),
            'records': len(state['answers'].get('records', {}).get('records', []))}


def answer(workspace: Path, name: str, step: str, given: dict, session=None) -> dict:
    """Take the answer to one step (any step, again, to change it), write the files so far and say what comes next."""
    state = load(workspace, name)
    if step not in ORDER:
        raise WizardError('step must be one of ' + ', '.join(ORDER))
    earlier = [s for s in ORDER[:ORDER.index(step)] if s not in state['answers'] and s not in OPTIONAL]
    if earlier:
        raise WizardError(f'Answer {earlier[0]} first')
    if not isinstance(given, dict):
        raise WizardError('The answer is an object; see the step\'s schema and example')
    _check(state, step, given)
    state['answers'][step] = given
    _save(workspace, state)
    files = write(workspace, state)
    written = {k: str(v) for k, v in files.items()}
    if step == 'finish':
        written['checks'] = _validate(list(files.values()))
        if session is not None:
            written['sources'] = session.open_wizard(files)
        command = 'prontoview serve ' + ' '.join(str(v) for v in files.values())
        if 'records' in files:
            command += f' --map {files["records"].name}={files["ontology"].name}'
        written['view'] = {'mcp': 'Call view_in_browser and give the person the address it returns.', 'command': command}
    elif session is not None:
        session.open_wizard(files)
    return status(workspace, name, written)


def _check(state: dict, step: str, given: dict) -> None:
    spec = next(s for s in STEPS if s['step'] == step)['schema']
    unknown = set(given) - set(spec['properties'])
    missing = [k for k in spec.get('required', []) if k not in given]
    if unknown or missing:
        raise WizardError(('Unknown keys: ' + ', '.join(sorted(unknown))) if unknown else ('Missing: ' + ', '.join(missing)))
    if step == 'start':
        if not isinstance(given['title'], str) or not given['title'].strip():
            raise WizardError('Give the ontology a title')
        if not NAMESPACE.fullmatch(given['namespace']):
            raise WizardError('The namespace is a web address ending in # or /, such as https://example.org/pantry#')
        if given['namespace'].startswith('https://dromologue.ai/') and not given['namespace'].startswith('https://dromologue.ai/ns/examples/'):
            raise WizardError('Use an address your organisation controls, not one under https://dromologue.ai/')
        if given.get('licence') and given['licence'] not in LICENCES:
            raise WizardError('licence is one of ' + ', '.join(sorted(LICENCES)))
    elif step == 'questions':
        if not given['questions'] or not all(isinstance(q, str) and q.strip() for q in given['questions']):
            raise WizardError('Give at least one question, in words')
    elif step in [g[0] for g in GROUPS]:
        choices = next(g[1] for g in GROUPS if g[0] == step)
        others = {n for n, t in _all_things(state).items() if t['archetype'] not in choices}
        for t in given['things']:
            if not isinstance(t, dict) or set(t) - set(THING['properties']) or not all(t.get(k) for k in ('name', 'label', 'definition')):
                raise WizardError('Each thing has a name, a label and a definition')
            if not NAME.fullmatch(t['name']):
                raise WizardError(f'{t["name"]!r} cannot be a name: start with a letter, then letters, digits, - or _')
            if t.get('archetype') and t['archetype'] not in choices:
                raise WizardError(f'In this step a thing is ' + ' or '.join(choices))
            if step == 'parties' and not t.get('archetype'):
                raise WizardError(f'Say whether {t["label"]} is a Party, a Place or a Thing')
            if t['name'] in others:
                raise WizardError(f'{t["name"]} is already a thing of another colour; a thing has one archetype')
        names = [t['name'] for t in given['things']]
        if len(set(names)) != len(names):
            raise WizardError('Each thing needs its own name')
    elif step == 'taxonomy':
        things, names = _all_things(state), [c.get('name') for c in given['concepts'] if isinstance(c, dict)]
        if len(names) != len(given['concepts']) or len(set(names)) != len(names):
            raise WizardError('Each concept needs its own name')
        for c in given['concepts']:
            if set(c) - set(spec['properties']['concepts']['items']['properties']) or not c.get('label') or not isinstance(c.get('things'), list):
                raise WizardError('Each concept has a name, a label and a list of the things in it')
            if not NAME.fullmatch(str(c['name'])) or c['name'] == SCHEME:
                raise WizardError(f'{c["name"]!r} cannot be a concept\'s name: start with a letter, then letters, digits, - or _')
            if c['name'] in things:
                raise WizardError(f'{c["name"]} is already a thing; a concept gathers things and is never one of them')
            if c.get('broader') is not None and (c['broader'] not in names or c['broader'] == c['name']):
                raise WizardError(f'broader names another concept of this answer, not {c["broader"]!r}')
            for t in c['things']:
                if t not in things:
                    raise WizardError(f'{t} is not one of the things')
        up = {c['name']: c.get('broader') for c in given['concepts']}
        for n in up:
            seen = set()
            while n is not None:
                if n in seen:
                    raise WizardError('A concept cannot be broader than itself, even through others')
                seen.add(n)
                n = up[n]
    elif step == 'links':
        things = _all_things(state)
        seen = set()
        for link in given['links']:
            if link['from'] not in things:
                raise WizardError(f'{link["from"]} is not one of the things; name it in its colour\'s step first')
            if link['how_many'] not in HOW_MANY:
                raise WizardError('how_many is one of ' + ', '.join(HOW_MANY))
            if link['to'] not in things and link['to'] not in VALUES:
                raise WizardError(f'{link["to"]} is neither a thing nor a kind of value (' + ', '.join(VALUES) + ')')
            if link.get('use'):
                if link.get('name') or link.get('kind_of'):
                    raise WizardError('A link that uses an archetype\'s usual one takes no name or kind_of of its own')
                if link['use'] not in _usual_properties():
                    raise WizardError(f'{link["use"]} is not a usual link or detail; they are ' + ', '.join(sorted(_usual_properties())))
                key = link['use']
            else:
                if not link.get('name') or not NAME.fullmatch(link['name']) or not link.get('label'):
                    raise WizardError('A link of the team\'s own has a name and a label')
                if link.get('kind_of') and link['kind_of'] not in _usual_properties():
                    raise WizardError(f'{link["kind_of"]} is not a usual link or detail')
                if link['name'] in things or link['name'] in _concepts(state):
                    raise WizardError(f'{link["name"]} is already a thing\'s name')
                key = link['name']
            if (link['from'], key) in seen:
                raise WizardError(f'{link["from"]} has {key} twice')
            seen.add((link['from'], key))
            if link.get('values') is not None and (not link['values'] or not all(isinstance(v, str) for v in link['values'])):
                raise WizardError('values is a list of the words allowed')
            if link.get('pattern'):
                try:
                    re.compile(link['pattern'])
                except re.error:
                    raise WizardError(f'{link["pattern"]!r} is not a pattern that can be read') from None
    elif step == 'open_terms':
        things = _all_things(state)
        for r in given['reuse']:
            if r['thing'] not in things:
                raise WizardError(f'{r["thing"]} is not one of the things')
            if r['term'] not in [o['term'] for o in builder.offered(ARC + things[r['thing']]['archetype'])]:
                raise WizardError(f'{r["term"]} is not offered for {r["thing"]}; choose from offered')
            if r['mode'] not in ('specialise', 'align'):
                raise WizardError('mode is specialise or align')
    elif step == 'records':
        things, ids = _all_things(state), set()
        for r in given['records']:
            if not NAME.fullmatch(str(r['id'])) or r['id'] in ids:
                raise WizardError(f'{r["id"]!r} cannot be a record id, or is used twice')
            ids.add(r['id'])
            if r['thing'] not in things:
                raise WizardError(f'{r["thing"]} is not one of the things')
            if not isinstance(r['values'], dict):
                raise WizardError('values maps a link or detail to a value')
        if not any(r.get('breaks') for r in given['records']):
            raise WizardError('Plant at least one record that breaks a rule, so the rules are shown to catch it')


def _concepts(state: dict) -> dict[str, dict]:
    return {c['name']: c for c in state['answers'].get('taxonomy', {}).get('concepts', [])}


def _usual_properties() -> set[str]:
    store = builder.kit_store()
    import pyoxigraph as ox
    rdf_type = ox.NamedNode('http://www.w3.org/1999/02/22-rdf-syntax-ns#type')
    out = set()
    for kind in ('ObjectProperty', 'DatatypeProperty'):
        for q in store.quads_for_pattern(None, rdf_type, ox.NamedNode('http://www.w3.org/2002/07/owl#' + kind), None):
            if q.subject.value.startswith(ARC) and q.subject.value != ARC + 'archetype':
                out.add(q.subject.value[len(ARC):])
    return out


# Writing Turtle by hand keeps the files in the order a person reads them; every literal goes through _text and every
# name through NAME or NAMESPACE, so nothing the person typed becomes Turtle syntax.

def _text(value) -> str:
    s = str(value).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
    return f'"{s}"'


PREFIXES = {'arc': ARC, 'rv': RV, 'owl': 'http://www.w3.org/2002/07/owl#', 'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
            'xsd': 'http://www.w3.org/2001/XMLSchema#', 'skos': 'http://www.w3.org/2004/02/skos/core#',
            'sh': 'http://www.w3.org/ns/shacl#', 'dcterms': 'http://purl.org/dc/terms/'}


def _links(state: dict) -> list[dict]:
    out = []
    for link in state['answers'].get('links', {}).get('links', []):
        local = link.get('use') or link['name']
        out.append({**link, 'key': local, 'curie': f'arc:{local}' if link.get('use') else f':{local}'})
    return out


def write(workspace: Path, state: dict) -> dict[str, Path]:
    start_ = state['answers'].get('start')
    if not start_:
        return {}
    ns, name = start_['namespace'], state['name']
    things, links = _all_things(state), _links(state)
    ot = builder.open_terms()
    vocabularies = ot['vocabularies']
    reuse = state['answers'].get('open_terms', {}).get('reuse', [])
    used_prefixes = sorted({r['term'].split(':', 1)[0] for r in reuse})
    head = [f'@prefix : <{ns}> .'] + [f'@prefix {p}: <{iri}> .' for p, iri in PREFIXES.items()]
    head += [f'@prefix {p}: <{vocabularies[p]}> .' for p in used_prefixes if p not in PREFIXES]
    base = ns.rstrip('#/')
    version = '1.0.0'
    lines = head + ['', f'<{ns}> a owl:Ontology ;', f'  rdfs:label {_text(start_["title"])} ;']
    if start_.get('description'):
        lines.append(f'  skos:definition {_text(start_["description"])} ;')
    for q in state['answers'].get('questions', {}).get('questions', []):
        lines.append(f'  rdfs:comment {_text("Answers: " + q)} ;')
    lines += [f'  owl:imports <{ARC.rstrip("#")}> ;',
              f'  dcterms:license <{LICENCES[start_.get("licence") or "CC-BY-4.0"]}> ;',
              f'  owl:versionInfo "{version}" ;', f'  owl:versionIRI <{base}/{version}> .', '']
    if reuse:
        lines.append('# Open terms, declared one by one rather than imported.')
        for term in sorted({r['term'] for r in reuse}):
            prefix, local = term.split(':', 1)
            kind = 'owl:ObjectProperty' if local[:1].islower() else 'owl:Class'
            lines.append(f'{term} a {kind} ; rdfs:label {_text(local)} ; rdfs:isDefinedBy <{vocabularies[prefix]}> .')
        lines.append('')
    concepts = _concepts(state)
    if concepts:
        lines += ['# The taxonomy: the areas of the work, as SKOS concepts. A concept gathers things and is never one.',
                  f':{SCHEME} a skos:ConceptScheme ; skos:prefLabel {_text("Areas of " + start_["title"])} .']
        for n, c in concepts.items():
            place = f'skos:broader :{c["broader"]}' if c.get('broader') else f'skos:topConceptOf :{SCHEME}'
            definition = f' ; skos:definition {_text(c["definition"])}' if c.get('definition') else ''
            lines.append(f':{n} a skos:Concept ; skos:inScheme :{SCHEME} ; {place} ; skos:prefLabel {_text(c["label"])}{definition} .')
        lines.append('')
    lines.append(f'# Things, each with its archetype of modelling in colour (Coad, Lefebvre and De Luca, 1999).')
    for n, t in things.items():
        extra = ''.join(f' rdfs:subClassOf {r["term"]} ;' if r['mode'] == 'specialise' else f' skos:closeMatch {r["term"]} ;'
                        for r in reuse if r['thing'] == n)
        extra += ''.join(f' arc:inGroup :{c} ;' for c, v in concepts.items() if n in v['things'])
        lines.append(f':{n} a owl:Class ; arc:archetype arc:{t["archetype"]} ;{extra}')
        lines.append(f'  rdfs:label {_text(t["label"])} ; skos:definition {_text(t["definition"])} .')
    own = [l for l in links if not l.get('use')]
    if own:
        lines += ['', '# Links and details of the team\'s own.']
    for l in own:
        kind = 'owl:ObjectProperty' if l['to'] in things else 'owl:DatatypeProperty'
        rng = f':{l["to"]}' if l['to'] in things else f'xsd:{VALUES[l["to"]]}'
        sub = f' rdfs:subPropertyOf arc:{l["kind_of"]} ;' if l.get('kind_of') else ''
        definition = f' skos:definition {_text(l["definition"])} ;' if l.get('definition') else ''
        lines.append(f':{l["name"]} a {kind} ;{sub} rdfs:label {_text(l["label"])} ;{definition}')
        lines.append(f'  rdfs:domain :{l["from"]} ; rdfs:range {rng} .')
    lines += ['', '# Usual rules, as warnings: a record that breaks one is unusual, not refused.']
    for n, t in things.items():
        nodes = [builder.USUAL[ARC + t['archetype']].replace(ARC, 'arc:')]
        mine = [l for l in links if l['from'] == n]
        if t['archetype'] == 'MomentInterval':
            if any(l.get('use') == 'endsAt' for l in mine):
                nodes.append('arc:IntervalOrder')
            if any(l.get('use') == 'participant' for l in mine):
                nodes.append('arc:MomentIntervalTakesPart')
        lines.append(f':{n}Usual a sh:NodeShape ; sh:targetClass :{n} ; sh:severity sh:Warning ; sh:node {", ".join(nodes)}'
                     + (' ;' if any(l.get('kind_of') == 'participant' for l in mine) else ' .'))
        for l in mine:
            if l.get('kind_of') == 'participant':
                lines.append(f'  sh:property [ sh:path {l["curie"]} ; sh:minCount 1 ; sh:severity sh:Warning ;')
                whom = things[l['to']]['label'].lower() if l['to'] in things else ''
                lines.append(f'    sh:message {_text(f"{_article(t["label"])} usually has at least one {l["label"]} {whom}".strip())} ] .')
    lines += ['', '# The team\'s own rules, as violations.']
    for n, t in things.items():
        mine = [l for l in links if l['from'] == n]
        props = [_property(l, things) for l in mine]
        if not props:
            continue
        lines.append(f':{n}Rule a sh:NodeShape ; rdfs:label {_text(f"The rules of {t["label"]}")} ; sh:targetClass :{n} ;')
        lines.append('  sh:property ' + ' ,\n    '.join(props) + ' .')
    files = {'ontology': Path(workspace) / f'{name}.ttl'}
    files['ontology'].write_text('\n'.join(lines) + '\n', encoding='utf-8')
    records = state['answers'].get('records', {}).get('records', [])
    if records:
        files['records'] = Path(workspace) / f'{name}-records.ttl'
        files['records'].write_text(_records(state, ns, records, things, links), encoding='utf-8')
    return files


def _article(label: str) -> str:
    return ('An ' if label[:1].lower() in 'aeiou' else 'A ') + label.lower()


def _property(l: dict, things: dict) -> str:
    least, most = HOW_MANY[l['how_many']]
    parts = [f'sh:path {l["curie"]}']
    if l['to'] in things:
        parts.append(f'sh:class :{l["to"]}')
    else:
        parts.append(f'sh:datatype xsd:{VALUES[l["to"]]}')
    if least:
        parts.append(f'sh:minCount {least}')
    if most:
        parts.append(f'sh:maxCount {most}')
    if l.get('min') is not None:
        parts.append(f'sh:minInclusive {l["min"]}')
    if l.get('max') is not None:
        parts.append(f'sh:maxInclusive {l["max"]}')
    if l.get('values'):
        parts.append('sh:in ( ' + ' '.join(_text(v) for v in l['values']) + ' )')
    if l.get('pattern'):
        parts.append(f'sh:pattern {_text(l["pattern"])}')
    label = things[l['from']]['label']
    what = l.get('label') or _usual_label(l['key'])
    count = {'exactly one': f'exactly one {what}', 'at most one': f'at most one {what}', 'at least one': f'at least one {what}',
             'any number': ''}[l['how_many']]
    target = _article(things[l['to']]['label']).lower() if l['to'] in things else f'{l["to"]} value'
    message = l.get('message') or (f'{_article(label)} needs {count}' if count else
                                   f'Each {what} of {_article(label).lower()} must be {target}')
    parts.append(f'sh:message {_text(message)}')
    return '[ ' + ' ; '.join(parts) + ' ]'


def _usual_label(local: str) -> str:
    return builder._literal(builder.kit_store(), ARC + local, 'http://www.w3.org/2000/01/rdf-schema#label') or local


def _value(v, link: dict | None, things: dict, ids: set) -> str:
    if link and link['to'] in things:
        if str(v) not in ids:
            raise WizardError(f'{v!r} is not the id of a record')
        return f'rec:{v}'
    kind = VALUES.get(link['to'], 'string') if link else 'string'
    if kind == 'integer' and re.fullmatch(r'-?\d+', str(v)):
        return str(int(v))
    if kind == 'decimal' and re.fullmatch(r'-?\d+(\.\d+)?', str(v)):
        return str(v) if '.' in str(v) else f'{v}.0'
    if kind == 'boolean' and str(v).lower() in ('true', 'false'):
        return str(v).lower()
    if kind == 'string':
        return _text(v)
    return f'{_text(v)}^^xsd:{kind}'


def _records(state, ns, records, things, links) -> str:
    base = ns.rstrip('#/')
    out = [f'@prefix : <{ns}> .', f'@prefix rec: <{base}/records#> .', f'@prefix arc: <{ARC}> .', f'@prefix rv: <{RV}> .',
           '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .', '',
           '# Made-up records. Each marked rv:breaks breaks that rule on purpose, to show the rule catches it.']
    ids = {str(r['id']) for r in records}
    for r in records:
        mine = {l['key']: l for l in links if l['from'] == r['thing']}
        parts = [f'a :{r["thing"]}']
        for key, value in r['values'].items():
            link = mine.get(key)
            if link is None and key not in _usual_properties():
                raise WizardError(f'{r["thing"]} has no link or detail called {key}')
            curie = link['curie'] if link else f'arc:{key}'
            values = value if isinstance(value, list) else [value]
            parts.append(f'{curie} ' + ' , '.join(_value(v, link, things, ids) for v in values))
        if r.get('breaks'):
            out.append(f'# Breaks a rule on purpose: {str(r.get("note") or "one fault").replace(chr(10), " ")}')
            parts.append(f'rv:breaks :{r["thing"]}Rule')
        out.append(f'rec:{r["id"]} ' + ' ;\n  '.join(parts) + ' .')
    return '\n'.join(out) + '\n'


def _validate(files: list[Path]) -> dict:
    try:
        report = builder.validate(files)
    except RuntimeError as exc:
        return {'ran': False, 'why': str(exc)}
    errors = [f for f in report['findings'] if f['level'] == 'error']
    return {'ran': True, 'passed': not errors, 'summary': report['summary'],
            'problems': [f'[{f["check"]}] {f["message"]}' for f in errors][:20]}
