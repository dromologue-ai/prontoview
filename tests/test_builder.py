"""The ontology builder (change 020, spec 002 B-01 to B-06): one kit shared with the build-an-ontology skill and held to
its lock; the server's and the page's checks agree with each other and with pySHACL on the kit's example; every new kind
of rule says what is wrong; a class is added by archetype and a draft's proposals are accepted or rejected; and
`prontoview validate` runs the skill's checks."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pyoxigraph as ox
import pytest

from prontoview import builder, conform
from prontoview.cli import main
from prontoview.server import Session

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / 'builder' / 'kit'
EX = 'https://dromologue.ai/ns/examples/tool-library#'
CLIENT = ROOT / 'client'


def example_store() -> ox.Store:
    store = ox.Store()
    for name in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl', 'archetypes.ttl', 'archetype-shapes.ttl'):
        store.load((KIT / name).read_bytes(), ox.RdfFormat.TURTLE)
    return store


def items(store) -> list[str]:
    return sorted({q.subject.value for q in store.quads_for_pattern(None, ox.NamedNode(builder.RDF_TYPE), None, None)
                   if q.subject.value.startswith(EX) and isinstance(q.object, ox.NamedNode) and q.object.value.startswith(EX)
                   and not q.subject.value.endswith(('Usual', 'Rule'))})


# B-01: the kit is whole, and matches the skill's when the skill's checkout is beside this one.

def test_the_kit_matches_its_lock_and_a_change_to_it_is_caught(tmp_path):
    assert builder.drift() == []
    copy = tmp_path / 'builder'
    shutil.copytree(builder.home(), copy)
    shutil.copytree(builder.skills_home()[0], tmp_path / 'skills')
    (copy / 'kit' / 'archetype-shapes.ttl').write_text('# changed here alone\n')
    (copy / 'kit' / 'review.ttl').unlink()
    found = builder.drift(copy)
    assert 'kit/archetype-shapes.ttl: differs from KIT-LOCK.json' in found and 'kit/review.ttl: missing from the kit' in found


def test_the_kit_lives_here_and_reads_no_other_repository():
    """Change 034: the kit's home is ProntoView. Its lock names this repository, and nothing in the kit or its tests
    reads another repository's checkout."""
    lock = json.loads((builder.home() / 'KIT-LOCK.json').read_text())
    assert lock['home'] == 'https://github.com/dromologue-ai/prontoview'
    assert builder.drift() == []


def test_the_archetypes_are_named_with_their_colours_and_credited():
    names = [(a['label'], a['colour']) for a in builder.archetypes()]
    assert names[:4] == [('moment-interval', 'pink'), ('moment-interval detail', 'pink'), ('role', 'yellow'), ('description', 'blue')]
    assert all(colour == 'green' for _, colour in names[4:])
    assert 'Coad' in builder.CREDIT and 'Lefebvre' in builder.CREDIT and 'De Luca' in builder.CREDIT
    offered = {t['term'] for t in builder.offered(builder.ARC + 'Role')}
    assert 'org:Membership' in offered and 'skos:definition' in offered


# B-02: the checks agree with pySHACL, and the page's with the server's.

def test_the_server_agrees_with_pyshacl_on_the_kits_example():
    from pyshacl import validate
    import rdflib
    store = example_store()
    rules = conform.Rules([store])
    data, shapes = rdflib.Graph(), rdflib.Graph()
    for name in ('example-ontology.ttl', 'example-data.ttl', 'archetypes.ttl'):
        data.parse(KIT / name)
    for name in ('example-shapes.ttl', 'archetype-shapes.ttl'):
        shapes.parse(KIT / name)
    _, report, _ = validate(data, shacl_graph=shapes, inference='rdfs', allow_warnings=True)
    SH = rdflib.Namespace(conform.SH)
    theirs = {}
    for r in report.objects(None, SH.result):
        sev = str(report.value(r, SH.resultSeverity)).rsplit('#', 1)[-1]
        theirs.setdefault(str(report.value(r, SH.focusNode)), set()).add(sev)
    for iri in items(store):
        mine = rules.check(iri)
        assert mine['conforms'] == ('Violation' not in theirs.get(iri, set())), iri
        assert bool(mine['warnings']) == ('Warning' in theirs.get(iri, set())), iri
    assert not rules.check(EX + 'loan8')['conforms'] and not rules.check(EX + 'line81')['conforms']
    assert rules.check(EX + 'loan7')['conforms']


