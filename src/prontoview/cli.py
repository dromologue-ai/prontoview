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
    serve.add_argument('--port', type=int, default=8765)
    serve.add_argument('--cache', type=Path, help='Where indexes are kept (default ~/.cache/prontoview)')
    serve.add_argument('--no-browser', action='store_true')
    mcp = sub.add_parser('mcp', help='Serve the same readings and edits to a model harness over MCP, on standard input and output')
    mcp.add_argument('sources', nargs='*', type=Path, help='RDF files or folders of them')
    mcp.add_argument('--pronto', action='append', default=[], type=Path, help='A Pronto framework folder, edited through --authoring')
    mcp.add_argument('--authoring', help='Pronto\'s authoring service; the token is read from PRONTO_AUTHOR_TOKEN')
    mcp.add_argument('--edit', action='store_true', help='Let the harness change the .ttl and .nt files given as sources')
    mcp.add_argument('--read-only', action='store_true')
    mcp.add_argument('--cache', type=Path)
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
    args = parser.parse_args(argv)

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
    from .server import Authoring, Session, make_server
    if not args.sources and not args.pronto:
        parser.error('give at least one source or --pronto folder')
    sources = {path.name or str(path): path for path in args.sources}
    pronto = {'pronto:' + (path.resolve().name): path for path in args.pronto}
    session = Session(sources, args.cache, Authoring(args.authoring) if args.authoring else None, pronto, args.read_only, edit=args.edit)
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
