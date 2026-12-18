"""Change 034: ProntoView takes Skill-O from its pinned reference validator and is the door other repositories use."""
import json
from pathlib import Path
import tomllib

import pytest

from prontoview import cli, skillo

ROOT = Path(__file__).resolve().parents[1]
GOOD = {'SKILL.md': '---\nname: rota\ndescription: "Keep a rota. Use when asked who is on a shift."\nmetadata:\n'
                    '  ontology: "https://example.org/rota"\n  ontology-version: "1.0.0"\n  skill-o: "1.0"\n---\n\n'
                    'Write records with the terms in [the ontology](ontology/ontology.ttl).\n',
        'ontology/ontology.ttl': '@prefix owl: <http://www.w3.org/2002/07/owl#> .\n@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'
                                 '<https://example.org/rota> a owl:Ontology ; owl:versionInfo "1.0.0" .\n'
                                 '<https://example.org/rota#Shift> a owl:Class ; rdfs:label "Shift" ; rdfs:comment "A period of work." .\n'}


def test_skill_o_is_pinned_by_version_in_the_validate_extra():
    extras = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']['optional-dependencies']
    assert 'skill-o==1.2.0' in extras['validate'] and 'skill-o==1.2.0' in extras['dev']
    assert skillo.version() == '1.2.0'


def test_a_skill_that_meets_skill_o_has_no_errors_and_a_planted_fault_is_refused():
    assert skillo.errors(skillo.check_files({'rota': GOOD})) == []
    planted = dict(GOOD, **{'SKILL.md': GOOD['SKILL.md'].replace('  ontology-version: "1.0.0"\n', '')})
    found = skillo.errors(skillo.check_files({'rota': planted}))
    assert found and 'ontology-version' in found[0] and skillo.SPECIFICATION in found[0]


def test_the_command_checks_folders_and_exits_non_zero_on_an_error(tmp_path, capsys):
    for name, text in GOOD.items():
        (tmp_path / 'rota' / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / 'rota' / name).write_text(text)
    assert cli.main(['skill-o', str(tmp_path), '--json']) == 0
    assert json.loads(capsys.readouterr().out)['errors'] == 0
    skill = tmp_path / 'rota/SKILL.md'
    skill.write_text(skill.read_text().replace('  ontology-version: "1.0.0"\n', ''))
    assert cli.main(['skill-o', str(tmp_path)]) == 1


def test_the_skills_prontoview_ships_meet_skill_o():
    assert skillo.check_folders([ROOT / 'skills'])['errors'] == 0


# Change 057: a skill packaged as the build-an-ontology skill's step 14 says is checked by Skill-O 1.2 as the kit checks
# it, with RDFS inference and with the ontology beside the records.
PACKAGED_ONTOLOGY = """@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix : <https://example.org/rota#> .
<https://example.org/rota> a owl:Ontology ; owl:versionInfo "1.0.0" ;
  sh:entailment <http://www.w3.org/ns/entailment/RDFS> .
:Shift a owl:Class ; rdfs:label "Shift" ; rdfs:comment "A period of work." .
:Status a skos:ConceptScheme ; rdfs:label "Shift status" ; rdfs:comment "Whether a shift is covered." .
:covered a skos:Concept ; skos:prefLabel "Covered" ; skos:inScheme :Status .
:worker a owl:ObjectProperty ; rdfs:label "worker" ; rdfs:comment "Who works the shift." ; rdfs:domain :Shift .
:status a owl:ObjectProperty ; rdfs:label "status" ; rdfs:comment "Whether the shift is covered." ; rdfs:domain :Shift .
:ShiftShape a sh:NodeShape ; sh:targetClass :Shift ;
  sh:property [ sh:path :worker ; sh:maxCount 1 ; sh:message "A shift has at most one worker." ] ;
  sh:property [ sh:path :status ; sh:node [ sh:property [ sh:path skos:inScheme ; sh:hasValue :Status ] ] ;
                sh:message "A shift's status is one of the shift statuses." ] .
"""
PACKAGED = dict(GOOD, **{
    'SKILL.md': GOOD['SKILL.md'].replace('skill-o: "1.0"', 'skill-o: "1.2"'),
    'ontology/ontology.ttl': PACKAGED_ONTOLOGY,
    # Typed only by rdfs:domain, with a status whose scheme only the ontology states.
    'ontology/examples/valid/records.ttl': '@prefix : <https://example.org/rota#> .\n'
                                           '<https://example.org/s1> :worker <https://example.org/ann> ; :status :covered .\n',
    'ontology/examples/invalid/two-workers.ttl': '@prefix : <https://example.org/rota#> .\n@prefix so: <https://skill-ontology.ai/ns#> .\n'
                                                 '<https://example.org/s2> :worker <https://example.org/ann> , <https://example.org/bo> .\n'
                                                 '<https://example.org/s2> so:breaks :ShiftShape .\n'})


def test_a_skill_packaged_as_the_build_skill_says_meets_skill_o_and_its_planted_fault_is_caught():
    """spec 009 O-17. The packaged skill passes; without sh:entailment the fault on a record typed only by rdfs:domain
    is missed, so the invalid example is reported as conforming; and the build skill tells an agent both things."""
    assert skillo.errors(skillo.check_files({'rota': PACKAGED})) == []
    planted = dict(PACKAGED, **{'ontology/ontology.ttl': PACKAGED_ONTOLOGY.replace(
        ' ;\n  sh:entailment <http://www.w3.org/ns/entailment/RDFS> .', ' .')})
    assert any('invalid example conforms' in e for e in skillo.errors(skillo.check_files({'rota': planted})))
    step = (ROOT / 'skills/build-an-ontology/SKILL.md').read_text()
    assert 'version 1.2' in step and '`skill-o` to `"1.2"`' in step
    assert 'sh:entailment <http://www.w3.org/ns/entailment/RDFS>' in step