KINDS = '''@prefix : <https://e.org/#> . @prefix sh: <http://www.w3.org/ns/shacl#> . @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
:Named a sh:NodeShape ; sh:property [ sh:path :name ; sh:minCount 1 ] ; rdfs:label "Named" .
:S a sh:NodeShape ; sh:targetClass :T ; sh:closed true ; sh:ignoredProperties ( rdf:type :name ) ;
  sh:property [ sh:path :start ; sh:lessThan :end ] , [ sh:path :start ; sh:lessThanOrEquals :due ] ,
    [ sh:path :a ; sh:equals :b ] , [ sh:path :a ; sh:disjoint :c ] , [ sh:path :friend ; sh:node :Named ] ,
    [ sh:path :friend ; sh:or ( [ sh:path :age ; sh:minCount 1 ] [ sh:path :born ; sh:minCount 1 ] ) ] ,
    [ sh:path :friend ; sh:and ( :Named [ sh:path :age ; sh:minCount 1 ] ) ] ,
    [ sh:path :enemy ; sh:not :Named ] , [ sh:path :friend ; sh:xone ( :Named [ sh:path :pet ; sh:minCount 1 ] ) ] ,
    [ sh:path :end ; sh:datatype xsd:date ] , [ sh:path :b ; sh:minCount 1 ] , [ sh:path :c ; sh:minCount 1 ] ,
    [ sh:path :due ; sh:minCount 1 ] .
:W a sh:NodeShape ; sh:targetClass :T ; sh:severity sh:Warning ; sh:node :Named .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
'''
ITEM = ''':i a :T ; :start "2027-03-09"^^xsd:date ; :end "2027-03-08"^^xsd:date ; :due "2027-03-01"^^xsd:date ;
  :a 1, 2 ; :b 1 ; :c 2 ; :friend :f ; :enemy :e ; :stray "x" .
:f :colour "red" .
:e :name "E" .
:good a :T ; :name "Good" ; :start "2027-03-01"^^xsd:date ; :end "2027-03-02"^^xsd:date ; :due "2027-03-01"^^xsd:date ;
  :a 1 ; :b 1 ; :c 2 ; :friend :g .
:g :name "G" ; :age 3 .
'''


def kinds_store():
    store = ox.Store()
    text = KINDS.replace('@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n', '')
    store.load(('@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n' + text + ITEM).encode(), ox.RdfFormat.TURTLE)
    return store


def test_each_new_kind_of_rule_says_what_is_wrong():
    result = conform.Rules([kinds_store()]).check('https://e.org/#i')
    said = {(p['constraint'], p['severity']) for p in result['problems']}
    assert {c for c, sev in said if sev == 'Violation'} == {
        'lessThan', 'lessThanOrEquals', 'equals', 'disjoint', 'node', 'or', 'and', 'not', 'xone', 'closed'}
    assert ('node', 'Warning') in said and result['warnings'] == 1 and not result['conforms']
    assert result['unchecked'] == []
    messages = ' | '.join(p['message'] for p in result['problems'])
    assert 'is not less than' in messages and 'stray is not allowed by the rules' in messages and 'which it must not' in messages
    good = conform.Rules([kinds_store()]).check('https://e.org/#good')
    assert good['conforms'] and good['warnings'] == 0, good['problems']


def statements_of(store) -> list[dict]:
    return [{'s': builder._part(q.subject), 'p': q.predicate.value, 'o': builder._part(q.object)}
            for q in store.quads_for_pattern(None, None, None, None)]


