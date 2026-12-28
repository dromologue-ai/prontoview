"""The pinned viewer contract: one version, checked by digest before anything reads it, and the vocabulary declarations
it defines (design: staying in step; change 036)."""
import gzip
import re
import io
import json
import shutil
import tarfile
from pathlib import Path

import pytest

from prontoview import contract

ROOT = Path(__file__).resolve().parents[1]


def test_the_pinned_archive_matches_its_lock_and_manifest():
    pinned = contract.load()
    assert pinned.version == json.loads((ROOT / 'contract/lock.json').read_text())['version']
    assert pinned.manifest['contract_version'] == pinned.version
    assert pinned.manifest['licence'] == 'Apache-2.0'
    assert {'/v1/vocabulary', '/v1/operations/{operation}', '/v1/records'} <= set(pinned.openapi['paths'])
    assert pinned.expectations['fixtures']['example']['triples'] > 0
    assert pinned.example.namespace == 'https://example.org/ns/shelf#'


def _copy(tmp_path):
    folder = tmp_path / 'contract'
    shutil.copytree(ROOT / 'contract', folder)
    return folder


def _repack(archive: Path, name: str, data: bytes):
    with tarfile.open(archive) as old:
        members = [(m, old.extractfile(m).read()) for m in old.getmembers()]
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buffer, mtime=0) as packed, tarfile.open(fileobj=packed, mode='w') as new:
        for member, content in members:
            content = data if member.name == name else content
            member.size = len(content)
            new.addfile(member, io.BytesIO(content))
    archive.write_bytes(buffer.getvalue())


def test_a_changed_archive_is_refused(tmp_path):
    folder = _copy(tmp_path)
    archive = folder / json.loads((folder / 'lock.json').read_text())['archive']
    archive.write_bytes(archive.read_bytes() + b'\0')
    with pytest.raises(contract.ContractError, match='digest'):
        contract.load(folder)


