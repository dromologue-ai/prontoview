# Feature specification: continuous integration, releases and the specification checks

**Folder**: `specs/012-releases-and-ci/` | **Status**: Active | **Changes**: 005, 006, 026, 031, 032, 058, 061, 066, 070, 071, 076

Every push to `main` runs the whole suite, the browser tests, the conformance kit, the budgets and the specification
checks. A **release** publishes the wheel, the reproducible web build, the skill zips, the kit's report and their
digests, and tells Pronto. This area also holds the two checks that keep ProntoView spec-driven: every requirement traces
to tests that exist, and no change to behaviour lands without a specification or change record.

## User scenarios and testing

### User story 1: a broken change cannot reach main unnoticed (priority P1)

**Acceptance scenarios**:

1. **Given** a push, **when** CI runs, **then** the tests, browser tests, kit, budgets and specification checks run, and
   the committed client build is compared with a fresh one.

### User story 2: release by raising the version (priority P1)

**Acceptance scenarios**:

1. **Given** a push to `main` that raises the package version, **when** `ci` passes, **then** the release workflow
   releases that commit; **given** the version is already released or a newer commit is on `main`, **then** it does
   nothing.
2. **Given** a release, **then** it carries the web build, the contract archive and the large fixture with their digests, and tells no other repository.

### User story 3: own the viewer contract (priority P2, rewritten by change 034)

**Acceptance scenarios**:

1. **Given** a change to `contract/source/`, **when** `tools/contract_build.py record` runs, **then** the version moves by
   the strictest change and the archive and lock are rebuilt; **given** the source changed and nothing was recorded,
   **then** CI fails and names the step to run.

### User story 4: specifications cannot fall behind the code (priority P1)

**Acceptance scenarios**:

1. **Given** a requirement with no evidence, evidence naming a test that does not exist, an ID defined twice or an ID
   missing from the register, **when** CI runs, **then** it fails and names it.
2. **Given** a commit that changes code with no change record or specification in the same commit, **when** CI runs,
   **then** it fails and names the commit, unless the commit carries a `Spec-exempt:` trailer.

### Edge cases

- A push that creates a branch has no base; the gate judges the head commit alone.
- Merge commits are not judged; the commits they bring are.
- Tests and documents may change alone.

## Requirements

- R-01: Every push and every pull request runs the tests, the browser tests, the conformance kit and the budgets on the large fixture written by `prontoview large`, checks that the contract's source, record, archive and lock agree, and fails if the committed client build differs from a fresh one. From change 034 nothing checks out Pronto: the kit's edits are judged by an implementer, which Pronto runs in its own checks.
- R-02 (rewritten by change 034): ProntoView owns the viewer contract. `tools/contract_build.py` packs `contract/source/` into an archive whose bytes depend only on its content, records the version by the strictest change since the last record (major for anything removed or renamed, minor for an addition, patch for any other change), and fails when the archive, record or lock has fallen behind the source.
- R-03: A version tag publishes the wheel, the read-only web build, the skills, the viewer contract archive, the large fixture, the kit's report and `SHA256SUMS`, after the whole suite and the kit pass.
- R-05 (rewritten by change 034; changed by change 065): Once a release is published, it sends one `viewer-released` signal, naming its tag, to each repository the owner lists in the `RELEASE_SUBSCRIBERS` variable, so a host can take the release at once rather than look for it on a timer. The repository names no subscriber, and the signal carries nothing a subscriber needs to trust: a subscriber still fetches and checks the release itself. Only the notify job holds the `RELEASE_NOTIFY_TOKEN` secret; it has no permissions of its own, checks nothing out and runs no project code. No workflow pushes to or checks out another repository, or holds any other token for one.
- R-07 (written by change 031, from change 026): When `ci` passes on a push to `main` and the package version has no
  release yet, the release workflow releases that commit on its own, as a tag push or a hand run does. It does nothing
  when the version is already released or a newer commit is on `main`.