@pytest.fixture(scope='module')
def page_checker(tmp_path_factory):
    """The page's checker (client/src/conform.ts), bundled for Node."""
    esbuild = CLIENT / 'node_modules' / '.bin' / 'esbuild'
    if not esbuild.exists():
        pytest.skip('needs the client built: cd client && npm ci')
    out = tmp_path_factory.mktemp('page') / 'conform.cjs'
    entry = out.parent / 'entry.ts'
    entry.write_text(f'''import {{ Checker }} from {json.dumps(str(CLIENT / 'src' / 'conform.ts'))};
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const by = (k: string, f: (s: any) => string) => input.statements.filter((s: any) => f(s) === k);
const key = (n: any) => n.iri ?? n.blank ?? n.value;
const c = new Checker({{ all: input.statements, about: (k: string) => by(k, s => key(s.s)), pointing: (k: string) => by(k, s => key(s.o)) }});
process.stdout.write(JSON.stringify(input.items.map((i: string) => c.check(i, (iri: string) => iri.split(/[#/]/).pop()))));
''')
    subprocess.run([str(esbuild), str(entry), '--bundle', '--platform=node', '--format=cjs', f'--outfile={out}'], check=True,
                   capture_output=True)
    return out


def run_page(script, store, wanted) -> dict:
    done = subprocess.run(['node', str(script)], input=json.dumps({'statements': statements_of(store), 'items': wanted}),
                          capture_output=True, text=True, check=True)
    return {r['iri']: r for r in json.loads(done.stdout)}


def same(result) -> list:
    return sorted((p['constraint'], p['severity'], p['path'] or '') for p in result['problems'])


@pytest.mark.parametrize('which', ['example', 'kinds'])
def test_the_page_judges_as_the_server_does(page_checker, which):
    store = example_store() if which == 'example' else kinds_store()
    wanted = items(store) if which == 'example' else ['https://e.org/#i', 'https://e.org/#good']
    page = run_page(page_checker, store, wanted)
    server = conform.Rules([store])
    local = lambda iri: iri.replace('#', '/').split('/')[-1]  # noqa: E731
    for iri in wanted:
        mine = server.check(iri, local)
        assert (page[iri]['conforms'], page[iri]['warnings'], same(page[iri])) == (mine['conforms'], mine['warnings'], same(mine)), iri


# B-03 and B-04: a class added by archetype, and a draft's proposals decided.

DRAFT = '''@prefix : <https://example.org/pantry#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix arc: <https://dromologue.ai/ns/archetypes#> .
@prefix rv: <https://dromologue.ai/ns/review#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
<https://example.org/pantry#> a owl:Ontology ; rdfs:label "Pantry" ; owl:versionInfo "1.0.0" .
:Shift a owl:Class ; rdfs:label "Shift" ; arc:archetype arc:MomentInterval ; rv:status rv:Proposed ; rv:confidence "high" ;
  rv:quote "every shift needs a coordinator" ; rv:document "handbook.pdf" ; rv:location "page 3" .
:KeyHolder a owl:Class ; rdfs:label "Key holder" ; arc:archetype arc:Role ; rv:status rv:Proposed ; rv:confidence "low" ;
  rv:quote "the key holder opens up" ; rv:document "handbook.pdf" ; rv:location "page 4" .
:KeyHolderUsual a <http://www.w3.org/ns/shacl#NodeShape> ; <http://www.w3.org/ns/shacl#targetClass> :KeyHolder .
'''


