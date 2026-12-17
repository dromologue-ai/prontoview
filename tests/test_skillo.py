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
    assert 'skill-o==1.1.0' in extras['validate'] and 'skill-o==1.1.0' in extras['dev']
    assert skillo.version() == '1.1.0'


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
