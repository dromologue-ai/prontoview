# Feature specification: hosted and published views

**Folder**: `specs/011-hosted-and-published-views/` | **Status**: Active | **Changes**: 005, 010, 012, 014, 017, 019, 025, 027, 028, 059, 082, 100

ProntoView also runs where nobody can edit. A **host** is a site, such as Dromopronto, that serves ProntoView's
**web build** and answers its read-only API paths with `prontoview.hosted.ReadOnlyViewer`. A **published view** is a
static folder written by `prontoview publish` that any static file server can serve, with the reading done in the
browser. Both are read-only; a visitor's own drafts (spec 008 V-12) stay in the visitor's browser.

## User scenarios and testing

### User story 1: a site shows its ontologies with ProntoView (priority P1)

**Acceptance scenarios**:

1. **Given** a host using `ReadOnlyViewer`, **when** a visitor opens it, **then** every view works, no source can be
   changed, and the page links back to the host's own site.
2. **Given** the hosted viewer on Dromopronto, **when** the daily check runs, **then** it holds the page to the checks of
   the release the site serves, and catches a wrong password, a loose script policy, a planted form, an unlabelled demo
   and a missing link home.

### User story 2: show an ontology on a static site (priority P1)

**Acceptance scenarios**:

1. **Given** `prontoview publish OUT --source a=onto.ttl --source d=data.ttl --map d=a`, **when** OUT is served by a plain
   file server, **then** both sources are offered, the data's check finds exactly the planted faults, nothing is kept in
   the browser and the host is asked only for the page, `sources.json` and the two files.
2. **Given** a bad name, a missing file, a mapping onto a source not given or onto data, an unknown kind, a `javascript:`
   home link, no source, a file that is not Turtle or more than 50,000 statements, **then** publishing is refused.

### User story 3: ProntoView's own masthead wherever it runs (priority P2)

**Acceptance scenarios**:

1. **Given** a host that passes its own menu, **then** the page shows only ProntoView's three sites.

### User story 4: a visitor builds an ontology of their own (priority P1, change 059)

**Acceptance scenarios**:

1. **Given** any ProntoView page, hosted or local, **when** a visitor chooses Build your own in the menu or opens the
   address `#build`, **then** the page shows three ways to build one (in this browser, with an AI app, on their own
   computer), downloads of every skill of the page's own release, the install line of that release, and the guides at
   that release, and the host receives no write.
2. **Given** a page whose guide names another release than the package's, a skill with no download, a download of no
   skill, or a guide that is not in the repository, **then** a test fails; and the daily site check fails when the
   skills offered are not those of the release the site serves.

### Edge cases

- The page the server and hosts serve carries no published tag and never asks for `sources.json`.
- A large source needs a host that runs the reading code; publishing is for small ones.

## Requirements