def test_a_class_is_added_by_archetype_and_proposals_are_decided(tmp_path):
    path = tmp_path / 'pantry.ttl'
    path.write_text(DRAFT)
    s = Session({'pantry': path}, tmp_path / 'cache', edit=True)
    rev = s.changes('pantry')['revision']
    s.thing('pantry', rev, 'Volunteer', 'Volunteer', 'A person taking part as a volunteer.', builder.ARC + 'Role')
    vol = s.answer('term', {'source': 'pantry', 'iri': 'https://example.org/pantry#Volunteer'})
    assert vol['archetype'] == {'iri': builder.ARC + 'Role', 'label': 'role', 'colour': 'yellow'}
    usual = s.answer('term', {'source': 'pantry', 'iri': 'https://example.org/pantry#VolunteerUsual'})
    said = {(x['predicate'].rsplit('#', 1)[-1], x.get('iri', x.get('value'))) for x in usual['statements']}
    assert ('severity', conform.SH + 'Warning') in said and ('node', builder.ARC + 'RoleUsual') in said
    assert not any(x['predicate'] == 'http://www.w3.org/2000/01/rdf-schema#subClassOf' for x in vol['statements'])
    with pytest.raises(ValueError):
        s.thing('pantry', s.changes('pantry')['revision'], 'Bad', 'Bad', '', 'https://example.org/NotAnArchetype')
    listed = s.answer('review', {'source': 'pantry'})['proposals']
    assert [(p['label'], p['confidence'], p['document'], p['archetype']['colour']) for p in listed] == [
        ('Key holder', 'low', 'handbook.pdf', 'yellow'), ('Shift', 'high', 'handbook.pdf', 'pink')]
    s.decide('pantry', s.changes('pantry')['revision'], 'https://example.org/pantry#Shift', 'accept')
    s.decide('pantry', s.changes('pantry')['revision'], 'https://example.org/pantry#KeyHolder', 'reject')
    assert s.answer('review', {'source': 'pantry'})['proposals'] == []
    text = path.read_text()
    assert 'Shift' in text and 'KeyHolder' not in text and 'review#' not in text.split('@prefix rv:')[-1].split('\n', 1)[-1]
    with pytest.raises(ValueError):
        s.decide('pantry', s.changes('pantry')['revision'], 'https://example.org/pantry#Shift', 'accept')


# B-05: prontoview validate runs the skill's checks.