- R-08 (added by change 031): `tools/spec_trace.py` runs on every push and fails when a feature folder lacks its spec,
  plan or tasks; a requirement is defined twice, is missing from the register or is registered in another folder; the
  register names an ID that no spec defines and that is not marked withdrawn; a requirement has no Acceptance row, or a
  row names a requirement its spec does not define; a row cites no test, workflow or tool and does not start with
  `Manual:`; or a cited file or test does not exist.
- R-09 (added by change 031): `tools/spec_gate.py` runs on every push and pull request over the commits it brings, and
  fails when a commit changes `src/`, `client/src/`, the client's package files, `builder/`, `skills/`, `contract/`,
  `tools/`, `.github/workflows/`, `pyproject.toml` or `uv.lock` without, in the same commit, a change record in
  `changes/`, a specification in `specs/` or the constitution, and without a `Spec-exempt: <reason>` trailer. Merge
  commits are not judged, and a base the checkout does not hold judges the head commit alone.
- R-10 (added by change 032): Every workflow starts with a read-only token, pins every GitHub Action to a commit hash,
  leaves no token on disk after a checkout, and writes no value into a shell script. A release is built and tested by a
  job that cannot write; a separate publish job, which runs no project code, records a provenance attestation for each
  wheel, web build and skill, makes the release and alone holds the token that tells Pronto.
- R-11 (added by change 032; changed by change 037): Every change reaches `main` through a pull request that the owner
  reviews, named in `CODEOWNERS`, except Dependabot's own updates under R-12; only the owner may push to `main` directly. Dependabot proposes updates for the Actions, the Python
  packages and the client's packages. The install lines in the README and the wizard skill name the current release, not
  `main`. The repository carries a contributing guide, a security policy, a code of conduct and templates for issues
  and pull requests.
- R-12 (added by change 037): A pull request that Dependabot opens, and that only moves pins, is approved and set to
  merge by the `dependabot-merge` workflow once the required `test` check passes, so updates are adopted as they come
  and an update that fails the tests waits for the owner. That workflow runs only for Dependabot's own pull requests on
  the `pull_request` event, checks out nothing and runs no project code. `tools/spec_gate.py` passes a Dependabot
  commit that touches only the pin files (the Python and client manifests and locks and the workflows) without a change
  record; any other commit is judged as before. The approval needs the repository setting "Allow GitHub Actions to create
  and approve pull requests"; a run refused it fails and names that setting (change 080).
- R-13 (added by change 058): A person searching GitHub or a package index for an ontology viewer, editor or SHACL
  validator can find ProntoView. The README names, in its opening, what ProntoView is in the words such a person
  searches by, and its "Standards and formats" section links every specification the ontology builder works to, as
  `builder/standards/manifest.yaml` lists it, at the version it uses. `pyproject.toml` carries keywords that are valid
  GitHub topics (lower case, digits and hyphens, at most 50 characters, at most 20 of them), so the same list serves as
  the repository's topics.
