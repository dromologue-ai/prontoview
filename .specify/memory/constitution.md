<!--
Sync impact report
Version: 2.5.0. 28 December 2026, change 098, on the owner's request of that day that ProntoView can save to a client's
database. Principle III gains one exception (a minor change): whoever runs ProntoView may name a database a graph is kept in,
and the changes a person made are sent to it when they ask. Principle VII is not moved: a host has no database.
Version: 2.4.0. 28 December 2026, change 090, on the owner's request of that day that people be able to save their
ontologies, come back to them and sign in with accounts they already have. Principle VII gains one exception (a minor
change): a hosted or published page may save a person's own drafts to a service its host names, once the person signs in.
Version: 2.3.0. 27 December 2026, change 083, on the owner's request of that day for signing in with GitHub. Principle III
gains one sentence (a minor change): a person may sign in to a remote source from the page, and the token is held in the
local server's memory alone.
Version: 2.2.0. 18 December 2026, change 065, on the owner's choice of that day that a host takes each release at once. The
principle that ProntoView reaches nothing below it gains one exception (a minor change): a published release sends one
signal to each subscriber the owner lists, naming none in the repository.
Version: 2.1.0. 14 December 2026, change 037, on the owner's ruling of that day that Dependabot's updates are always
adopted automatically. Principle X gains one exception (a minor change): Dependabot's pin moves merge on their own once
ci passes. Principle IX's rule that an upgrade is verified before it is adopted is met by ci, which every such merge
waits for.
Version: 2.0.0. 13 December 2026, change 032, on the owner's ruling of that day: "outside contributors should submit
PR's and i will approve them and merge the branches", with his own pushes exempt from the rule on main. Principle X is
redefined (a major change): every change now reaches main through a pull request the owner reviews; the development
workflow's last step follows it. AGENTS.md, CONTRIBUTING.md and the pull request template are brought into line.
Version: 1.0.0 (first ratified text). 13 December 2026, change 031.
Principles: I to X, written down from rules already in force in AGENTS.md, specs/001-design and specs/002-first-release
and the owner's rulings recorded in changes/001 to 029. No rule is new except the two checks of principle I, which
make an existing rule (specifications precede implementation) enforceable.
Templates brought into line: .specify/templates/spec-template.md, plan-template.md, tasks-template.md.
Follow-up: none.
-->

# ProntoView constitution

ProntoView is an open-source viewer and editor for ontologies, taxonomies, vocabularies, their SHACL rules and the data
mapped onto them. It runs on the user's own machine, and one read-only build of it runs on hosts such as Dromopronto.
This constitution holds the rules every change must keep. Where any other document disagrees with it, this one wins
until it is amended.

Two words are used throughout. A **requirement** is one numbered statement of what ProntoView does, such as `S-01`, kept
in a feature specification under `specs/`. **Evidence** is the test, workflow or tool that shows a requirement holds, and
it must be shown to fail on a planted defect.

## Core principles

### I. Specification first

Every behaviour starts as a requirement and ends as evidence. A change is one hypothesis: its change record in
`changes/NNN-name.md` says what it makes true, how we would know it did not, what it builds on and what it extends; then
the tests that decide it, written before the behaviour; then the delta to the specification; then the least code that
turns the tests green.

- Each feature area has its own folder `specs/NNN-name/` with `spec.md` (what and why, with user stories, requirements
  and an Acceptance table), `plan.md` (how, with this constitution checked) and `tasks.md` (the ordered work, each task
  naming its change record).
- Requirement IDs never change meaning and are never reused or renumbered. A requirement that stops applying is marked
  withdrawn in the register, `specs/README.md`, with the change that withdrew it. A changed requirement says which
  change changed it.
- Every requirement has at least one row of evidence in its spec's Acceptance table, and the evidence includes a
  refusal or a planted defect it is shown to catch. Evidence that only a person can give says `Manual:` and why.
