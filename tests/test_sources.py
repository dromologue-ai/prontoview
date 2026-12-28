"""What a source is and how it is first shown (spec 002 S-01 to S-05): ontology or vocabulary, read from the source or
said by the host; the table of terms; new files made in a workspace; and the link back to the host's site."""
from pathlib import Path

import pytest

from prontoview import editing, views
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session

from test_editing import TEXT

SKOS = 'http://www.w3.org/2004/02/skos/core#'
VOCABULARY = f"""@prefix skos: <{SKOS}> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix : <https://example.org/kit#> .
<https://example.org/kit> a skos:ConceptScheme ; dcterms:title "Kit terms"@en ; dcterms:description "Words the kit uses."@en .
:retention a skos:Concept ; skos:prefLabel "Retention"@en ; skos:definition "How long records are kept."@en ;
    skos:altLabel "Keeping period"@en, "Hold time"@en ; skos:inScheme <https://example.org/kit> .
:archive a skos:Concept ; skos:prefLabel "Archive"@en ; skos:broader :retention ; skos:inScheme <https://example.org/kit> .
"""


@pytest.fixture
def files(tmp_path):
    onto, kit = tmp_path / 'onto.ttl', tmp_path / 'kit.ttl'
    onto.write_text(TEXT)
    kit.write_text(VOCABULARY)
    return onto, kit


def test_a_source_says_whether_it_is_an_ontology_or_a_vocabulary(files, tmp_path):
    onto, kit = files
    session = Session({'onto': onto, 'kit': kit}, tmp_path / 'cache')
    shown = {s['name']: s for s in session.describe()['sources']}
    assert shown['onto']['kind'] == 'ontology' and shown['onto']['title'] == 'onto'
    assert shown['kit']['kind'] == 'vocabulary' and shown['kit']['title'] == 'Kit terms'
    assert shown['kit']['description'] == 'Words the kit uses.' and shown['kit']['header'] == 'https://example.org/kit'
    # The host's word wins over what the source says, and only the two known kinds are taken.
    told = Session({'onto': onto, 'kit': kit}, tmp_path / 'cache',
                   about={'onto': {'title': 'Calderbank, a fictional example', 'kind': 'vocabulary'}, 'kit': {'kind': 'picture'}})
    shown = {s['name']: s for s in told.describe()['sources']}
    assert shown['onto']['title'] == 'Calderbank, a fictional example' and shown['onto']['kind'] == 'vocabulary'
    assert shown['kit']['kind'] == 'vocabulary'


def test_the_table_lists_terms_in_order_with_definitions_and_synonyms(files, tmp_path):
    session = Session({'kit': files[1]}, tmp_path / 'cache')
    table = session.answer('search', {'table': '1'})
    assert [r['label'] for r in table['rows']] == ['Archive', 'Retention'] and table['total'] == 2
    assert table['rows'][1]['definition'] == 'How long records are kept.'
    assert sorted(table['rows'][1]['synonyms']) == ['Hold time', 'Keeping period']
    assert [r['label'] for r in session.answer('search', {'table': '1', 'q': 'keeping'})['rows']] == ['Retention']
    assert session.answer('search', {'table': '1', 'offset': '1', 'limit': '1'})['rows'][0]['label'] == 'Retention'
    # Without table, search is the type-ahead it always was; synonyms and definitions are searched in their own columns
    # (before change 012 the index put each term's definition where its synonyms belonged, so no synonym was found).
    assert 'rows' not in session.answer('search', {'q': 'archive'})
    assert [r['label'] for r in session.answer('search', {'q': 'hold time'})['results']] == ['Retention']
    assert [r['label'] for r in session.answer('search', {'q': 'records kept'})['results']] == ['Retention']


def test_a_host_is_answered_with_the_table_and_its_own_words_and_a_link_home(files, tmp_path):
    viewer = ReadOnlyViewer({'kit': files[1]}, tmp_path / 'cache', about={'kit': {'description': 'Shown by the host.'}},
                            home_label='Back to Pronto')
    status, session = viewer.answer('api/session', {})
    assert status == 200 and session['home'] == {'href': '../', 'label': 'Back to Pronto'}
    assert session['sources'][0]['description'] == 'Shown by the host.' and session['read_only']
    status, table = viewer.answer('api/search', {'table': '1'})
    assert status == 200 and table['total'] == 2
    assert ReadOnlyViewer({'kit': files[1]}, tmp_path / 'cache', home=None).answer('api/session', {})[1]['home'] is None


def test_new_files_are_made_only_in_a_workspace_and_never_over_another(tmp_path):
    work = tmp_path / 'work'
    session = Session({}, tmp_path / 'cache', edit=True, workspace=work)
    made = session.create('terms', 'vocabulary', 'My terms', 'https://example.org/terms#', 'A start.')
    assert made['source'] == 'terms' and (work / 'terms.ttl').is_file()
    shown = session.describe()['sources'][0]
    assert shown['kind'] == 'vocabulary' and shown['title'] == 'My terms' and shown['file_editable']
    for name, kind, title, namespace, words in (('terms', 'vocabulary', 'Again', 'https://example.org/t#', 'already exists'),
                                               ('../out', 'ontology', 'X', 'https://example.org/x#', 'letters, digits'),
                                               ('x', 'picture', 'X', 'https://example.org/x#', 'ontology, taxonomy, vocabulary or graph'),
                                               ('x', 'ontology', '', 'https://example.org/x#', 'title'),
                                               ('x', 'ontology', 'X', 'not an iri', 'full IRI'),
                                               ('x', 'ontology', 'X', 'https://example.org/x', 'ending in # or /')):
        with pytest.raises(editing.EditError, match=words):
            session.create(name, kind, title, namespace)
    assert sorted(p.name for p in work.iterdir()) == ['terms.ttl'] and not (tmp_path / 'out.ttl').exists()
    with pytest.raises(editing.EditError, match='--workspace'):
        Session({'kit': work / 'terms.ttl'}, tmp_path / 'cache', edit=True).create('y', 'ontology', 'Y', 'https://example.org/y#')
    # A read-only session has no workspace, even when given one.
    assert Session({}, tmp_path / 'cache', read_only=True, edit=True, workspace=tmp_path / 'other').describe()['workspace'] is False
    # Reopening the workspace opens the files already in it.
    assert [s['name'] for s in Session({}, tmp_path / 'cache', edit=True, workspace=work).describe()['sources']] == ['terms']


def test_a_vocabulary_arranged_from_broad_to_narrow_is_a_taxonomy(tmp_path):
    # Change 016: two or more broader links covering at least half the concepts make a taxonomy; the kit, with one, stays a vocabulary.
    tree = tmp_path / 'tree.ttl'
    tree.write_text(VOCABULARY + ':tape a skos:Concept ; skos:prefLabel "Tape"@en ; skos:broader :archive .\n')
    (tmp_path / 'kit.ttl').write_text(VOCABULARY)
    session = Session({'kit': tmp_path / 'kit.ttl', 'tree': tree}, tmp_path / 'cache')
    kinds = {s['name']: s['kind'] for s in session.describe()['sources']}
    assert kinds == {'kit': 'vocabulary', 'tree': 'taxonomy'}
    made = Session({}, tmp_path / 'cache', edit=True, workspace=tmp_path / 'work').create('kinds', 'taxonomy', 'Kinds', 'https://example.org/kinds#')
    assert 'skos:ConceptScheme' in Path(made['path']).read_text()