- R-14 (added by change 061, changed by change 078): ProntoView has its own site, which only a release publishes, so it can never differ from
  the repository's latest release. The release job writes it from the commit released (`tools/official_site.py write`):
  a front page naming the release, its install line as the download of the viewer, ProntoView's own skill as a download, a
  link to the ontology site for the ontology skills, which the site never serves itself (changed by change 078), and its guides; each guide as a
  page of the site in its own style (`guides/NAME.html`, with a list at `guides/`), written from the Markdown at that
  commit with raw HTML shown as text, a link to another guide leading to its page and a link to any other file leading
  to it at the release's tag, starting with an introduction to ontologies (changed by change 068), which gives the viewer's perspectives in its order
  and its words (changed by change 096); the
  viewer, a published view of two examples, each with its records: the Dromologue ontology, a framework with no
  business in it (its top concepts, its method vocabulary and its Operators core with their rules), which opens first, on
  a term of its own, and is the three files the ontology skills carry, joined with nothing added and no second copy
  kept, so each release shows it as its publisher last published it (spec 009 O-19), and the builder kit's small, fictional tool
  library (changed by change 066, change 085 and change 101); each example is one source holding its ontology, its rules and its records, so the list of
  sources names two and the page's Data switch shows the records, with no records source beside it (changed by change
  076, a fix); every page carrying the viewer's mark and name, a menu of the viewer, the guides, the downloads and the
  source, and the mark as the tab's icon; a Downloads page (`downloads/`) listing every file the release publishes with
  what it is, its format and its size: the viewer's install line and ProntoView's own skill, a link to the ontology
  site for the ontology skills in place of any copy of them, both examples as Turtle, and `SHA256SUMS`, the digest of
  each (changed by change 077, a fix, and change 078); every page in the look the site shares with its sibling, https://ontology.dromologue.ai/: the same colour tokens in light and dark, following the device's theme, the same masthead, measure, eyebrows, headings, tables and footer (changed by change 079, a fix); and `release.json`, naming
  the release and the SHA-256 of the viewer's script, of each skill, of each guide's page and of each file under `downloads/`. Once the release is published, a job that can
  write only the site and runs no project code deploys it to GitHub Pages, and a read-only job then fails the release
  unless both the copy at GitHub Pages and `https://prontoview.ai/` (changed by changes 092 and 099; it was first under
  `https://dromologue.ai/`) serve exactly those files. Nothing else
  publishes the site, and nothing runs on a timer.
- R-15 (added by change 070): OpenSSF Scorecard reads the repository as an adopter's security scanner would, on every
  pull request, every push to `main` and weekly, through the `scorecard` workflow, which publishes nothing. Its JSON
  result is kept as an artefact, written to the run's summary as a table with what each check under full marks found, and held by `tools/scorecard_gate.py` to the
  baseline in `.github/scorecard-baseline.json`: the run fails when the aggregate score falls below the baseline's
  minimum, when any check scores below its floor, or when a check in the baseline goes unreported. A check Scorecard
  cannot judge is reported and does not fail. The baseline is raised when a check improves and never lowered to pass.
  The checks only a run on `main` reports (Branch-Protection, Code-Review and their kind) are held under
  `default_branch_checks`, on every run but a pull request's (changed by change 071). So is a check Scorecard judges
  differently on `main`, held there at `main`'s own measure: SAST, which on a pull request reads the configuration and on
  `main` whether the tool ran on the recent merged commits (changed by change 073).
- R-16 (added by change 071): What an adopter's scanner found stays fixed. No workflow started by `workflow_run` or
  `pull_request_target` checks out any commit but the one it was started on; the release, when `ci` starts it, proves
  with `git rev-parse HEAD`, before building anything, that this is the commit `ci` passed, or releases nothing. A
  release started by a tag or by hand builds the commit it names and runs the whole suite itself, as before. No workflow installs a package
  with `npm install` or `npx`: Playwright comes from `tests/browser/package-lock.json` by its hash, through `npm ci`, and
  Dependabot watches that lockfile. A run in CI or a release in which Playwright cannot be found fails rather than
  skipping the browser tests (`PRONTOVIEW_BROWSER_REQUIRED`). CodeQL reads the Python, the TypeScript and the workflows
  on every pull request, every push to `main` and weekly, with a job that may write only its findings. `SECURITY.md`
  links GitHub's private reporting form and says when a report is answered, fixed and disclosed.
- R-17 (added by change 072): The README's pictures show the page as it is. Each is taken by
  `tools/readme_pictures.py take` from the Riverside Community Pantry rota, which it builds from the wizard's own step
  examples and serves as the wizard says to, once in light and once in dark; the README offers the dark picture to a
  reader whose GitHub is dark, and each picture says in words what it shows. `docs/images/pictures.json` records the
  SHA-256 of the page's stylesheet, markup and script the pictures were taken from (the script with its release number
  set aside, so a release alone calls for no new pictures) and of each picture. The check fails when a picture has no
  dark one or no words, when a light reader would be shown a dark page or a dark reader a light one, when a picture
  differs from the one the record names or cannot be read, when the README shows a picture in a form the check cannot
  read, or when the stylesheet, markup or script has changed since the pictures were taken. That the pictures come from
  the wizard's rota is held by the tool's own test, which takes them in a browser.