- Two checks run on every push and pull request and fail the build: `tools/spec_trace.py` (every requirement defined
  once, registered, and held to tests that exist) and `tools/spec_gate.py` (no commit changes code, the client, the
  kit, the skills, the contract, the tools or the workflows without a change record or specification in the same
  commit). A commit that only moves a pin or mends a typo may instead carry a `Spec-exempt: <reason>` trailer, which
  stays in the history for anyone to read.

### II. The contract is ours, and nothing is copied by hand

ProntoView owns and publishes the viewer contract (change 034). Its
source is `contract/source/`; `tools/contract_build.py` packs it into the archive named with its SHA-256 digest in
`contract/lock.json`, every file is checked before it is read, and a release publishes the archive. The contract
names no implementer's vocabulary (change 036): an implementer, such as Pronto, serves the authoring interface,
declares its own vocabulary at `GET /v1/vocabulary`, pins the contract version it conforms to and runs its own edit
cases through ProntoView; ProntoView reaches nothing below it, beyond the signal a published release sends to the subscribers its owner lists (change 065), and names none of an implementer's terms in its code.
Every edit to an implementer's record goes to the authoring interface with an operation its declaration lists, and the
implementer's answer, refusals included, is shown in its own words. ProntoView takes Skill-O from the skill-o package
alone, pinned by version. The ontology builder's kit lives here too: `builder/` is
edited here, and the six ontology skills ProntoView ships are copied in whole from their source (change 074) and must be the latest it publishes before
any release (change 075); both are locked by digest in `builder/KIT-LOCK.json`, and any drift fails the build.

### III. Local first and closed by default

The user's files go nowhere unless the user publishes them. The local server listens on the loopback address only.
Every API request needs the per-session token, held after the first request in an HttpOnly, same-site cookie. A request
whose `Host` is not the server's own is refused (S-01), and a change must also carry the server's own `Origin` and the
token in a header (S-02). An authoring service off the user's machine must be reached over HTTPS. Credentials for remote
sources are read from the environment or a secret store and never stored by ProntoView. A person may also sign in
to one from the page (change 083): the token is then held in the local server's memory alone, never written to disk, never
given to the page, and nothing is sent to that source until the person submits it. Whoever runs ProntoView may name a
database that a graph is kept in (change 098): it is named when ProntoView starts and never by a source, is reached over HTTPS
unless it is on the same machine, and is sent only the statements a person added and removed, when that person asks. The MCP server speaks only on
standard input and output and opens no network port, except the loopback page that `view_in_browser` serves for the
harness's own session.

### IV. Source text is data, never markup and never instruction

Every answer carries a content security policy that allows scripts only from ProntoView's own origin, with no inline
script (S-03). Source text, and anything a host or a person types, travels as JSON data and reaches the page only as
text. Only a relative or `http(s)` address ever becomes a link. What a person types into the wizard is written as RDF
literals, never as Turtle. Text inside an ontology or data file is content to show, never an instruction to follow,
whoever reads it, a person or a model harness.

### V. Every picture has a text twin, at WCAG 2.2 level AA

Every graphical view (the picture, the map) has a text equivalent built from the same list, usable by keyboard and
screen reader, and the two are always in step. Every text and ground pair, and every pair in high contrast, meets WCAG
2.2 AA, and a test computes the ratios. Every action has a keyboard path. A high-contrast setting is offered.

### VI. Measured, never predicted

A performance claim is a measurement on the benchmark ontologies in continuous integration, and a regression fails the
build. The budgets are those of the design: open an indexed source within 2 seconds, navigate within 100 ms and search
within 200 ms at the 95th percentile, build a first index within 10 minutes and serve within 2 GB, at 10 million
statements; draw 50,000 map tiles with the frame rate measured on every run.

### VII. Hosted and published views are read-only

