"""A change written into the owner's own text (spec 014 G-05, change 083): only the statements that changed move, and
the result always says exactly what the working copy says."""
import difflib
from pathlib import Path
import random

import pyoxigraph as ox
import pytest

from prontoview import editing, patch

ROOT = Path(__file__).resolve().parents[1]
RDFS, OWL = 'http://www.w3.org/2000/01/rdf-schema#', 'http://www.w3.org/2002/07/owl#'
EX = 'https://example.org/onto#'
TEXT = '''# The harbour ontology. Keep this line.
@prefix ex: <https://example.org/onto#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .

<> a owl:Ontology .          # the header names the file itself

ex:Vessel a owl:Class ;      # anything that floats; and carries
  rdfs:label "Vessel"@en , "Schiff"@de ;
  rdfs:comment """A "ship", or a boat.
It has a # in its text; and a full stop.""" .

ex:Tanker a owl:Class ;
  rdfs:subClassOf ex:Vessel , [ a owl:Restriction ; owl:onProperty ex:holds ; owl:someValuesFrom ex:Oil ] ;
  rdfs:label "Tanker"@en ;
.
ex:draught ex:metres 4.5 , 12 ; ex:known true .
[] ex:lists ( ex:Vessel ex:Tanker ) .
'''


def nn(name, space=EX):
    return ox.NamedNode(space + name)


def edited(tmp_path, text, add=(), remove=(), name='harbour.ttl'):
    path = tmp_path / name
    path.write_bytes(text.encode())
    file = editing.EditableFile(path, tmp_path / 'history')
    file.apply(file.revision(), [editing.as_json(t) for t in add], [editing.as_json(t) for t in remove])
    return patch.between(text.encode(), path), path


def lines(before, after):
    told = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=0, lineterm=''))[2:]
    return [x for x in told if x[0] == '-'], [x for x in told if x[0] == '+']


def test_only_the_changed_lines_differ_and_comments_stay(tmp_path):
    told, path = edited(tmp_path, TEXT, add=[
        ox.Triple(nn('Vessel'), nn('comment', RDFS), ox.Literal('Seen "afloat"', language='en')),
        ox.Triple(nn('Barge'), ox.NamedNode(editing.RDF_TYPE), nn('Class', OWL)),
        ox.Triple(nn('Barge'), nn('subClassOf', RDFS), nn('Vessel')),
    ], remove=[ox.Triple(nn('Vessel'), nn('label', RDFS), ox.Literal('Schiff', language='de'))])
    text = told['text'].decode()
    assert not told['whole']
    gone, new = lines(TEXT, text)
    assert ' ;\n  rdfs:comment "Seen \\"afloat\\""@en .' in text
    assert text.startswith('# The harbour ontology. Keep this line.') and '# the header names the file itself' in text
    assert '# anything that floats; and carries' in text and 'ex:Barge a owl:Class ;\n    rdfs:subClassOf ex:Vessel .' in text
    assert len(gone) == 2 and len(new) <= 6, (gone, new)
    # Planted: the file written afresh, which a proposal must never send, loses the comments and moves the lines.
    assert b'# The harbour' not in ox.serialize((q.triple for q in editing.read_bytes(path.read_bytes(), path)[0]), format=ox.RdfFormat.TURTLE)


def test_the_file_named_by_itself_stays_relative_and_no_local_folder_is_named(tmp_path):
    here = (tmp_path / 'harbour.ttl').resolve().as_uri()
    told, path = edited(tmp_path, TEXT, add=[
        ox.Triple(ox.NamedNode(here), nn('comment', RDFS), ox.Literal('Ports and ships')),
        ox.Triple(ox.NamedNode(here + '#part'), nn('seeAlso', RDFS), ox.NamedNode(here))])
    text = told['text'].decode()
    plain = ox.serialize((q.triple for q in editing.read_bytes(path.read_bytes(), path)[0]), format=ox.RdfFormat.TURTLE)
    assert here.encode() in plain       # planted: the file written afresh does name the folder
    assert 'file:' not in text and str(tmp_path) not in text
    assert '<#part> rdfs:seeAlso <> .' in text and '<> a owl:Ontology ;\n    rdfs:comment "Ports and ships" .' in text