- R-18 (added by change 086): The site can be found and its visits counted. Every page has its own title and
  description and names its one preferred address, under `https://prontoview.ai/` (changed by change 099), with the title, words and
  picture a shared link shows; `sitemap.xml` lists every page and the viewer, and `robots.txt` names it (added by change 092). Visits to the site's own pages, and which
  link into the viewer was chosen, are counted in dromologue.ai's Google Analytics property under dromologue.ai's own
  rules: in the EU, the EEA, the United Kingdom and Switzerland nothing is stored until the visitor accepts, advertising
  storage is refused everywhere, accepting and declining take one click each, the answer is kept at the site's own address, and **Cookie preferences** in the footer asks again. The script does nothing at any other
  address. The viewer, on the site or installed, loads no analytics.
- R-19 (added by change 089): The site's front page offers an online editor first: create new, open a file (chosen, or
  dropped on the page) and try an example, beside a picture of the editor that is held to its look (R-17). A file given
  to the front page is passed to the editor inside the browser and sent nowhere. The editor is at `editor/`, and the
  examples stay at `viewer/`, so every address of before still opens. The viewer's install lines, ProntoView's skill,
  the way to the ontology skills, the downloads and the guides are all reached from the front page. With no script the
  three ways in are links. The editor names Dromopronto as the service that keeps what people save (spec 016), the site
  serves the client document that tells it who is asking, and the front page leads to what a person saved (change 090).
- R-20 (added by change 091): The workflows name one version of uv and one of Node, so a move is made in every workflow
  or in none.
- R-21 (added by change 092, rewritten by change 099): What a visitor made and set at the site's first address,
  `https://dromologue.ai/prontoview/`, is not lost. That address's `handover/` page gives the drafts and settings the
  browser keeps there to `https://prontoview.dromologue.ai/`, the address the site had next, and to no other: the two are
  parts of one site to a browser, so it answers out of sight. It happens inside the browser and is sent nowhere, and
  nothing there is changed. A key to a person's account is not given. The first address must forward everything but
  `handover/`.
- R-22 (added by change 099): The site's address is `https://prontoview.ai/`. To a browser it is another site than the two
  before it, so what was made there is brought across by the person's own press of a button. At
  `https://prontoview.dromologue.ai/` the page `moving/` answers in place of the editor and the examples, and everything
  else must forward. A visitor with no work there, or who has brought it, goes straight on to the same place at the new
  address. One with drafts, or marks on an example, there or at the first address (R-21), is told what is kept and is
  offered the button, which opens the new address in a tab and gives the work to that tab alone. The new address takes it
  from that page alone, writes over nothing already there, and opens the place that was asked for. Nothing is sent
  anywhere, no key to an account is carried, and the work stays at the old address too. Until it is brought, the
  editor's start page leads to it, as the front page always does.

### Key entities

- **Release assets**: the wheel, `prontoview-web-X.Y.Z.tar.gz`, the skill zips, `conformance.json`, `SHA256SUMS`.
- **Register** (`specs/README.md`): every requirement ID ever used and the folder that holds it, or withdrawn.

## Success criteria

- SC-01: every planted fault in the release workflow, the trace and the gate is caught by a test.
- SC-02: a release needs nobody's computer awake.

## Acceptance