The web build that hosts serve lists only read-only API paths, carries no token and is answered by
`prontoview.hosted.ReadOnlyViewer`, which offers no edit. A static view written by `prontoview publish` is read-only:
its sources are never stored in the browser, changed or deleted. On any read-only host, a visitor's own drafts live only
in the visitor's browser, and the host receives no request but GETs. One exception: where the host names a service that
keeps what people make, a visitor may sign in to it and save their own drafts there (spec 016). Nothing is sent before
they do, the key they are given opens those drafts and nothing else, and the host still receives only GETs. The hosted viewer on Dromopronto is ProntoView's
acceptance test and is checked daily against the release it serves.

### VIII. Three site addresses and no others

ProntoView is downloaded and run on people's own machines, so it carries no host's menu and hard-codes no site address
except three, in its own masthead menu: Dromopronto (`https://dromopronto.ai/`), Skill-O (`https://skill-ontology.ai/`)
and dromologue.ai (`https://dromologue.ai/`). A host may give a link back to its own site; it is shown, but a host's
menu is not drawn. The page loads nothing from any other origin: its typefaces ship with it.

### IX. Open, attributed and pinned

ProntoView is licensed under Apache 2.0; its bundled typefaces under the SIL Open Font Licence. Contributions come under
the Developer Certificate of Origin: every commit carries a `Signed-off-by` line. The names ProntoView and Pronto are
kept by their owner. The archetypes of the ontology builder are credited to Peter Coad, Eric Lefebvre and Jeff De Luca
wherever they appear. Every dependency, action and tool is pinned to an exact version, and an upgrade is verified before
it is adopted. No secret or client data is ever committed.

### X. Small, reversible, reviewed and released from main

Every change reaches `main` through a pull request that the owner reviews and merges, whether an agent or an outside
contributor made it; only the owner may push to `main` directly, and the ruleset on `main` holds this. The one
exception is an update Dependabot proposes that only moves pins: it is approved and merged automatically once `ci`
passes, so dependencies stay current, and one that fails waits for the owner. Work is done on a
branch and pushed at every verified stopping point, and nothing shared is ever force-pushed. A change runs the tests it
can affect before it is pushed. A release is made by merging a pull request that raises the package version in
`src/prontoview/__init__.py`: when `ci` passes on that commit, the release workflow publishes the wheel, the
reproducible web build, the skills, the conformance report, their digests and their provenance attestations, and tells
nobody. A change that touches no code needs no release.

## Constraints

- Python 3.11 or later for the server, the index (Oxigraph plus SQLite full-text search) and the command line;
  TypeScript, bundled by esbuild, for the page, whose committed build must equal a fresh one.
- Writing: plain British English, in the simplest words that carry the point; no em dashes; a term is defined before it
  is used.
- Scale: a source of 10 million statements must stay usable; no view draws the whole graph.

## Development workflow

1. **Scope.** Open `changes/NNN-name.md`, taking the next free number, and say what the change should make true, how we
   would know it did not, what it builds on and what it extends.
2. **Oracle.** Write the tests first, each with a planted defect it catches. Run them and see them fail.
3. **Specify.** Change the feature's `spec.md` (requirements, stories and Acceptance rows), `plan.md` where the design
   moves, `tasks.md` with the change's tasks, and the register in `specs/README.md` for any new ID. A new feature area
   gets a new folder, made from `.specify/templates/`.
4. **Ship.** Write the least code that turns the tests green; run the affected tests, `tools/spec_trace.py` and the
   change's own checks; commit signed off with the record in the same commit; push the branch and open a pull request
   for the owner to review and merge; raise the version in it if a release is wanted.

## Governance

This constitution is amended only by the owner, or with the owner's recorded ruling, in a change record that says which
principle moves and why. Its version follows semantic versioning: a principle removed or redefined is a major change, a
principle or section added is a minor one, and a clarification is a patch. Every plan has a Constitution Check that
names each principle the change touches and how it is kept; a principle that must bend is listed under Complexity
Tracking with the simpler way that was refused. `AGENTS.md` and `CLAUDE.md` give the short form of these rules for coding
agents and must not contradict them.

**Version**: 2.5.0 | **Ratified**: 2026-12-13 | **Last amended**: 2026-12-28