@pytest.mark.parametrize('gone, left', [
    ([('a', 'type')], None), ([('metres', '4.5')], 'ex:draught ex:metres 12 ; ex:known true .'),
    ([('metres', '12')], 'ex:draught ex:metres 4.5 ; ex:known true .'),
    ([('metres', '4.5'), ('metres', '12')], 'ex:draught ex:known true .'),
    ([('known', 'true')], 'ex:draught ex:metres 4.5 , 12 .'),
    ([('metres', '4.5'), ('metres', '12'), ('known', 'true')], ''),
])
def test_an_object_a_predicate_or_a_whole_statement_is_taken_out_where_it_stands(tmp_path, gone, left):
    if left is None:
        t = [ox.Triple(nn('Tanker'), ox.NamedNode(editing.RDF_TYPE), nn('Class', OWL))]
        text = edited(tmp_path, TEXT, remove=t)[0]['text'].decode()
        assert 'ex:Tanker rdfs:subClassOf ex:Vessel , [' in text
        return
    kinds = {'4.5': 'decimal', '12': 'integer', 'true': 'boolean'}
    t = [ox.Triple(nn('draught'), nn(p), ox.Literal(v, datatype=ox.NamedNode('http://www.w3.org/2001/XMLSchema#' + kinds[v]))) for p, v in gone]
    text = edited(tmp_path, TEXT, remove=t)[0]['text'].decode()
    assert text == TEXT.replace('ex:draught ex:metres 4.5 , 12 ; ex:known true .' + ('' if left else '\n'), left)


def test_a_text_that_cannot_be_followed_is_written_whole_and_said_to_be(tmp_path, monkeypatch):
    def refuse(*_):
        raise patch.CannotPatch('planted')
    monkeypatch.setattr(patch, 'patch', refuse)
    told, path = edited(tmp_path, TEXT, add=[ox.Triple(nn('Barge'), nn('comment', RDFS), ox.Literal('x'))])
    assert told['whole'] and b'file:' not in told['text']
    # Planted: a patch that loses a statement is found when it is read back, and not used.
    monkeypatch.setattr(patch, 'patch', lambda original, *_: original)
    assert patch.between(TEXT.encode(), path)['whole']


def test_n_triples_and_windows_line_ends_keep_their_form(tmp_path):
    text = f'<{EX}a> <{EX}p> "one" .\r\n<{EX}b> <{EX}p> "two" .\r\n'
    told, _ = edited(tmp_path, text, add=[ox.Triple(nn('a'), nn('q'), nn('b')), ox.Triple(nn('c'), nn('p'), ox.Literal('3'))],
                     remove=[ox.Triple(nn('b'), nn('p'), ox.Literal('two'))], name='x.nt')
    assert not told['whole']
    assert told['text'].decode() == f'<{EX}a> <{EX}p> "one" .\r\n<{EX}a> <{EX}q> <{EX}b> .\r\n<{EX}c> <{EX}p> "3" .\r\n'


@pytest.mark.parametrize('path', sorted(p for folder in ('builder', 'tests', 'examples', 'contract') for p in (ROOT / folder).rglob('*.ttl')
                                        if p.stat().st_size < 300_000), ids=lambda p: str(p.relative_to(ROOT)))
def test_random_changes_to_real_files_are_followed_exactly(tmp_path, path):
    """Every Turtle file in this repository, with statements taken out and put in at random, is followed in its own text."""
    raw = path.read_bytes()
    copy = tmp_path / path.name
    copy.write_bytes(raw)
    try:
        triples = [t for t in editing.read_bytes(raw, copy)[0] if not isinstance(t.subject, ox.BlankNode) and not isinstance(t.object, ox.BlankNode)]
    except editing.EditError:
        pytest.skip('a fixture that is broken on purpose')
    if not triples:
        pytest.skip('nothing in it can be edited')
    pick = random.Random(path.name)
    file = editing.EditableFile(copy, tmp_path / 'history')
    remove = pick.sample(triples, min(len(triples), 12))
    subjects = [t.subject for t in pick.sample(triples, min(len(triples), 6))]
    add = [ox.Triple(s, nn('note'), ox.Literal(f'new {i}; "quoted" # not a comment')) for i, s in enumerate(subjects)]
    file.apply(file.revision(), [editing.as_json(t) for t in add], [editing.as_json(t) for t in dict.fromkeys(remove)])
    told = patch.between(raw, copy)
    assert not told['whole']