| Requirement | Evidence |
|---|---|
| R-01 | `.github/workflows/ci.yml` (the build comparison, tests, kit, budgets and specification checks); `tests/test_release_workflow.py::test_the_release_workflow_releases_on_its_own` holds the release to a green `ci` |
| R-02 | `tests/test_tools.py::test_the_contract_is_built_here_from_its_source_and_matches_its_archive`, `::test_a_planted_change_to_the_contract_source_is_caught` and `::test_a_removed_path_moves_the_major_version` |
| R-03, R-05 | `.github/workflows/release.yml`; `tests/test_release_workflow.py::test_the_release_workflow_releases_on_its_own`; `tests/test_workflows.py::test_the_workflows_are_hardened` and `::test_a_planted_fault_in_a_workflow_is_found` (subscribers told before the release is published, a notify job that checks out code, a signal of another kind, the notify token held by another job) |
| R-07 | `tests/test_release_workflow.py::test_the_release_workflow_releases_on_its_own` and `::test_a_planted_fault_is_found` (five planted faults) |
| R-08 | `tests/test_spec_tools.py::test_the_specifications_trace_every_requirement_to_tests_that_exist` and `::test_the_trace_catches_each_planted_fault` |
| R-09 | `tests/test_spec_tools.py::test_the_gate_passes_a_change_with_its_record_and_fails_one_without` and `::test_the_gate_judges_a_new_branch_by_its_head`; `.github/workflows/ci.yml` |
| R-12 | `tests/test_workflows.py::test_the_workflows_are_hardened`, `::test_a_planted_fault_in_a_workflow_is_found` (a merge open to others' pull requests, run on `pull_request_target`, that does not wait for ci, that runs code, or whose refused approval does not name the setting it needs) and `::test_a_missing_dependabot_merge_is_found`; `tests/test_spec_tools.py::test_the_gate_passes_dependabot_moving_pins_and_nothing_else` (a bot commit reaching past the pins, a person's pin move, a look-alike author) |
| R-13 | `tests/test_findability.py::test_the_readme_names_every_standard_the_builder_works_to`, `::test_a_standard_missing_from_the_readme_is_found`, `::test_the_keywords_serve_as_github_topics` and `::test_a_keyword_github_would_refuse_is_found` |
| R-14 | `tests/test_official_site.py::test_the_site_is_this_release`, `::test_the_first_example_is_the_framework_whole_and_nothing_else` (planted: the Operators core left out, a term of one particular business declared beside the framework), `::test_the_tool_library_carries_its_records`, `::test_a_visitor_opens_the_framework_first_and_then_its_records` (two sources listed; the records behind the Data switch), `::test_no_page_of_the_site_names_the_example_it_replaced`, `::test_the_site_offers_every_skill_prontoview_owns_and_none_the_ontology_site_offers` (the site written from a folder of every skill serves only its own), `::test_every_guide_is_a_page_of_the_site`, `::test_a_guide_is_data_never_markup` (planted: raw HTML and a script link in a guide), `::test_the_introduction_is_a_guide_and_the_viewer_links_the_site_pages`, `::test_the_introduction_gives_the_viewers_perspectives` (planted: a perspective left out, two out of order), `::test_a_site_serving_the_release_passes_the_check`, `::test_each_planted_difference_is_found` (an old viewer script, a missing skill, another release named, no release.json, an old front page, an old guide page, a missing guide page, an old download, a missing download), `::test_every_page_carries_the_mark_and_the_menu` (planted: the header the site had before change 077), `::test_the_downloads_page_lists_every_file_with_its_size_and_digest` (planted: a file the page leaves out), `::test_the_site_shares_its_siblings_look` (planted: the light-only stylesheet the site had before change 079), `::test_the_release_publishes_and_checks_the_site`, `::test_the_check_needs_nothing_but_the_standard_library`; `tests/test_workflows.py::test_the_workflows_are_hardened` (planted: the site job running project code) |
| R-15 | `tests/test_scorecard_gate.py::test_a_result_that_holds_the_baseline_passes_and_is_tabled`, `::test_each_planted_fall_is_named` (planted: the aggregate under the minimum, a check under its floor, a check gone, no score), `::test_a_check_scorecard_cannot_judge_is_reported_and_does_not_fail`, `::test_the_command_fails_on_a_fall_and_writes_the_summary`, `::test_the_workflow_runs_on_every_pull_request_publishes_nothing_and_gates_on_the_baseline`, `::test_what_a_check_under_full_marks_found_is_listed`, `::test_the_checks_only_main_reports_are_held_on_main_and_not_on_a_pull_request` (planted: a fall on main), `::test_the_baseline_holds_both_measured_runs_and_each_is_held_where_it_is_measured` (planted: main's SAST on a pull request, a fall on main); `tests/test_workflows.py::test_the_workflows_are_hardened` |
| R-16 | `tests/test_workflows.py::test_what_the_scanner_found_is_fixed`, `::test_each_planted_scanner_finding_is_named` and `::test_a_planted_finding_outside_the_workflows_is_named` (planted: a checkout of the event's commit, an `npm install`, a release that does not prove its commit, the browser not required, a CodeQL job that can write contents or leaves a language unread, no CodeQL, Playwright without a hash, Dependabot not watching the lockfile, a policy that links nowhere); `tests/test_page.py::test_a_run_that_needs_the_browser_fails_when_playwright_is_missing`; `tests/test_spec_tools.py::test_the_gate_passes_dependabot_moving_pins_and_nothing_else` (the lockfile moved by Dependabot passes, by a person it is judged) |
| R-17 | `tests/test_readme_pictures.py::test_the_readme_shows_each_picture_in_light_and_dark_as_taken`, `::test_each_planted_fault_is_found` (planted: a picture with no dark one, the light and dark swapped, a picture with no words, a picture that does not exist, the stylesheet and the script changed after the pictures were taken, a release alone (passes), a picture written in another form, a record holding none of the look, an unreadable picture, a picture replaced by hand, no record), `::test_the_record_names_every_picture_shown_and_the_whole_look`, `::test_the_tool_takes_every_picture_from_the_wizards_rota` |
| R-18 | `tests/test_official_site.py::test_search_engines_find_every_page_at_one_address` (planted: a page with no preferred address, one naming the copy at GitHub Pages, two pages with one title), `::test_the_site_counts_visits_with_consent_and_the_viewer_never_does` (at another address nothing is asked of Google; the viewer asks nothing), `::test_each_planted_difference_is_found` (an old analytics script, a missing sitemap) |
| R-19 | `tests/test_official_site.py::test_a_visitor_creates_opens_copies_and_comes_back` (a file chosen and one dropped open in the editor, no request leaves for anywhere but the site and none but GETs, and with no script the ways in are links), `::test_the_site_is_this_release`, `::test_each_planted_difference_is_found` (an old editor page, a missing picture), `::test_the_site_tells_the_service_who_is_asking` |
| R-20 | `tests/test_workflows.py::test_the_workflows_name_one_version_of_uv_and_of_node` (planted: a workflow left at an older version of each) |
| R-21 | `tests/test_official_site.py::test_what_a_visitor_made_at_the_old_addresses_is_brought_across` (a draft made at the first address) and `::test_the_pages_that_bring_work_across_name_the_sites_addresses` (planted: the handover page giving to another address than the one that asks); `::test_each_planted_difference_is_found` (a missing handover script) |
| R-22 | `tests/test_official_site.py::test_what_a_visitor_made_at_the_old_addresses_is_brought_across` (planted: a stranger's page that opens or frames the page at the old address and is given nothing, one that opens the page at the new address and offers it work, a key to an account, a draft already here, a title that is markup, a return from signing in, a visitor with nothing there) and `::test_the_pages_that_bring_work_across_name_the_sites_addresses`; `::test_each_planted_difference_is_found` (an old script, a missing one) |
| R-10, R-11 | `tests/test_workflows.py::test_the_workflows_are_hardened`, `::test_a_planted_fault_in_a_workflow_is_found` (an Action pinned by tag, a checkout that keeps its token, a value written into a script, a workflow that starts with write access, a build job that can write, a workflow that reaches another repository, a publish job that runs project code or makes no attestation, a release that does not publish the contract, a kit that does not run on every change), `::test_dependabot_and_the_owners_are_set`, `::test_a_planted_fault_in_the_settings_is_found`, `::test_the_install_line_names_this_release_not_main` and `::test_an_install_line_that_follows_main_is_found`; `tests/test_release_workflow.py::test_a_planted_fault_is_found` for a skipped run that still publishes |