def test_validate_passes_the_kits_example_and_fails_a_planted_defect(tmp_path, capsys):
    files = [str(KIT / n) for n in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl')]
    assert main(['validate', *files, '--questions', str(KIT / 'queries.yaml')]) == 0
    out = capsys.readouterr().out
    assert 'header       passed' in out and 'can-fail     passed' in out and 'questions    passed' in out
    bad = tmp_path / 'example-ontology.ttl'
    bad.write_text((KIT / 'example-ontology.ttl').read_text() + '\n:Stray a owl:Class .\n')
    assert main(['validate', str(bad), *files[1:]]) == 1
    assert 'A class needs a definition' in capsys.readouterr().out



def test_a_grouping_is_a_concept_and_a_grouping_made_a_class_is_refused(tmp_path, capsys):
    """Change 047: classes of different archetypes share a grouping, a SKOS concept each names with arc:inGroup, and every
    class keeps one archetype. A grouping made a class instead is refused, in words that say why."""
    grouping = ROOT / 'tests' / 'kit' / 'grouping.ttl'
    assert main(['validate', str(grouping)]) == 0
    out = capsys.readouterr().out
    assert 'archetypes   passed' in out and 'terms        passed' in out
    text = grouping.read_text()
    assert text.count(':Resources a skos:Concept') == 1
    said = "A class's grouping (arc:inGroup) is a SKOS concept, not a class, and names no archetype"
    bad = tmp_path / 'grouping.ttl'
    bad.write_text(text.replace(':Resources a skos:Concept', ':Resources a owl:Class'))
    assert main(['validate', str(bad)]) == 1
    out = capsys.readouterr().out
    assert f'Clinician: {said}' in out and 'archetypes   failed' in out
    # A grouping that is a well-formed class of its own is still not a grouping, and only the new rule catches it.
    member = ':Clinician a owl:Class ; arc:archetype arc:Role ; arc:inGroup :Resources'
    assert text.count(member) == 1
    bad.write_text(text.replace(member, member.replace(':Resources', ':Appointment')))
    assert main(['validate', str(bad)]) == 1
    errors = [ln for ln in capsys.readouterr().out.splitlines() if ' error: ' in ln]
    assert len(errors) == 1 and errors[0].endswith(f'Clinician: {said}'), errors


def test_a_class_may_name_no_archetype_but_never_two(tmp_path, capsys):
    """Change 055: modelling in colour is an aid, not a requirement. A class that names no archetype passes every check;
    one that names two is refused, in words that say so."""
    grouping = ROOT / 'tests' / 'kit' / 'grouping.ttl'
    text = grouping.read_text()
    member = ':Clinician a owl:Class ; arc:archetype arc:Role ;'
    assert text.count(member) == 1
    plain = tmp_path / 'plain.ttl'
    plain.write_text(text.replace(member, ':Clinician a owl:Class ;'))
    assert main(['validate', str(plain)]) == 0
    assert 'archetypes   passed' in capsys.readouterr().out
    two = tmp_path / 'two.ttl'
    two.write_text(text.replace(member, ':Clinician a owl:Class ; arc:archetype arc:Role, arc:Party ;'))
    assert main(['validate', str(two)]) == 1
    out = capsys.readouterr().out
    assert 'Clinician: A class names at most one archetype' in out and 'archetypes   failed' in out


# B-06: the builder and the review queue in the page.

@pytest.mark.skipif(shutil.which('node') is None, reason='needs Node with Playwright')
def test_the_page_reviews_proposals_and_adds_a_thing_by_archetype(tmp_path):
    import threading
    from test_page import HERE, node_playwright
    from prontoview.server import make_server
    if node_playwright() is None:
        pytest.skip('needs Node with Playwright')
    path = tmp_path / 'pantry.ttl'
    path.write_text(DRAFT)
    session = Session({'pantry': path}, tmp_path / 'cache', edit=True)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/builder.cjs'), url, os.environ.get('PRONTOVIEW_BUILDER_SHOT', '')],
                             capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['heading'] == '2 proposals to review'
    assert [p['colour'] for p in seen['proposals']] == ['yellow', 'pink']
    assert 'handbook.pdf, page 4' in seen['proposals'][0]['text'] and 'confidence low' in seen['proposals'][0]['text']
    assert seen['accepted'].startswith('Saved') and seen['rejected'].startswith('Saved')
    assert seen['shiftArchetype'].startswith('Archetype: moment-interval (pink).')
    assert any('org:Membership' in o for o in seen['offered'])
    assert 'Coad' in seen['credit']
    assert seen['added'].startswith('Saved') and seen['volunteerArchetype'].startswith('Archetype: role (yellow).')
    text = path.read_text()
    assert 'KeyHolder' not in text and 'closeMatch' in text and 'RoleUsual' in text
    assert seen['errors'] == []


def pack_problems(pack_text: str, version: str, skills_dir: Path) -> list[str]:
    """The skills pack names this release's version and only skills that are here (change 034)."""
    import yaml
    pack = yaml.safe_load(pack_text)
    found = []
    if pack.get('version') != version:
        found.append(f"skills/pack.yaml is version {pack.get('version')}, not {version}")
    for name in pack.get('skills', []):
        if not (skills_dir / name / 'SKILL.md').is_file():
            found.append(f'skills/pack.yaml lists {name}, which is not in skills/')
    return found


def test_the_skills_pack_carries_this_release_and_its_skills():
    from prontoview import __version__
    text = (ROOT / 'skills/pack.yaml').read_text()
    assert pack_problems(text, __version__, ROOT / 'skills') == []
    assert pack_problems(text.replace(__version__, '0.0.1'), __version__, ROOT / 'skills')
    assert pack_problems(text + '  - no-such-skill\n', __version__, ROOT / 'skills')


def test_every_class_is_asked_for_a_place_in_the_taxonomy(tmp_path, capsys):
    """Change 049: the kit warns of a class with no place in the taxonomy (no arc:inGroup and no superclass of the
    ontology's own), and only for an ontology built on the archetypes. A warning never fails the check."""
    said = 'A class should name the concept it falls into with arc:inGroup, or specialise a class that does, so the ontology has a taxonomy'
    files = [str(KIT / n) for n in ('example-ontology.ttl', 'example-shapes.ttl', 'example-data.ttl')]
    assert main(['validate', *files]) == 0
    assert said not in capsys.readouterr().out   # the kit's example places every class
    # The planted defect: the loan loses its concept and is named; its line, still placed, is not.
    bad = tmp_path / 'example-ontology.ttl'
    bad.write_text((KIT / 'example-ontology.ttl').read_text().replace('arc:MomentInterval ; arc:inGroup :Lending ; rdfs:subClassOf', 'arc:MomentInterval ; rdfs:subClassOf'))
    assert main(['validate', str(bad), *files[1:]]) == 0
    out = capsys.readouterr().out
    assert f'Loan: {said}' in out and f'LoanLine: {said}' not in out and 'header       passed' in out
    # A subclass of a placed class shares its place.
    sub = tmp_path / 'sub.ttl'
    sub.write_text((KIT / 'example-ontology.ttl').read_text() + '\n:PowerToolCopy a owl:Class ; arc:archetype arc:Thing ; rdfs:subClassOf :ToolCopy ;\n'
                   '  rdfs:label "Power tool copy" ; skos:definition "A copy of a tool that runs on power." .\n')
    main(['validate', str(sub)])
    assert f'PowerToolCopy: {said}' not in capsys.readouterr().out
    # An ontology not built on the archetypes is not asked.
    plain = tmp_path / 'plain.ttl'
    plain.write_text('@prefix : <https://example.org/plain#> .\n@prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
                     '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n@prefix dcterms: <http://purl.org/dc/terms/> .\n'
                     '<https://example.org/plain#> a owl:Ontology ; rdfs:label "Plain" ; owl:versionInfo "1.0.0" ;\n'
                     '  dcterms:license <https://creativecommons.org/licenses/by/4.0/> .\n'
                     ':Thing a owl:Class ; rdfs:label "Thing" ; rdfs:comment "A thing." .\n')
    assert main(['validate', str(plain)]) == 0
    assert said not in capsys.readouterr().out


def test_the_skills_worked_example_has_a_taxonomy_and_passes_its_own_tests(tmp_path, capsys):
    """Change 049: the build-an-ontology skill's worked example carries a concept scheme and places every thing in it,
    passes the kit's checks with no taxonomy warning, and meets every pattern the skill's tests.yaml requires."""
    import re
    import yaml
    skill = ROOT / 'skills' / 'build-an-ontology'
    example = (skill / 'references' / 'worked-example.md').read_text()
    tests = yaml.safe_load((skill / 'tests.yaml').read_text())
    for rule in tests['require']:
        assert re.search(rule['pattern'], example), rule['id']
    for rule in tests['refuse']:
        assert not re.search(rule['pattern'], example), rule['id']
    paths = []
    for name in ('ontology.ttl', 'shapes.ttl', 'examples.ttl'):
        paths.append(tmp_path / name)
        paths[-1].write_text(re.search(r'\*\*' + re.escape(name) + r'\*\*\s+```turtle\n(.*?)```', example, re.S).group(1))
    assert main(['validate', *map(str, paths)]) == 0
    assert 'so the ontology has a taxonomy' not in capsys.readouterr().out
    # The planted defect: without its taxonomy the example fails the skill's own test.
    assert not re.search(next(r['pattern'] for r in tests['require'] if r['id'] == 'taxonomy'), example.replace('arc:inGroup', 'arc:note'))


OUTLINE = """Clinic
  People
    Clinician
    Patient
  Appointments
    Appointment
    Appointment line
  Equipment
    Scanner
      MRI scanner
      CT scanner
  Room type
"""


def test_a_hierarchy_is_read_and_each_entry_proposed_as_a_concept_or_a_class_of_an_archetype(tmp_path, capsys):
    """Change 049, O-13: an outline a team already has is read; each entry is proposed as a concept or a class of an
    archetype, with the kit's questions to ask in order, and a draft is written with every entry proposed for review."""
    told = builder.classify_hierarchy(OUTLINE, 'https://example.org/clinic#', 'Clinic')
    by = {n['label']: n for n in told['nodes']}
    assert told['source'] == 'outline' and told['entries'] == 12
    assert {k: by[k]['proposal']['kind'] for k in ('Clinic', 'People', 'Equipment', 'Room type')} == dict.fromkeys(('Clinic', 'People', 'Equipment', 'Room type'), 'concept')
    arche = lambda k: by[k]['proposal']['archetype'].rsplit('#', 1)[-1]  # noqa: E731
    assert (arche('Clinician'), arche('Appointment'), arche('Appointment line'), arche('Scanner')) == ('Role', 'MomentInterval', 'MomentIntervalDetail', 'Thing')
    assert by['Scanner']['proposal']['kind'] == 'class' and by['MRI scanner']['parent'] == 'Scanner'
    assert by['MRI scanner']['path'] == ['Clinic', 'Equipment', 'Scanner']
    asked = [q['id'] for q in by['Patient']['questions']]
    assert asked[:2] == ['link', 'records'] and asked[2:7] == ['moment-interval', 'moment-interval-detail', 'role', 'description', 'party-place-thing']
    assert by['Patient']['questions'][1]['ask'].startswith("Do the team's records hold Patient one by one")
    # The draft: concepts in a scheme, classes with archetypes and usual rules, links as the hierarchy gives them, all proposed.
    store = ox.Store()
    store.load(told['draft'].encode(), ox.RdfFormat.TURTLE)
    has = lambda s, p, o: bool(list(store.quads_for_pattern(ox.NamedNode('https://example.org/clinic#' + s), ox.NamedNode(p), ox.NamedNode(o), None)))  # noqa: E731
    C, A = 'https://example.org/clinic#', 'https://dromologue.ai/ns/archetypes#'
    assert has('People', builder.SKOS + 'broader', C + 'Clinic') and has('Clinician', A + 'inGroup', C + 'People')
    assert has('MriScanner', builder.RDFS + 'subClassOf', C + 'Scanner') and has('Clinician', A + 'archetype', A + 'Role')
    assert len(builder.proposals(store)) == 12
    # The kit's checks read the draft: only review marks and the person's decisions stand between it and a finished file.
    path = tmp_path / 'draft.ttl'
    path.write_text(told['draft'])
    report = builder.validate([path])
    assert report['summary']['syntax'] == 'passed' and report['summary']['terms'] == 'passed'
    # From the command line, with the draft written.
    outline = tmp_path / 'outline.txt'
    outline.write_text(OUTLINE)
    assert main(['classify', str(outline), '--namespace', 'https://example.org/clinic#', '--title', 'Clinic', '--out', str(tmp_path / 'out.ttl')]) == 0
    out = capsys.readouterr().out
    assert '    Clinician: proposed a class, Role (low)' in out and (tmp_path / 'out.ttl').read_text() == told['draft']


def test_a_hierarchy_in_turtle_keeps_the_kinds_it_declares_and_text_stays_text(tmp_path):
    """A hierarchy given as Turtle keeps each term's declared kind, and a label that looks like Turtle or markup is
    written into the draft as a literal, never as statements. A planted empty hierarchy is refused."""
    turtle = """@prefix ex: <https://example.org/kinds#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> .
    @prefix owl: <http://www.w3.org/2002/07/owl#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    ex:Vehicles a skos:Concept ; skos:prefLabel "Vehicles" .
    ex:Lorry a owl:Class ; rdfs:label "Lorry\\" . ex:x a ex:y ; <b>" ; ex:in ex:Vehicles .
    ex:Van a skos:Concept ; skos:broader ex:Vehicles ; skos:prefLabel "Van" .
    ex:Lorry rdfs:subClassOf ex:Vehicles ."""
    told = builder.classify_hierarchy(turtle, 'https://example.org/draft#')
    by = {n['label']: n for n in told['nodes']}
    assert told['source'] == 'rdf'
    assert by['Van']['proposal'] == {'kind': 'concept', 'archetype': None, 'confidence': 'high', 'why': 'the hierarchy already declares it a concept'}
    lorry = next(n for n in told['nodes'] if n['label'].startswith('Lorry'))
    assert lorry['proposal']['kind'] == 'class' and lorry['parent'] == 'Vehicles'
    store = ox.Store()
    store.load(told['draft'].encode(), ox.RdfFormat.TURTLE)
    assert not list(store.quads_for_pattern(ox.NamedNode('https://example.org/kinds#x'), None, None, None))
    labels = {q.object.value for q in store.quads_for_pattern(None, ox.NamedNode(builder.RDFS + 'label'), None, None)}
    assert lorry['label'] in labels
    with pytest.raises(ValueError, match='no hierarchy'):
        builder.classify_hierarchy('\n   \n')


def test_a_harness_classifies_a_hierarchy_into_a_draft_it_then_reviews(tmp_path):
    """The MCP tool classify_hierarchy writes the draft into the workspace and opens it, so review_list lists every
    proposal; without a workspace it refuses to write and says why."""
    from prontoview import mcp_server
    session = Session({}, tmp_path / 'cache', workspace=tmp_path / 'work', edit=True)
    tools = mcp_server.Tools(session)
    run = lambda name, args: tools.table[name][3](args)  # noqa: E731
    told = run('classify_hierarchy', {'hierarchy': OUTLINE, 'namespace': 'https://example.org/clinic#', 'name': 'clinic'})
    assert told['opened'] == ['clinic'] and (tmp_path / 'work' / 'clinic.ttl').exists()
    assert len(run('review_list', {'source': 'clinic'})['proposals']) == 12
    with pytest.raises(Exception, match='already in the workspace'):
        run('classify_hierarchy', {'hierarchy': OUTLINE, 'name': 'clinic'})
    bare = mcp_server.Tools(Session({}, tmp_path / 'cache2'))
    assert 'draft' in bare.table['classify_hierarchy'][3]({'hierarchy': OUTLINE})
    with pytest.raises(Exception, match='workspace'):
        bare.table['classify_hierarchy'][3]({'hierarchy': OUTLINE, 'name': 'clinic'})


def test_a_link_in_a_hierarchy_is_proposed_as_a_link_from_its_class():
    """Change 051, O-15: an entry that reads as a link, such as "booked by", is proposed as a link from the class above
    it, never as a concept or a class, and is asked where it starts and where it leads; the class it starts from is a
    class because links start from it. A declared property keeps its kind and sits with the class its domain names. The
    planted defect, a one-word entry, is not taken for a link."""
    told = builder.classify_hierarchy("""Clinic
  Appointment
    booked by
    has room
  Booking
""", 'https://example.org/clinic#', 'Clinic')
    by = {n['label']: n for n in told['nodes']}
    assert by['booked by']['proposal']['kind'] == 'link' and by['has room']['proposal']['kind'] == 'link'
    assert by['booked by']['proposal']['archetype'] is None
    assert by['Appointment']['proposal']['kind'] == 'class' and 'links start from it' in by['Appointment']['proposal']['why']
    assert by['Booking']['proposal']['kind'] == 'class'
    assert {'link', 'from', 'to', 'how-many'} <= {q['id'] for q in by['booked by']['questions']}
    store = ox.Store()
    store.load(told['draft'].encode(), ox.RdfFormat.TURTLE)
    C = 'https://example.org/clinic#'
    types = {q.object.value for q in store.quads_for_pattern(ox.NamedNode(C + 'BookedBy'), ox.NamedNode(builder.RDF_TYPE), None, None)}
    assert types == {'http://www.w3.org/2002/07/owl#ObjectProperty'}
    assert [q.object.value for q in store.quads_for_pattern(ox.NamedNode(C + 'BookedBy'), ox.NamedNode(builder.RDFS + 'domain'), None, None)] == [C + 'Appointment']
    declared = builder.classify_hierarchy("""@prefix ex: <https://example.org/k#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .
    @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
    ex:Shift a owl:Class ; rdfs:label "Shift" . ex:atVenue a owl:ObjectProperty ; rdfs:label "venue" ; rdfs:domain ex:Shift .""")
    venue = next(n for n in declared['nodes'] if n['label'] == 'venue')
    assert venue['proposal']['kind'] == 'link' and venue['proposal']['confidence'] == 'high' and venue['parent'] == 'Shift'
