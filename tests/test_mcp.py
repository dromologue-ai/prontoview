"""The MCP server (spec 002 M-01 to M-05), driven by the official MCP client over standard input and output, as a
model harness would: every reading and edit the page offers, with the same refusals."""
import json
import os
import sys

import anyio
import pytest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from prontoview import mcp_server
from prontoview.server import Session

from test_editing import EX, TEXT, label

PAGE_EDITS = {'change_file', 'undo_file_change', 'apply_pronto_operation', 'create_file', 'add_rule', 'map_data', 'add_thing', 'review_decide',
              'edit_item', 'add_item', 'forget_pending'}
READINGS = {'list_sources', 'search', 'vocabulary_table', 'describe_term', 'neighbours', 'children', 'file_history', 'list_operations', 'pronto_record', 'list_rules', 'rules', 'data_on_ontology', 'check_data', 'archetypes', 'review_list', 'validate', 'wizard_status', 'view_in_browser', 'item_form'}
WIZARD_WRITES = {'wizard_start', 'wizard_answer'}  # the step-by-step builder of change 022; it writes in the workspace


def params(*args, env=None):
    return StdioServerParameters(command=sys.executable,
                                 args=['-c', 'import sys; from prontoview.cli import main; sys.exit(main())', 'mcp', *args],
                                 env=dict(os.environ, **(env or {})))


async def harness(server, steps):
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            return await steps(client)


def data(result):
    assert not result.is_error, result.content[0].text
    return json.loads(result.content[0].text)


def test_a_harness_reads_and_edits_a_file_and_undoes_it(tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)

    async def steps(client):
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        assert set(tools) == PAGE_EDITS | READINGS | WIZARD_WRITES
        assert all(tools[name].annotations.read_only_hint for name in READINGS)
        assert not any(tools[name].annotations.read_only_hint for name in PAGE_EDITS | WIZARD_WRITES)
        found = data(await client.call_tool('search', {'query': 'Tanker'}))
        assert found['results'][0]['iri'] == EX + 'Tanker'
        term = data(await client.call_tool('describe_term', {'iri': EX + 'Tanker'}))
        assert any(s.get('iri') == EX + 'Vessel' for s in term['statements'])
        revision = data(await client.call_tool('file_history', {}))['revision']
        changed = data(await client.call_tool('change_file', {'base_revision': revision, 'add': [label('Vessel', 'Ship')], 'note': 'From a harness'}))
        stale = await client.call_tool('change_file', {'base_revision': revision, 'add': [label('Vessel', 'Boat')]})
        missing = await client.call_tool('change_file', {'base_revision': changed['revision'], 'remove': [label('Vessel', 'Not there')]})
        unknown = await client.call_tool('search', {'query': 'x', 'path': '/etc'})
        shown = data(await client.call_tool('describe_term', {'iri': EX + 'Vessel'}))
        undone = data(await client.call_tool('undo_file_change', {'base_revision': changed['revision']}))
        history = data(await client.call_tool('file_history', {}))
        return stale, missing, unknown, shown, undone, history

    stale, missing, unknown, shown, undone, history = anyio.run(
        harness, params(str(path), '--edit', '--cache', str(tmp_path / 'cache')), steps)
    assert stale.is_error and 'stale' in stale.content[0].text
    assert missing.is_error and 'Not in the file' in missing.content[0].text
    assert unknown.is_error and 'Unknown arguments: path' in unknown.content[0].text
    assert 'Ship' in [s.get('value') for s in shown['statements']]
    assert undone['undid'] == 1 and [c['note'] for c in history['changes']][0] == 'From a harness'
    assert path.read_text().count('Ship') == 0


def test_without_edit_a_harness_can_read_but_not_change_a_file(tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    before = path.read_bytes()

    async def steps(client):
        return await client.call_tool('change_file', {'base_revision': 'x', 'add': [label('Vessel', 'Ship')]})
    refused = anyio.run(harness, params(str(path), '--cache', str(tmp_path / 'cache')), steps)
    assert refused.is_error and '--edit' in refused.content[0].text and path.read_bytes() == before


@pytest.mark.pronto
def test_a_harness_edits_a_pronto_record_through_prontos_authoring_service(pinned, tmp_path):
    """The harness reads a record's inputs from Pronto, changes one, and Pronto applies it; a refusal comes back
    in Pronto's words."""
    from conftest import PRONTO, pronto_available
    from prontoview.conformance import _ProntoService
    if not pronto_available():
        pytest.skip('needs a Pronto checkout (PRONTO_CHECKOUT)')
    service = _ProntoService(PRONTO, pinned.files['kit/fixtures/example.json'], tmp_path)
    (service.root / 'framework/ontology/catalogue.ttl').write_bytes(pinned.files['kit/fixtures/example.ttl'])
    try:
        catalogue = service.catalogue()['document']
        practice = catalogue['practices'][0]
        iri = catalogue['base_iri'] + practice['id']

        async def steps(client):
            sources = data(await client.call_tool('list_sources', {}))
            record = data(await client.call_tool('pronto_record', {'iri': iri}))
            save = record['operations']['save-practice']
            values = dict(save['values'], statement='Restated by a harness.')
            applied = data(await client.call_tool('apply_pronto_operation', {'operation': 'save-practice', 'values': values,
                                                                             'repeated': save['repeated'], 'new': False,
                                                                             'base_revision': record['revision']}))
            refused = await client.call_tool('apply_pronto_operation', {'operation': 'remove-measure', 'values': {'id': 'invented-measure'},
                                                                        'base_revision': applied['revision']})
            return sources, applied, refused
        sources, applied, refused = anyio.run(harness, params('--pronto', str(service.root), '--authoring', service.url, '--cache', str(tmp_path / 'cache'),
                                                              env={'PRONTO_AUTHOR_TOKEN': service.token}), steps)
        after = service.catalogue()['document']
    finally:
        service.stop()
    assert sources['sources'][0]['editable'] is True and applied['accepted']
    assert next(p for p in after['practices'] if p['id'] == practice['id'])['statement'] == 'Restated by a harness.'
    assert refused.is_error and 'Unknown measure: invented-measure' in refused.content[0].text


def test_protocol_errors_and_version_negotiation(pinned, tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    tools = mcp_server.Tools(Session({'onto.ttl': path}, tmp_path / 'cache', contract=pinned))
    hello = mcp_server.handle(tools, {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '1999-01-01'}})
    assert hello['result']['protocolVersion'] == mcp_server.PROTOCOL_VERSIONS[0]
    assert mcp_server.handle(tools, {'jsonrpc': '2.0', 'id': 2, 'method': 'nothing'})['error']['code'] == -32601
    assert mcp_server.handle(tools, {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'drop_all'}})['error']['code'] == -32602
    assert mcp_server.handle(tools, {'jsonrpc': '2.0', 'method': 'notifications/initialized'}) is None


