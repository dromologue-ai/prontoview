"""A reference that also allows a placeholder, and a source rebuilt by its owner (spec 008 I-10 and I-11, change 038).

The fixture states a reference as the shapes of many exported records do: a value is either an item of one of several
classes, or the word "unknown" until it is known. The data is an export its owner rebuilds after a change, a little later
than the change is applied, so the view must read the file again when it changes and not only when ProntoView wrote it."""
from __future__ import annotations

import os
from pathlib import Path
import time

import pytest

from prontoview import editing, items
from prontoview.server import Session

T, D = 'https://example.org/org#', 'https://example.org/data/'
ONTOLOGY = '''@prefix : <https://example.org/org#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
<https://example.org/org> a owl:Ontology ; rdfs:label "Organisation" .
:Person a owl:Class ; rdfs:label "Person" .
:Team a owl:Class ; rdfs:label "Team" .
:CostCentre a owl:Class ; rdfs:label "Cost centre" .
:Owner a sh:NodeShape ; sh:or ( [ sh:class :Person ] [ sh:class :Team ] ) .
:CostCentreShape a sh:NodeShape ; sh:targetClass :CostCentre ; sh:property :CostCentreShape-owner, :CostCentreShape-name .
:CostCentreShape-name sh:path :name ; sh:name "Name" ; sh:order 1 ; sh:datatype xsd:string ; sh:minCount 1 ; sh:maxCount 1 .
:CostCentreShape-owner sh:path :owner ; sh:name "Owner" ; sh:order 2 ; sh:minCount 1 ; sh:maxCount 1 ;
  sh:or ( [ sh:node :Owner ] [ sh:hasValue "unknown" ] ) .
'''
DATA = '''@prefix : <https://example.org/org#> .
@prefix d: <https://example.org/data/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
d:ada a :Person ; rdfs:label "Ada" .
d:platform a :Team ; rdfs:label "Platform" .
d:fred a :CostCentre ; rdfs:label "Fred" .
d:change-portfolio a :CostCentre ; rdfs:label "Change portfolio" ; :name "Change portfolio" ; :owner "unknown" .
'''
ITEM, OWNER = D + 'change-portfolio', T + 'owner'


@pytest.fixture
def org(tmp_path):
    (tmp_path / 'org.ttl').write_text(ONTOLOGY)
    (tmp_path / 'records.ttl').write_text(DATA)
    return tmp_path


def session(org, **more):
    return Session({'org': org / 'org.ttl', 'records': org / 'records.ttl'}, org / 'cache', about={'records': {'ontology': 'org'}}, **more)


def owner_field(form):
    return next(f for f in form['fields'] if f['path'] == OWNER)


def test_a_reference_that_allows_a_placeholder_is_a_reference(org):
    field = owner_field(session(org, edit=True).item_form('records', ITEM))
    assert field['kind'] == 'link'
    assert [c['label'] for c in field['classes']] == ['Person', 'Team']
    assert [p['key'] for p in field['placeholders']] == ['unknown']
    assert field['values'] == [{'key': 'unknown', 'label': 'unknown'}]


def test_an_item_of_either_class_or_the_placeholder_is_accepted_and_anything_else_is_blocked(org):
    s = session(org, edit=True)
    for value in (D + 'ada', D + 'platform'):
        out = s.item_change('records', ITEM, s.revision_of('records'), {OWNER: [value]}, check_only=True)
        assert out['outcome'] == 'checked', value
    # An item of another class breaks the rule, and a word that is not the placeholder is not an address: neither is sent.
    with pytest.raises(items.Blocked):
        s.item_change('records', ITEM, s.revision_of('records'), {OWNER: [D + 'fred']}, check_only=True)
    with pytest.raises(editing.EditError, match='not a web address'):
        s.item_change('records', ITEM, s.revision_of('records'), {OWNER: ['nobody']}, check_only=True)
    done = s.item_change('records', ITEM, s.revision_of('records'), {OWNER: [D + 'ada']}, note='Ada owns it')
    assert done['outcome'] == 'applied'
    assert owner_field(s.item_form('records', ITEM))['values'] == [{'key': D + 'ada', 'label': 'Ada'}]
    # The placeholder goes back as the word itself, not as an address.
    s.item_change('records', ITEM, s.revision_of('records'), {OWNER: ['unknown']})
    assert ':owner "unknown"' in (org / 'records.ttl').read_text()


def test_a_field_whose_choices_are_not_all_references_is_read_as_before(org):
    text = ONTOLOGY.replace('[ sh:hasValue "unknown" ]', '[ sh:datatype <http://www.w3.org/2001/XMLSchema#date> ]')
    (org / 'org.ttl').write_text(text)
    field = owner_field(session(org, edit=True).item_form('records', ITEM))
    assert field['kind'] == 'text' and field['classes'] is None and field['placeholders'] is None


def rebuild(path: Path, text: str):
    """Write the file as an owner's export does, and move its time on so even a coarse clock sees the change."""
    path.write_text(text)
    later = time.time() + 5
    os.utime(path, (later, later))


def test_a_source_whose_files_changed_is_read_again_at_the_next_request(org, monkeypatch):
    monkeypatch.setattr('prontoview.server.REFRESH_SECONDS', 0)
    s = session(org)
    assert owner_field_value(s) == 'unknown'
    rebuild(org / 'records.ttl', DATA.replace(':owner "unknown"', ':owner d:platform'))
    assert owner_field_value(s) == D + 'platform'
    assert any(st['iri'] == D + 'platform' for st in s.answer('term', {'source': 'records', 'iri': ITEM})['statements'] if 'iri' in st)
    # A rebuild of the ontology reaches the data mapped onto it.
    rebuild(org / 'org.ttl', ONTOLOGY.replace('"Cost centre"', '"Budget holder"'))
    assert s.answer('term', {'source': 'records', 'iri': T + 'CostCentre'})['label'] == 'Budget holder'


def test_a_file_caught_half_written_keeps_the_last_good_reading(org, monkeypatch):
    monkeypatch.setattr('prontoview.server.REFRESH_SECONDS', 0)
    s = session(org)
    rebuild(org / 'records.ttl', DATA[:len(DATA) // 2] + ' d:broken :owner')
    assert owner_field_value(s) == 'unknown'
    rebuild(org / 'records.ttl', DATA.replace(':owner "unknown"', ':owner d:ada'))
    assert owner_field_value(s) == D + 'ada'


def test_an_unchanged_source_is_not_read_again(org, monkeypatch):
    monkeypatch.setattr('prontoview.server.REFRESH_SECONDS', 0)
    s = session(org)
    first = s.index('records')
    s.answer('overview', {'source': 'records'})
    assert s.index('records') is first


def owner_field_value(s):
    found = [q for q in s.index('records').store.quads_for_pattern(None, None, None, None)
             if q.subject.value == ITEM and q.predicate.value == OWNER]
    return found[0].object.value


def test_the_revision_follows_the_file(org, monkeypatch):
    monkeypatch.setattr('prontoview.server.REFRESH_SECONDS', 0)
    s = session(org, edit=True)
    rebuild(org / 'records.ttl', DATA.replace(':owner "unknown"', ':owner d:ada'))
    form = s.item_form('records', ITEM)
    assert form['revision'] == editing.revision(org / 'records.ttl')
    assert owner_field(form)['values'] == [{'key': D + 'ada', 'label': 'Ada'}]