- V-07: A host gives the page a link back to its own site (by default the page one level above the viewer); the page shows it in the masthead. Only a relative or http(s) address becomes a link. Changed by change 067 (19 December 2026, the owner): the ProntoView title in the masthead is also a link to that site, so a click on the title returns there; where the host names no site of its own, the title is not a link.
- V-09 (added by change 014): A host may describe its own site to the page: its brand, its product, the site's sections and the pages of the section the viewer sits in, marking the current one (`ReadOnlyViewer(frame=...)`, `Session(frame=...)`). The page draws them as the site's masthead, so the viewer sits inside the site's navigation. Without a frame the masthead names ProntoView. Only a relative or http(s) address becomes a link, and nothing the host passes becomes markup. Changed by change 028 (12 December 2026, the owner): a host's frame is accepted and no longer drawn. The page is downloaded and run on people's own machines, so its masthead is always ProntoView's own: the brand, which opens a menu of three sites, Dromopronto (https://dromopronto.ai/), Skill-O (https://skill-ontology.ai/) and dromologue.ai (https://dromologue.ai/), and no other site's address. The host's link back to its own site (V-07) stays.
- R-04: The web build is reproducible, carries no token and lists only read-only API paths. A host answers them with `prontoview.hosted.ReadOnlyViewer`, which offers no edit.
- R-06 (added by change 010): The hosted viewer on the Pronto site is ProntoView's acceptance test. Daily, by hand and after each release, a browser opens it and checks that the page answers, that scripts come only from the site, that every source is read-only and no edit path or form exists, that the Calderbank demo is offered, that a search moves the focus to a term other than the one it started on, whose picture and text twin agree and whose labels do not overlap (strengthened by change 011), that no source text becomes markup, and that the console shows no errors. From change 012 it also checks that the Calderbank demo is labelled as a fictional example, that the page links back to the site, that no two labels overlap on the starting view or after a term is dragged, and that every vocabulary opens as a table of terms and definitions. From change 014 it also checks the site's ground (from change 023 its white workspace and orange masthead), that the site's three typefaces load from the site, that the site's navigation surrounds the viewer with the current section marked, and that no link on the page runs script. From change 015 it checks that the demo's rules are listed and said in words, and from change 016 that a visitor can create a vocabulary and add a term while the site receives no write. From change 019 the page is held to the checks of the release it serves, found by matching the served app.js against each release, because a release reaches the site only at Pronto's next deploy. From change 054 the check is always main's, told which release is served, and holds the page only to the checks that release already had; before each step that acts on what a source shows, it waits until nothing the page asked for is in flight and nothing is marked busy, so a page still redrawing is not clicked. From change 080 a host answering 502, 503 or 504, as one being deployed does, is asked again for up to ten minutes at the pause it asks for, both when the served release is found and when the page is opened; any other answer, or a host still unavailable after the wait, fails the check and says what the host answered. Since change 098 a host that takes another release while the check is under way is checked again as that release; a page that fails as the release it still serves has failed.
- H-01 (written by change 031, from change 027): `prontoview publish OUT --source NAME=FILE ...` writes a static site
  into OUT: the page, its script, style and typefaces, each source's Turtle and `sources.json`, naming each source's file,
  title, description and kind and, for data, the source it is mapped onto. The page carries a `prontoview-published` meta
  tag; it reads the files and answers every view in the browser with the code that answers a draft. Changed by changes
  040 to 043: where a source declares questions, facets, start points, pictures or documents, publishing works them out
  with ProntoView's reading code and writes them beside it as `readings/NAME.json`, with each picture and document it
  copies under `files/NAME/` (spec 005 V-24); a source that declares none has no readings file. Since change 082 `--open NAME=data` marks a source to open
  as data (spec 015 D-01), and `sources.json` says so.
- H-02 (written by change 031, from change 027): A published source is read-only: never kept in the browser's storage,
  never changed and never deleted, and a change to one is refused. A visitor can still create or open drafts beside it.
- H-03 (written by change 031, from change 027): The page the local server and hosts serve carries no published tag, so
  it never asks for `sources.json`.
- H-04 (written by change 031, from change 027): Publishing refuses a bad name, a missing file, a mapping onto a source
  not given or onto data, an unknown kind, a home link that is not relative or http(s), no source, a file that is not
  Turtle, and more than 200,000 statements in all (50,000 until change 045, V-17).
- V-17 (added by change 045): The largest site `prontoview publish` allows, 200,000 statements, is published and opened
  in a real browser on every run of the tests, and its first view, a search, a new focus, the table and the check against
  the rules are each held to a budget: 10, 2, 1.5, 4 and 4 seconds. The limit is raised only when this measurement shows
  the larger size within the budgets.

- V-66 (added by change 100): An address may carry a way back to the page the reader came from (`back`) and what the link
  says (`back-label`). It then takes the place of the host's own link (V-07) for that reader: first in the bar, on the title
  and in About, and it is kept as they move. It is followed only where it is relative and, resolved as the browser resolves
  it, is on the page's own origin. One with a scheme, one that starts with two slashes or comes to that once its dots are
  worked out, and one with a backslash, white space, a control character, a quote or an angle bracket, or with a slash, a
  backslash or a control character written in code in its path, is dropped, and the host's own link stands. The label is
  plain text of at most 80 characters, without the marks that turn text round.
- V-67 (added by change 100): The headers a host is given let no page show the view in a frame, unless the host allows pages
  of the view's own origin with `ReadOnlyViewer(framing='same-origin')`; there is no way to allow another site's. The host
  sends `ReadOnlyViewer.headers` with the page. The local server allows none. A published site sends no headers, and any page
  may frame it, as before, unless its publisher sets a limit that its page then keeps itself: `prontoview publish --framing
  none` refuses every frame, and `--framing same-origin` any where a page round it is of another origin.
- V-68 (added by change 100): An address may ask for a compact form (`form=compact`) for a view inside a page of the host's
  own. It leaves out the masthead, the source picker, the search and the panels, and keeps the drawing, a button that turns
  it into its words, the details of the item in focus, which start open, and the list of marked items. It works by keyboard
  and screen reader. The page round it may move it by changing what follows the `#`; moving inside it adds no step to that
  page's history. In a window of its own it shows the way back (V-66).
- V-69 (added by change 103): A host may give the page its own colours, with `ReadOnlyViewer(look={...})` or `prontoview
  publish --look PART=VALUE`: a scheme, `light` or `dark`, which a look always names, and any of the ground, the panels, the
  text, the lines, the bar and the one accent, each as # and six hexadecimal digits. What is left out is ProntoView's own for
  that scheme. Every other colour of the page's surfaces is worked out from these, in every view, so none keeps ProntoView's own
  orange or plum where the host has named a colour other than the bar. A published page, and the page `ReadOnlyViewer.page`
  gives, wear the look from the start. With no look, nothing changes.
- V-70 (added by change 103): A look in which the text, the accent or a status mark is under 4.5:1 on the ground or the panels
  (WCAG 2.2 AA) is refused, with every failing pair, its colours and its contrast named, and nothing is written. So is one
  whose colours are not of the scheme it names, a part that is not one of the six, and a value that is not a plain colour. In
  every look that is taken, each text the page draws meets AA on its ground.
- V-71 (added by change 103): A look changes no colour that carries meaning: those of VOWL 2 and UML, the white sheet everything
  is drawn on, the archetypes, the shades of the heat map, and the marks for what passes and what fails, which are those of
  the scheme. A person who chooses the other theme, or high contrast, has ProntoView's own colours for it.
- H-05 (added by change 059, changed by changes 078 and 093): Every page offers **Build your own** in its menu, two presses away, and at
  the address `#build`. It shows three ways to build a vocabulary, taxonomy or ontology: in this browser, starting
  Create or Open a file from it; with an AI app, with a link to the ontology site
  (`https://ontology.dromologue.ai/downloads/`) for the six ontology skills, which the page does not offer itself, and a
  download of each of ProntoView's own skills (those in `skills/` that `skills/pack.yaml` does not list) as `NAME.zip`
  from the assets of the release the page belongs to; and on the person's computer, with that release's install line and the
  wizard. It links the guides, starting with `docs/introduction.md`, each to its page on ProntoView's own site
  (`https://prontoview.ai/guides/NAME.html`, changed by change 068; it linked the Markdown at the release's
  tag before). Its words are the page's
  own and become no markup; it sends the host nothing. From release 0.24.0 the daily site check holds the hosted page to
  offering the skills of the release it serves, each one there to download; from 0.31.0 it also holds it to offering
  ProntoView's own skill alone and to linking to the ontology site.

### Key entities

- **Web build**: the page, script, style and typefaces, reproducible, listing only read-only paths, with no token.
- **`sources.json`**: the published sources and their mappings.

## Success criteria

- SC-01: the live hosted viewer passes its daily check against the release it serves.
- SC-02: every planted publish setting is refused with nothing written.

## Acceptance

| Requirement | Evidence |
|---|---|
| V-07 | `tests/test_sources.py::test_a_host_is_answered_with_the_table_and_its_own_words_and_a_link_home`; `tests/test_official_site.py::test_a_visitor_opens_the_framework_first_and_then_its_records` (the title links to `../` and a click lands on the front page) and `tests/test_publish.py::test_a_plain_file_server_shows_the_published_sources_and_their_faults` (no home named: the title is no link) (change 067) |
| V-09 | `tests/test_look.py::test_the_menu_is_prontoview_s_own_three_sites_and_a_host_frame_is_not_drawn` (no other address of those sites in the build; a planted host frame not kept) and `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects` |
| R-04 | `tests/test_tools.py::test_the_web_build_is_reproducible_read_only_and_carries_no_token` and `tests/test_server.py::test_a_host_answers_the_web_build_read_only` |
| R-06 | `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects`; `tests/test_served_release.py::test_the_served_build_names_its_release`, `::test_a_build_from_no_release_is_named_as_none` and `::test_the_site_workflow_checks_with_the_served_release`; `tests/test_site.py::test_the_site_check_waits_for_a_slow_site` and `::test_the_site_check_holds_a_release_to_the_checks_it_had` (change 054); `tests/test_served_release.py::test_a_host_being_deployed_is_waited_for`, `::test_a_host_that_stays_unavailable_or_answers_otherwise_fails_and_says_so` (planted: a 404, never waited through) and `::test_the_pause_is_the_hosts_and_bounded`, and `tests/test_site.py::test_the_site_check_waits_for_a_host_being_deployed` (change 080); `.github/workflows/site.yml` runs `tests/site/site.cjs` on the live site; `tests/test_served_release.py::test_a_host_that_takes_a_release_during_the_check_is_checked_as_that_release` (planted: a page that is wrong, never run again until it passes) |
| H-01 | `tests/test_publish.py::test_publish_writes_the_page_the_sources_and_what_names_them` and `::test_a_plain_file_server_shows_the_published_sources_and_their_faults` |
| H-02 | `tests/test_publish.py::test_a_plain_file_server_shows_the_published_sources_and_their_faults` (nothing kept in the browser; only the page, `sources.json` and the files requested) |
| H-03 | `tests/test_publish.py::test_the_page_the_server_serves_never_asks_for_published_sources` |
| H-04 | `tests/test_publish.py::test_publish_refuses_what_the_page_could_not_show` (seven planted settings), `::test_publish_refuses_a_file_that_is_not_turtle` and `::test_publish_refuses_more_statements_than_a_page_can_hold` |
| H-05 | `tests/test_guide.py::test_a_visitor_finds_the_guide_and_builds_an_ontology_in_words` (in the menu, by keyboard and at `#build`; the skills and guides of this release; no write reaches the host), `::test_the_guide_names_this_release_every_skill_and_guides_that_exist` (planted: a release left behind, a skill with no download, a download of no skill, a guide moved away, an ontology skill offered here as well as on the ontology site, the link to that site lost), `::test_the_built_page_carries_the_guide_of_this_release`, `::test_the_release_publishes_the_skills_the_guide_offers` (and no ontology skill); `tests/test_site.py::test_the_site_check_passes_on_a_good_host_and_catches_planted_defects` and `::test_the_site_check_holds_a_release_to_the_checks_it_had` (planted: skills of another release than the one served; a page that does not link to the ontology site) |
| V-17 | `tests/test_published_size.py::test_a_site_of_the_largest_size_opens_within_its_budgets`, `::test_the_limit_is_the_measured_size_and_one_statement_more_is_refused` and `::test_a_budget_that_is_not_met_is_reported` (a planted slow step reported) |
| V-66 | `tests/test_arrival.py::test_a_reader_goes_back_to_the_step_they_came_from` (a label that holds markup and a mark that turns text round) and `::test_a_return_link_that_could_leave_the_site_is_dropped_and_the_hosts_own_stands` (27 planted links) |
| V-67 | `tests/test_arrival.py::test_only_pages_of_the_same_origin_may_frame_a_view_and_only_where_that_is_allowed` (a host, a published site and the local server, each framed by its own origin and by another; a frame of the site's own inside another site's page; a sandboxed frame) and `::test_framing_is_refused_unless_asked_for_and_never_opened_to_another_site` (four planted settings) and `::test_a_published_site_with_no_limit_set_is_framed_as_before` |
| V-68 | `tests/test_arrival.py::test_the_compact_form_is_the_drawing_its_words_and_the_details_by_keyboard` |
| V-69 | `tests/test_host_look.py::test_the_page_wears_the_hosts_colours_whatever_the_device_asks`; `::test_no_surface_keeps_prontoviews_own_orange_or_plum` (the same search names them on a page with no look); `::test_the_look_is_worn_from_the_start_and_only_colours_are_taken_from_it` (planted: an address in place of a colour); `::test_with_no_look_nothing_changes`; `::test_with_no_look_the_page_follows_the_device_in_its_own_colours`; `::test_the_command_publishes_a_look_and_refuses_one_that_cannot_be_read` |
| V-70 | `tests/test_host_look.py::test_a_pair_that_cannot_be_read_is_refused_and_named` (five planted looks, on a host and on a published site); `::test_a_pair_just_under_the_line_is_refused_and_one_just_over_is_taken`; `::test_anything_but_a_scheme_and_plain_colours_is_refused` (ten planted settings); `::test_every_pair_the_page_draws_can_be_read_in_any_look_that_is_taken` (four thousand looks); `::test_every_text_on_every_view_meets_aa_in_a_look` (a planted heading is named) |
| V-71 | `tests/test_host_look.py::test_whatever_is_drawn_is_drawn_on_white`; `::test_what_carries_meaning_is_drawn_as_it_is_without_a_look`; `::test_a_look_names_no_colour_that_carries_meaning`; `::test_a_person_who_chooses_the_other_theme_or_high_contrast_has_prontoviews_own` |