def test_a_harness_makes_a_vocabulary_adds_a_term_and_reads_it_as_a_table(tmp_path):
    work = tmp_path / 'work'
    SKOS = 'http://www.w3.org/2004/02/skos/core#'
    term = 'https://example.org/kit#retention'

    async def steps(client):
        made = data(await client.call_tool('create_file', {'name': 'kit', 'kind': 'vocabulary', 'title': 'Kit terms',
                                                            'namespace': 'https://example.org/kit#'}))
        again = await client.call_tool('create_file', {'name': 'kit', 'kind': 'vocabulary', 'title': 'Again', 'namespace': 'https://example.org/kit#'})
        bad = await client.call_tool('create_file', {'name': '../escape', 'kind': 'vocabulary', 'title': 'X', 'namespace': 'https://example.org/x#'})
        state = lambda p, o: {'subject': {'iri': term}, 'predicate': {'iri': SKOS + p}, 'object': o}
        data(await client.call_tool('change_file', {'source': 'kit', 'base_revision': made['revision'], 'add': [
            {'subject': {'iri': term}, 'predicate': {'iri': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'}, 'object': {'iri': SKOS + 'Concept'}},
            state('prefLabel', {'value': 'Retention', 'language': 'en'}), state('definition', {'value': 'How long records are kept.', 'language': 'en'}),
            state('altLabel', {'value': 'Keeping period', 'language': 'en'})]}))
        sources = data(await client.call_tool('list_sources', {}))
        table = data(await client.call_tool('vocabulary_table', {'source': 'kit'}))
        return again, bad, sources, table

    again, bad, sources, table = anyio.run(harness, params('--workspace', str(work), '--cache', str(tmp_path / 'cache')), steps)
    assert again.is_error and 'already exists' in again.content[0].text
    assert bad.is_error and 'letters, digits' in bad.content[0].text
    assert not (tmp_path / 'escape.ttl').exists()
    kit = next(s for s in sources['sources'] if s['name'] == 'kit')
    assert kit['kind'] == 'vocabulary' and kit['title'] == 'Kit terms' and kit['file_editable'] and sources['workspace']
    assert table['rows'] == [{'iri': term, 'label': 'Retention', 'kind': SKOS + 'Concept', 'definition': 'How long records are kept.',
                              'synonyms': ['Keeping period'], 'deprecated': False, 'layer': 'ontology', 'kind_label': 'Concept'}]


def _tools_the_spec_names():
    """The reading tools of MCP-02 and the change tools of MCP-04, as specs/010-mcp-server/spec.md names them."""
    import re
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / 'specs/010-mcp-server/spec.md').read_text(encoding='utf-8')
    named = {}
    for rid, kind in (('MCP-02', 'read'), ('MCP-04', 'write')):
        block = re.search(rf'^- {rid}\b.*?(?=^- |^#)', text, re.MULTILINE | re.DOTALL).group(0)
        block = block.split('Each ', 1)[0]  # the list ends where the requirement says what each tool does
        named.update({name: kind for name in re.findall(r'`([a-z_]+)`', block)})
    return named


def _disagreements(table, named):
    served = {name: ('read' if read_only else 'write') for name, (_, _, read_only, _) in table.items()}
    return sorted(set(served.items()) ^ set(named.items()))


def test_the_tools_are_exactly_those_the_spec_names_with_honest_hints(pinned, tmp_path):
    path = tmp_path / 'onto.ttl'
    path.write_text(TEXT)
    tools = mcp_server.Tools(Session({'onto.ttl': path}, tmp_path / 'cache', contract=pinned))
    named = _tools_the_spec_names()
    assert len(named) >= 30
    assert _disagreements(tools.table, named) == []
    for entry in tools.listing():
        hints = entry['annotations']
        assert hints['readOnlyHint'] == (named[entry['name']] == 'read') and hints['destructiveHint'] == (not hints['readOnlyHint'])
        assert hints['openWorldHint'] is False
    # Planted defects: a tool the spec does not name, and a change tool marked as reading, are both caught.
    planted = dict(tools.table)
    planted['drop_everything'] = ('', {}, False, lambda a: None)
    assert ('drop_everything', 'write') in _disagreements(planted, named)
    del planted['drop_everything']
    description, schema, _, run = tools.table['change_file']
    planted['change_file'] = (description, schema, True, run)
    assert ('change_file', 'read') in _disagreements(planted, named)
