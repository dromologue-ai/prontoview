"""The `prontoview` command."""
from __future__ import annotations

import argparse
import re
import json
from pathlib import Path
import sys
import webbrowser


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='prontoview', description='View and edit ontologies on your own machine.')
    sub = parser.add_subparsers(dest='command', required=True)
    serve = sub.add_parser('serve', help='Open sources and serve the viewer on the loopback address')
    serve.add_argument('sources', nargs='*', type=Path, help='RDF files or folders of them')
    serve.add_argument('--records', action='append', default=[], type=Path,
                       help='An implementer\'s records folder, read as its vocabulary declaration says and edited through --authoring')
    serve.add_argument('--authoring', action='append', default=[], metavar='[NAME=]URL',
                       help='An implementer\'s authoring service, such as http://127.0.0.1:8092 (token from PRONTOVIEW_AUTHORING_TOKEN), '
                            'whose vocabulary declaration is read from it; or, as NAME=URL, the data authoring service that receives '
                            'changes to the items of source NAME (token from PRONTOVIEW_DATA_TOKEN)')
    serve.add_argument('--vocabulary', type=Path, help='A vocabulary declaration (JSON) to read the sources with, when no authoring service gives one')
    serve.add_argument('--read-only', action='store_true')
    serve.add_argument('--edit', action='store_true',
                       help='Let the page and the MCP server change the Turtle, TriG, N-Triples, N-Quads and JSON-LD files given as sources; each change is kept and can be undone')
    serve.add_argument('--workspace', type=Path,
                       help='A folder where the page may make new ontology and vocabulary files; its .ttl files are opened for editing. Implies --edit')
    serve.add_argument('--about', action='append', default=[], metavar='NAME=KIND',
                       help='Say whether a source is an ontology or a vocabulary, such as terms=vocabulary')
    serve.add_argument('--map', action='append', default=[], metavar='DATA=ONTOLOGY',
                       help='Map the data source DATA onto the ontology source ONTOLOGY, both given as sources by file or folder name')
    serve.add_argument('--note', action='append', default=[], metavar='NAME=TEXT',
                       help='A note shown on every item of the data source NAME, such as run=simulated')
    serve.add_argument('--title', action='append', default=[], metavar='NAME=TITLE', help='The title the page shows for a source')
    serve.add_argument('--github-client', metavar='ID', help='The client ID of a GitHub OAuth app of your own to sign in with, in place of '
                       'ProntoView\'s (or PRONTOVIEW_GITHUB_CLIENT); a token in PRONTOVIEW_GITHUB_TOKEN needs no sign-in')
    serve.add_argument('--open', action='append', default=[], metavar='NAME=data',
                       help='Open the source NAME as data: its facets, tables and items first, with the ontology one link away')
    serve.add_argument('--database', action='append', default=[], metavar='NAME=URL',
                       help='Open a graph kept in a database, over the SPARQL 1.1 Protocol, under the name NAME. With --edit, a change is saved to it '
                            'as the statements added and removed, when you ask. Sign in with PRONTOVIEW_DATABASE_TOKEN, or PRONTOVIEW_DATABASE_USER '
                            'and PRONTOVIEW_DATABASE_PASSWORD')
    serve.add_argument('--database-update', action='append', default=[], metavar='NAME=URL', help='Where the database takes changes, when it is another address')
    serve.add_argument('--database-graph', action='append', default=[], metavar='NAME=IRI', help='The named graph to open; the database\'s default graph when left out')
    serve.add_argument('--port', type=int, default=8765)
    serve.add_argument('--cache', type=Path, help='Where indexes are kept (default ~/.cache/prontoview)')
    serve.add_argument('--no-browser', action='store_true')
    mcp = sub.add_parser('mcp', help='Serve the same readings and edits to a model harness over MCP, on standard input and output')
    mcp.add_argument('sources', nargs='*', type=Path, help='RDF files or folders of them')
    mcp.add_argument('--records', action='append', default=[], type=Path, help='An implementer\'s records folder, edited through --authoring')
    mcp.add_argument('--authoring', action='append', default=[], metavar='[NAME=]URL',
                     help='An implementer\'s authoring service; or, as NAME=URL, the data authoring service for source NAME')
    mcp.add_argument('--vocabulary', type=Path, help='A vocabulary declaration (JSON) to read the sources with')
    mcp.add_argument('--edit', action='store_true', help='Let the harness change the Turtle, TriG, N-Triples, N-Quads and JSON-LD files given as sources')
    mcp.add_argument('--workspace', type=Path, help='A folder where the harness may make new ontology and vocabulary files. Implies --edit')
    mcp.add_argument('--about', action='append', default=[], metavar='NAME=KIND')
    mcp.add_argument('--map', action='append', default=[], metavar='DATA=ONTOLOGY')
    mcp.add_argument('--note', action='append', default=[], metavar='NAME=TEXT')
    mcp.add_argument('--title', action='append', default=[], metavar='NAME=TITLE')
    mcp.add_argument('--database', action='append', default=[], metavar='NAME=URL',
                     help='Open a graph kept in a database, over the SPARQL 1.1 Protocol, under the name NAME. With --edit, a change is saved to it '
                          'as the statements added and removed, when you ask. Sign in with PRONTOVIEW_DATABASE_TOKEN, or PRONTOVIEW_DATABASE_USER '
                          'and PRONTOVIEW_DATABASE_PASSWORD')
    mcp.add_argument('--database-update', action='append', default=[], metavar='NAME=URL', help='Where the database takes changes, when it is another address')
    mcp.add_argument('--database-graph', action='append', default=[], metavar='NAME=IRI', help='The named graph to open; the database\'s default graph when left out')
    mcp.add_argument('--read-only', action='store_true')
    mcp.add_argument('--cache', type=Path)
    new = sub.add_parser('new', help='Make a new, empty ontology, vocabulary or graph file to open with serve --edit')
    new.add_argument('file', type=Path, help='The file to make, ending in .ttl; a graph may also end in .trig, .nt, .nq or .jsonld')
    new.add_argument('--kind', choices=('ontology', 'taxonomy', 'vocabulary', 'graph'), default='ontology')
    new.add_argument('--conforms-to', default='', metavar='IRI', help='For a graph, the address of the ontology it is written to')
    new.add_argument('--title', required=True)
    new.add_argument('--namespace', required=True, help='The IRI its terms start with, ending in # or /')
    new.add_argument('--description', default='')
    index = sub.add_parser('index', help='Build or check the index of a source and report its size and timings')
    index.add_argument('source', type=Path)
    index.add_argument('--cache', type=Path)
    index.add_argument('--vocabulary', type=Path, help='A vocabulary declaration (JSON) whose roles and shapes the index reads')
    conform = sub.add_parser('conformance', help='Run the pinned contract\'s conformance kit against this viewer')
    conform.add_argument('--large', type=Path, help='The large fixture (large.nt.gz) published beside the contract')
    conform.add_argument('--service', help='An implementer\'s running authoring service (token from PRONTOVIEW_AUTHORING_TOKEN): its '
                         'vocabulary declaration is checked, and with --records and --edits its edit cases are run through this viewer')
    conform.add_argument('--records', type=Path, help='The records folder the service writes, which this viewer shows')
    conform.add_argument('--edits', type=Path, help='The implementer\'s edit cases (edits.schema.json), run in order')
    conform.add_argument('--cache', type=Path)
    large = sub.add_parser('large', help='Write the contract\'s large conformance fixture (large.nt.gz) from its recipe')
    large.add_argument('--out', type=Path, required=True, help='The folder to write large.nt.gz into')
    bench = sub.add_parser('bench', help='Measure the budgets on a source; exits non-zero when one is exceeded')
    bench.add_argument('source', type=Path)
    bench.add_argument('--cache', type=Path)
    bench.add_argument('--vocabulary', type=Path, help='A vocabulary declaration (JSON) whose roles and shapes are read; the '
                       'conformance kit\'s example by default, which the large fixture is written in')
    sub.add_parser('contract', help='Show the pinned contract')
    check = sub.add_parser('validate', help='Check ontology, shape and data files against the stored standards, as the '
                           'wizard does; exits non-zero on any failure. Needs the validate extra')
    check.add_argument('files', nargs='+', type=Path)
    check.add_argument('--robot', help='ROBOT\'s jar, for the OWL 2 DL and reasoner checks (default: ONTOLOGY_CHECK_ROBOT)')
    check.add_argument('--questions', type=Path, help='A questions file whose SPARQL answers are checked')
    check.add_argument('--json', action='store_true')
    sko = sub.add_parser('skill-o', help='Check skills, or folders of skills, against the Skill-O specification with its '
                         'pinned reference validator; exits non-zero on any error. Needs the validate extra')
    sko.add_argument('folders', nargs='+', type=Path)
    sko.add_argument('--json', action='store_true')
    sub.add_parser('kit', help='Show the builder kit: its archetypes, its version and whether it matches its lock')
    classify = sub.add_parser('classify', help='Read a hierarchy (an indented outline or Turtle), propose for each entry a '
                              'concept or a class of an archetype, list the questions to ask, and write a draft to review')
    classify.add_argument('hierarchy', type=Path, help='A text file with one entry to a line, indented under its parent, or a Turtle file')
    classify.add_argument('--namespace', default='https://example.org/draft#', help='The address the draft\'s terms start with')
    classify.add_argument('--title', default='Draft from a hierarchy')
    classify.add_argument('--out', type=Path, help='Write the draft ontology here, every entry marked as proposed')
    classify.add_argument('--json', action='store_true', help='Print every entry, its proposal and its questions as JSON')
    pub = sub.add_parser('publish', help='Write a static site that shows a few small sources, read-only, for any static host')
    pub.add_argument('out', type=Path, help='The folder to write the site into')
    pub.add_argument('--source', action='append', default=[], metavar='NAME=FILE', required=True,
                     help='A source to show, by a short name and a Turtle file; give a name twice to merge files')
    pub.add_argument('--about', action='append', default=[], metavar='NAME=KIND', help='ontology, taxonomy, vocabulary or data')
    pub.add_argument('--title', action='append', default=[], metavar='NAME=TITLE', help='The title the page shows for a source')
    pub.add_argument('--description', action='append', default=[], metavar='NAME=TEXT', help='A sentence about a source')
    pub.add_argument('--map', action='append', default=[], metavar='DATA=ONTOLOGY', help='Read the data source against an ontology source')
    pub.add_argument('--open', action='append', default=[], metavar='NAME=data', help='Open a source as data, its ontology one link away')
    pub.add_argument('--home', help='The address of the site the page belongs to, shown as a link back')
    pub.add_argument('--home-label', default='Back to the site')
    pub.add_argument('--start', action='store_true', help='Open at a start page: create, open a file, carry on, or copy a source')
    pub.add_argument('--framing', choices=('none', 'same-origin'), help='Who may show the page in a frame: no page, or only pages of the '
                     'same origin; without this, any page may')
    pub.add_argument('--look', action='append', default=[], metavar='PART=VALUE', help='The colours of the site the page belongs to: '
                     'scheme=light or scheme=dark, and any of ground, panel, text, line, bar and accent, such as bar=#0b0b0c (docs/hosting.md)')
    pub.add_argument('--save-to', metavar='ADDRESS', help='A service that keeps what people save, by the address of its ontologies (docs/saving.md)')
    pub.add_argument('--save-label', metavar='NAME', help='What the page calls that service')
    pub.add_argument('--save-client', metavar='ADDRESS', help="The address of this site's client metadata document, which that service reads")
    pub.add_argument('--save-ways', metavar='WORDS', help='How people sign in there, as the page says it, such as "Google or GitHub"')
    pub.add_argument('--page-title', default='ProntoView', help='The title of the page itself')
    wiz = sub.add_parser('wizard', help='Build an ontology step by step, by modelling in colour, then open it')
    wiz.add_argument('name', help='The wizard\'s name: lower-case letters, digits and -, such as pantry-rota')
    wiz.add_argument('--workspace', type=Path, default=Path('.'), help='Where its answers and files are kept (default: here)')
    wiz.add_argument('--answers', type=Path, help='A JSON file of {step: answer} to give without asking, such as from a harness')
    wiz.add_argument('--open', action='store_true', help='Open the result in ProntoView when it is finished')
    skills = sub.add_parser('skills', help='List the skills ProntoView ships, or copy them into a harness\'s skills folder')
    skills.add_argument('--install', type=Path, metavar='FOLDER', help='Copy each skill into FOLDER, such as ~/.claude/skills')
    skills.add_argument('--zip', type=Path, metavar='FOLDER', help='Write each skill as NAME.zip in FOLDER, to upload to an AI app')
    args = parser.parse_args(argv)

    if args.command == 'wizard':
        return _wizard(args)
    if args.command == 'skills':
        return _skills(args)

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
    if args.command == 'large':
        from . import large
        print(json.dumps(large.write(args.out), indent=2))
        return 0
    if args.command == 'skill-o':
        from . import skillo
        try:
            result = skillo.check_folders(args.folders)
        except skillo.MissingValidator as exc:
            print(exc, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            for f in result['findings']:
                print(f"{f['level']}: {f['path']}: {f['message']}")
            print(f"{result['skills']} skill(s), {result['with_ontology']} with an ontology: {result['errors']} error(s), "
                  f"{result['warnings']} warning(s) (skill-o {skillo.version()})")
        return 1 if result['errors'] else 0
    if args.command == 'publish':
        from .publish import PublishError, _pairs, publish
        try:
            told = publish(args.out, args.source, args.about, args.title, args.description, args.map, args.home, args.home_label, args.page_title,
                           opens=args.open, start=args.start, framing=args.framing, look=_pairs(args.look, '--look') or None, saving={'resource': args.save_to, 'label': args.save_label, 'client': args.save_client,
                                                                    'ways': args.save_ways} if args.save_to or args.save_client else None)
        except PublishError as exc:
            parser.error(str(exc))
        print(f"Published {len(told['sources'])} source(s) to {args.out}. Serve the folder from any static host.")
        return 0
    if args.command == 'kit':
        from . import builder
        drift = builder.drift()
        print(builder.CREDIT)
        for a in builder.archetypes():
            print(f"{a['label']:24} {a['colour']:7} usual rules: {a['usual_label']}")
        print(f"kit {builder.open_terms().get('version')}: " + ('matches KIT-LOCK.json' if not drift else '; '.join(drift)))
        return 1 if drift else 0
    if args.command == 'classify':
        from . import builder
        try:
            told = builder.classify_hierarchy(args.hierarchy.read_text(encoding='utf-8'), args.namespace, args.title)
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            parser.error(str(exc))
        if args.out:
            args.out.write_text(told['draft'], encoding='utf-8')
        if args.json:
            print(json.dumps({k: v for k, v in told.items() if k != 'draft'}, indent=2, ensure_ascii=False))
            return 0
        print(builder.CREDIT)
        for node in told['nodes']:
            p = node['proposal']
            what = 'a concept' if p['kind'] == 'concept' else 'a link' if p['kind'] == 'link' else f"a class, {p['archetype'].rsplit('#', 1)[-1]}"
            print(f"{'  ' * len(node['path'])}{node['label']}: proposed {what} ({p['confidence']}), because {p['why']}")
        print(f"{told['entries']} entries. Ask the person of each: {told['nodes'][0]['questions'][0]['ask']}")
        if args.out:
            print(f"Wrote the draft to {args.out}; open it with prontoview serve --edit and decide each proposal in the review queue.")
        return 0
    if args.command == 'contract':
        from .contract import load
        pinned = load()
        print(json.dumps({'version': pinned.version, 'paths': sorted(pinned.openapi['paths']),
                          'example_vocabulary': pinned.example.describe()}, indent=2))
        return 0
    if args.command == 'index':
        from . import contract, index as index_module
        vocabulary = contract.read_declaration(args.vocabulary) if args.vocabulary else None
        opened = index_module.open_source(args.source, args.cache, vocabulary.shapes_turtle() if vocabulary else (),
                                          roles=vocabulary.roles if vocabulary else None)
        print(json.dumps(json.loads((opened.folder / 'ready.json').read_text()), indent=2))
        return 0
    if args.command == 'bench':
        from .bench import report
        from .contract import read_declaration
        result = report(args.source, args.cache, read_declaration(args.vocabulary) if args.vocabulary else None)
        print(json.dumps(result, indent=2))
        return 1 if result['over_budget'] else 0
    if args.command == 'conformance':
        from .conformance import run
        if (args.records or args.edits) and not (args.service and args.records and args.edits):
            parser.error('give --service, --records and --edits together to run an implementer\'s edit cases')
        report = run(large=args.large, service=args.service, records=args.records, edits=args.edits, cache=args.cache)
        print(json.dumps(report, indent=2))
        return 0 if report['passed'] else 1
    if args.command == 'new':
        from .editing import MAKES, EditError, new_file
        form = next((f for f, ending in MAKES.items() if ending == args.file.suffix), None)
        if form is None or (form != 'Turtle' and args.kind != 'graph'):
            parser.error('name the new file with .ttl at the end' + (', or .trig, .nt, .nq or .jsonld' if args.kind == 'graph' else ''))
        if args.conforms_to and args.kind != 'graph':
            parser.error('--conforms-to is for a graph')
        try:
            made = new_file(args.file.parent, args.file.stem, args.kind, args.title, args.namespace, args.description, form, args.conforms_to)
        except EditError as exc:
            parser.error(str(exc))
        print(f'Made {made}. Open it with: prontoview serve {made} --edit')
        return 0
    from .server import Authoring, Session, make_server
    databases = {}
    for given in args.database:
        name, equals, address = given.partition('=')
        if not equals or not name or name in databases:
            parser.error('give --database as NAME=URL, each NAME once')
        databases[name] = {'query': address}
    for option, key in (('--database-update', 'update'), ('--database-graph', 'graph')):
        for given in getattr(args, 'database_' + key):
            name, equals, address = given.partition('=')
            if not equals or name not in databases:
                parser.error(f'give {option} as NAME={"URL" if key == "update" else "IRI"}, NAME one given with --database')
            databases[name][key] = address
    if not args.sources and not args.records and not args.workspace and not databases:
        print('No source given: the page opens empty, ready to create a vocabulary, taxonomy or ontology in the browser.')
    sources = {path.name or str(path): path for path in args.sources}
    records = {'records:' + (path.resolve().name): path for path in args.records}
    about = {}
    for given in args.about:
        name, _, kind = given.partition('=')
        if kind not in ('ontology', 'taxonomy', 'vocabulary', 'data'):
            parser.error('give --about as NAME=ontology, NAME=taxonomy, NAME=vocabulary or NAME=data')
        about[name] = {'kind': kind}
    for given in args.map:
        data, _, ontology = given.partition('=')
        if data not in {**sources, **databases} or ontology not in {**sources, **databases}:
            parser.error(f'give --map as DATA=ONTOLOGY, each the name of a source given: {", ".join(sources) or "none given"}')
        about.setdefault(data, {})['ontology'] = ontology
    for option, key in (('--note', 'note'), ('--title', 'title')):
        for given in getattr(args, key):
            name, equals, text = given.partition('=')
            if not equals or name not in {**sources, **databases} or not text.strip():
                parser.error(f'give {option} as NAME={key.upper()}, NAME the name of a source given: {", ".join(sources) or "none given"}')
            about.setdefault(name, {})[key] = text.strip()[:200]
    for given in getattr(args, 'open', []):
        name, _, kind = given.partition('=')
        if name not in sources or kind != 'data':
            parser.error(f'give --open as NAME=data, NAME the name of a source given: {", ".join(sources) or "none given"}')
        about.setdefault(name, {})['open'] = 'data'
    service = None
    for given in args.authoring:
        name, equals, address = given.partition('=')
        if equals and re.fullmatch(r'[^=:/]+', name):
            if name not in sources:
                parser.error(f'give --authoring as NAME=URL, NAME the name of a source given: {", ".join(sources) or "none given"}')
            about.setdefault(name, {})['authoring'] = address
        elif service is None:
            service = given
        else:
            parser.error('give the implementer\'s authoring service once; name each data authoring service as NAME=URL')
    try:
        from .contract import read_declaration
        from .database import Database
        from .github import GitHub
        vocabulary = read_declaration(args.vocabulary) if args.vocabulary else None
        session = Session(sources, args.cache, Authoring(service) if service else None, records, args.read_only,
                          edit=args.edit or bool(args.workspace), about=about, workspace=args.workspace, vocabulary=vocabulary,
                          github=GitHub(getattr(args, 'github_client', None)),
                          databases={name: Database(**given) for name, given in databases.items()})
    except ValueError as exc:
        parser.error(str(exc))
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


def _wizard(args) -> int:
    """The wizard in a terminal: each step's question, then the answer as JSON (or 'example' to see one, 'skip' for an
    optional step, 'quit' to stop and resume later)."""
    from . import wizard
    try:
        state = wizard.start(args.workspace, args.name)
        given = json.loads(args.answers.read_text(encoding='utf-8')) if args.answers else {}
        for step in wizard.ORDER:
            if step in given and step not in wizard.load(args.workspace, args.name)['answers']:
                state = wizard.answer(args.workspace, args.name, step, given[step])
        while 'next' in state:
            step = state['next']
            print(f"\nStep {step['number']} of {step['of']}: {step['title']}\n{step['ask']}")
            if step.get('offered'):
                for thing, terms in step['offered'].items():
                    print(f'  {thing}: ' + ', '.join(f"{t['term']} ({t['reuse'].lower()})" for t in terms))
            if step.get('rules_to_break'):
                print('  Rules still without a record broken on purpose: ' + ', '.join(step['rules_to_break']))
            if args.answers or not sys.stdin.isatty():
                print('No answer given for this step; add it to the answers file, or run without --answers to type it.')
                return 1
            text = _read_answer(step)
            if text is None:
                print(f'Stopped. Resume with: prontoview wizard {args.name} --workspace {args.workspace}')
                return 0
            try:
                state = wizard.answer(args.workspace, args.name, step['step'], text)
            except (wizard.WizardError, ValueError) as exc:
                print(f'Not taken: {exc}')
    except wizard.WizardError as exc:
        print(exc, file=sys.stderr)
        return 2
    written = state.get('written', {})
    checks = written.get('checks', {})
    print('\nWritten: ' + ', '.join(v for k, v in written.items() if k in ('ontology', 'records')))
    if checks.get('ran'):
        print('Checks: ' + ('all passed' if checks['passed'] else 'problems:\n  ' + '\n  '.join(checks['problems'])))
    else:
        print('Checks not run: ' + checks.get('why', 'install prontoview[validate]'))
    command = written.get('view', {}).get('command', '')
    print(f'Open it with: {command}')
    if args.open and command:
        return main(command.split()[1:])
    return 0 if checks.get('passed', True) else 1


def _read_answer(step):
    while True:
        print("Answer as JSON, ending with an empty line; or type example, skip or quit.")
        lines = []
        while True:
            line = input('> ' if not lines else '  ')
            if not line.strip():
                break
            lines.append(line)
        text = '\n'.join(lines).strip()
        if text == 'quit':
            return None
        if text == 'example':
            print(json.dumps(step['example'], indent=2, ensure_ascii=False))
            continue
        if text == 'skip':
            return {k: [] for k in step['schema'].get('required', [])}
        try:
            return json.loads(text)
        except ValueError as exc:
            print(f'That is not JSON: {exc}')


def _skills(args) -> int:
    import shutil
    from . import builder
    found = sorted((p.parent for folder in builder.skills_home() for p in folder.glob('*/SKILL.md')), key=lambda p: p.name)
    for skill in found:
        print(f'{skill.name:32} {skill}')
    if args.install:
        target = args.install.expanduser()
        target.mkdir(parents=True, exist_ok=True)
        for skill in found:
            shutil.copytree(skill, target / skill.name, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
            print(f'installed {skill.name} in {target / skill.name}')
    if args.zip:
        import zipfile
        target = args.zip.expanduser()
        target.mkdir(parents=True, exist_ok=True)
        for skill in found:
            # The skill's folder is the zip's one top folder, named as the skill, which is what an upload expects.
            with zipfile.ZipFile(target / f'{skill.name}.zip', 'w', zipfile.ZIP_DEFLATED) as z:
                for p in sorted(skill.rglob('*')):
                    if p.is_file() and '__pycache__' not in p.parts:
                        info = zipfile.ZipInfo(f'{skill.name}/{p.relative_to(skill).as_posix()}', (1980, 1, 1, 0, 0, 0))
                        info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                        z.writestr(info, p.read_bytes())
            print(f'wrote {target / (skill.name + ".zip")}')
    return 0 if found else 1