def test_a_file_that_disagrees_with_the_manifest_is_refused_even_with_a_matching_lock(tmp_path):
    folder = _copy(tmp_path)
    lock = json.loads((folder / 'lock.json').read_text())
    archive = folder / lock['archive']
    _repack(archive, 'kit/declaration.json', b'{}\n')
    import hashlib
    lock['sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    (folder / 'lock.json').write_text(json.dumps(lock))
    with pytest.raises(contract.ContractError, match='kit/declaration.json'):
        contract.load(folder)


def test_a_record_outside_the_declared_vocabulary_is_shown_read_only(pinned):
    vocabulary = pinned.example
    iri, own = vocabulary.version_iri, vocabulary.version
    assert vocabulary.covers(f'<x> <y> <{iri}> .')['covered'] is True
    future = iri.replace(own, f'{int(own.split(".")[0]) + 1}.0.0')
    verdict = vocabulary.covers(f'<x> <y> <{future}> .')
    assert verdict['covered'] is False and 'read-only' in verdict['reason']
    assert vocabulary.covers('<x> <y> <z> .')['covered'] is False


def test_the_contract_names_no_implementers_vocabulary(pinned):
    """The archive holds the interface, the two schemas and the kit, and every IRI in it is a standard one or the
    kit's fictional example: no implementer's namespace and no address of anyone's repository."""
    assert sorted({name.split('/')[0] for name in pinned.files}) == [
        'authoring.openapi.json', 'declaration.schema.json', 'edits.schema.json', 'kit', 'manifest.json']
    found = set()
    for name, data in pinned.files.items():
        found |= set(re.findall(r'https?://([^/\s"<>#]+)', data.decode()))
    assert found <= {'example.org', 'www.w3.org', 'purl.org', 'json-schema.org', 'github.com'}, found


def test_a_valid_declaration_is_read_with_its_roles(pinned):
    vocabulary = pinned.example
    assert vocabulary.roles['hierarchy'] == [['https://example.org/ns/shelf#holds', False], ['https://example.org/ns/shelf#hasChapter', False]]
    assert {op['name'] for op in vocabulary.operations} == {'save-section', 'save-book', 'remove-book', 'save-library', 'add-pack', 'save-class', 'save-subject'}
    assert vocabulary.shapes_turtle() and vocabulary.records['files'] == ['records.ttl', 'vocabulary.ttl']


def test_what_an_operation_leaves_out_is_filled_in(pinned):
    """A declaration written for contract 2.0 says neither what an operation is called, nor what it changes, nor whether it
    adds a record (change 097): its name says it, and one that names no class adds nothing."""
    data = json.loads(pinned.files['kit/declaration.json'])
    for op in data['operations']:
        for key in ('title', 'description', 'part', 'adds'):
            op.pop(key, None)
    told = {op['name']: (op['title'], op['part'], op['adds']) for op in contract.declaration(data).operations}
    assert told['save-book'] == ('save book', 'records', True) and told['remove-book'] == ('remove book', 'records', False)
    assert told['save-library'] == ('save library', 'records', False)
    data['operations'][0]['adds'] = 'yes'
    with pytest.raises(contract.DeclarationError, match='adds as true or false'):
        contract.declaration(data)


@pytest.mark.parametrize('name', ['no-namespace', 'version-iri-without-version', 'duplicate-operation', 'relative-role',
                                  'records-outside-the-folder', 'field-of-another-type', 'part-not-one-of-the-three', 'adds-without-a-class'])
def test_a_planted_bad_declaration_is_refused(pinned, name):
    data = json.loads(pinned.files[f'kit/declarations/{name}.json'])
    with pytest.raises(contract.DeclarationError) as refused:
        contract.declaration(data)
    assert str(refused.value) == pinned.expectations['declarations'][f'declarations/{name}']['reason']


def test_the_kits_declarations_agree_with_the_published_schema(pinned):
    """The schema an implementer reads and the checks ProntoView makes agree on every structural defect the kit plants."""
    jsonschema = pytest.importorskip('jsonschema')
    schema = json.loads(pinned.files['declaration.schema.json'])
    jsonschema.validate(json.loads(pinned.files['kit/declaration.json']), schema)
    for name in ('no-namespace', 'relative-role', 'records-outside-the-folder', 'field-of-another-type', 'part-not-one-of-the-three'):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(json.loads(pinned.files[f'kit/declarations/{name}.json']), schema)


def test_records_are_read_from_the_current_revision_the_declaration_names(pinned, tmp_path):
    vocabulary = pinned.example
    (tmp_path / 'records.ttl').write_text('<https://example.org/a> <https://example.org/b> "old" .\n')
    assert contract.record_files(tmp_path, vocabulary) == [tmp_path / 'records.ttl']
    revision = 'a' * 64
    (tmp_path / 'revisions' / revision).mkdir(parents=True)
    (tmp_path / 'revisions' / revision / 'records.ttl').write_text('')
    (tmp_path / 'current.json').write_text(json.dumps({'revision': revision}))
    assert contract.record_files(tmp_path, vocabulary) == [tmp_path / 'revisions' / revision / 'records.ttl']
    (tmp_path / 'current.json').write_text(json.dumps({'revision': '../../etc'}))
    assert contract.record_files(tmp_path, vocabulary) == [tmp_path / 'records.ttl']


def test_the_code_names_no_implementers_terms():
    """ProntoView reads every implementer's term from its declaration (change 036): the package, the client and the tools
    name no implementer's namespace, and a planted one would be found."""
    pattern = re.compile(r'https://dromologue\.ai/ns/(?!archetypes#|review#|examples/)')
    roots = [ROOT / 'src/prontoview', ROOT / 'client/src', ROOT / 'tools']
    found = [str(p.relative_to(ROOT)) for root in roots for p in root.rglob('*')
             if p.suffix in ('.py', '.ts', '.js') and p.is_file() and pattern.search(p.read_text(errors='replace'))]
    assert found == []
    assert pattern.search("PRONTO = 'https://dromologue.ai/ns/pronto#'")
