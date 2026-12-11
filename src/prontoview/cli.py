"""The `prontoview` command."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import webbrowser


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='prontoview', description='View and edit ontologies on your own machine.')
    sub = parser.add_subparsers(dest='command', required=True)
    serve = sub.add_parser('serve', help='Open sources and serve the viewer on the loopback address')
    serve.add_argument('sources', nargs='*', type=Path, help='RDF files or folders of them')
    serve.add_argument('--pronto', action='append', default=[], type=Path,
                       help='A Pronto framework folder; its records are shown with Pronto\'s views and edited through --authoring')
    serve.add_argument('--authoring', help='Pronto\'s authoring service, such as http://127.0.0.1:8092; the token is read from PRONTO_AUTHOR_TOKEN')
    serve.add_argument('--read-only', action='store_true')
    serve.add_argument('--edit', action='store_true',
                       help='Let the page and the MCP server change the .ttl and .nt files given as sources; each change is kept and can be undone')
    serve.add_argument('--workspace', type=Path,
                       help='A folder where the page may make new ontology and vocabulary files; its .ttl files are opened for editing. Implies --edit')
    serve.add_argument('--about', action='append', default=[], metavar='NAME=KIND',
                       help='Say whether a source is an ontology or a vocabulary, such as terms=vocabulary')
    serve.add_argument('--map', action='append', default=[], metavar='DATA=ONTOLOGY',
                       help='Map the data source DATA onto the ontology source ONTOLOGY, both given as sources by file or folder name')
    serve.add_argument('--port', type=int, default=8765)
    serve.add_argument('--cache', type=Path, help='Where indexes are kept (default ~/.cache/prontoview)')
    serve.add_argument('--no-browser', action='store_true')
    mcp = sub.add_parser('mcp', help='Serve the same readings and edits to a model harness over MCP, on standard input and output')
    mcp.add_argument('sources', nargs='*', type=Path, help='RDF files or folders of them')
    mcp.add_argument('--pronto', action='append', default=[], type=Path, help='A Pronto framework folder, edited through --authoring')
    mcp.add_argument('--authoring', help='Pronto\'s authoring service; the token is read from PRONTO_AUTHOR_TOKEN')
    mcp.add_argument('--edit', action='store_true', help='Let the harness change the .ttl and .nt files given as sources')
    mcp.add_argument('--workspace', type=Path, help='A folder where the harness may make new ontology and vocabulary files. Implies --edit')
    mcp.add_argument('--about', action='append', default=[], metavar='NAME=KIND')
    mcp.add_argument('--map', action='append', default=[], metavar='DATA=ONTOLOGY')
    mcp.add_argument('--read-only', action='store_true')
    mcp.add_argument('--cache', type=Path)
    new = sub.add_parser('new', help='Make a new, empty ontology or vocabulary file to open with serve --edit')
    new.add_argument('file', type=Path, help='The file to make, ending in .ttl')
    new.add_argument('--kind', choices=('ontology', 'taxonomy', 'vocabulary'), default='ontology')
    new.add_argument('--title', required=True)
    new.add_argument('--namespace', required=True, help='The IRI its terms start with, ending in # or /')
    new.add_argument('--description', default='')
    index = sub.add_parser('index', help='Build or check the index of a source and report its size and timings')
    index.add_argument('source', type=Path)
    index.add_argument('--cache', type=Path)
    conform = sub.add_parser('conformance', help='Run the pinned contract\'s conformance kit against this viewer')
    conform.add_argument('--large', type=Path, help='The large fixture (large.nt.gz) published beside the contract')
    conform.add_argument('--pronto', type=Path, help='A Pronto checkout whose authoring service the kit\'s edits go through')
    conform.add_argument('--cache', type=Path)
    bench = sub.add_parser('bench', help='Measure the budgets on a source; exits non-zero when one is exceeded')
    bench.add_argument('source', type=Path)
    bench.add_argument('--cache', type=Path)
    sub.add_parser('contract', help='Show the pinned contract')
    check = sub.add_parser('validate', help='Check ontology, shape and data files against the stored standards, as the '
                           'build-an-ontology skill does; exits non-zero on any failure. Needs the validate extra')
    check.add_argument('files', nargs='+', type=Path)
    check.add_argument('--robot', help='ROBOT\'s jar, for the OWL 2 DL and reasoner checks (default: ONTOLOGY_CHECK_ROBOT)')
    check.add_argument('--questions', type=Path, help='A questions file whose SPARQL answers are checked')
    check.add_argument('--json', action='store_true')
    sub.add_parser('kit', help='Show the builder kit: its archetypes, its version and whether it matches its lock')
    args = parser.parse_args(argv)

    if args.command == 'validate':
        import os
        from . import builder
        try:
            report = builder.validate(args.files, args.robot or os.environ.get('ONTOLOGY_CHECK_ROBOT'), args.questions)
        except RuntimeError as exc:
            print(exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            for f in report['findings']:
                where = f"{f['file']}: " if f['file'] else ''
                print(f"[{f['check']}] {f['level']}: {where}{f['message']}")
            for name, state in report['summary'].items():
                print(f'{name:12} {state}')
        return 1 if any(f['level'] == 'error' for f in report['findings']) else 0
    if args.command == 'kit':
        from . import builder
        drift = builder.drift()
        print(builder.CREDIT)
        for a in builder.archetypes():
            print(f"{a['label']:24} {a['colour']:7} usual rules: {a['usual_label']}")
        print(f"kit {builder.open_terms().get('version')}: " + ('matches KIT-LOCK.json' if not drift else '; '.join(drift)))
        return 1 if drift else 0
    if args.command == 'contract':
        from .contract import load
        pinned = load()
        print(json.dumps({'version': pinned.version, 'vocabulary': pinned.manifest['vocabulary'],
                          'operations': len(pinned.operations)}, indent=2))
        return 0
    if args.command == 'index':
        from . import contract, index as index_module
        opened = index_module.open_source(args.source, args.cache, contract.load().shapes_turtle())
        print(json.dumps(json.loads((opened.folder / 'ready.json').read_text()), indent=2))
        return 0
    if args.command == 'bench':
        from .bench import report
        result = report(args.source, args.cache)
        print(json.dumps(result, indent=2))
        return 1 if result['over_budget'] else 0
    if args.command == 'conformance':
        from .conformance import run
        report = run(large=args.large, pronto=args.pronto, cache=args.cache)
        print(json.dumps(report, indent=2))
        return 0 if report['passed'] else 1
    if args.command == 'new':
        from .editing import EditError, new_file
        if args.file.suffix != '.ttl':
            parser.error('name the new file with .ttl at the end')
        try:
            made = new_file(args.file.parent, args.file.stem, args.kind, args.title, args.namespace, args.description)
        except EditError as exc:
            parser.error(str(exc))
        print(f'Made {made}. Open it with: prontoview serve {made} --edit')
        return 0
    from .server import Authoring, Session, make_server
    if not args.sources and not args.pronto and not args.workspace:
        print('No source given: the page opens empty, ready to create a vocabulary, taxonomy or ontology in the browser.')
    sources = {path.name or str(path): path for path in args.sources}
    pronto = {'pronto:' + (path.resolve().name): path for path in args.pronto}
    about = {}
    for given in args.about:
        name, _, kind = given.partition('=')
        if kind not in ('ontology', 'taxonomy', 'vocabulary', 'data'):
            parser.error('give --about as NAME=ontology, NAME=taxonomy, NAME=vocabulary or NAME=data')
        about[name] = {'kind': kind}
    for given in args.map:
        data, _, ontology = given.partition('=')
        if data not in sources or ontology not in sources:
            parser.error(f'give --map as DATA=ONTOLOGY, each the name of a source given: {", ".join(sources) or "none given"}')
        about.setdefault(data, {})['ontology'] = ontology
    session = Session(sources, args.cache, Authoring(args.authoring) if args.authoring else None, pronto, args.read_only,
                      edit=args.edit or bool(args.workspace), about=about, workspace=args.workspace)
    if args.command == 'mcp':
        from .mcp_server import serve as serve_mcp
        serve_mcp(session)
        return 0
    server = make_server(session, port=args.port)
    address = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
    print(f'ProntoView is serving {", ".join(session.indexes)} at {address}', flush=True)
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
