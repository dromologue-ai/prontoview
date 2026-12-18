# 059 Build your own

Tier: medium. 18 December 2026. Specs 011-hosted-and-published-views (H-05 added) and 008-editing (V-43 added). Released as 0.24.0.

## Scope

Makes true that a visitor to any ProntoView page, on a hosted site as well as locally, finds how to build a vocabulary, taxonomy or ontology of their own, can build one in plain words, and can download the skills and follow a guide to build one with an AI app or on their own computer.

- **The gap.** A visitor could already create and edit drafts in the browser (change 016), but Create sat inside the menu, nothing on the page said what else was possible, the skills were reachable only from the README or a release's assets, and linking two classes needed identifiers typed by hand through Add a statement.
- **Build your own.** A button beside the menu, in sight without opening it, and the address `#build`, open a panel with three ways: in this browser (Create and Open a file, with the steps), with an AI app (a download of each skill as `NAME.zip` from the assets of the release the page belongs to, and what to ask), and on your computer (that release's install line and the wizard). It links the guides at that release's tag. The skills come from GitHub's release assets rather than the host, so every host offers them without serving more files.
- **Links and details in words.** A class that the person can change offers Link it to another class (what the link says, and the class it leads to, made if none has that name) and Give it a detail (a name and a kind). Each adds an object or datatype property with its domain and range, in one change that can be undone.
- **The guide.** `docs/build-your-own.md` walks a newcomer through the three ways, and the README points to it.
- **The live check.** From 0.24.0 the daily site check opens Build your own and holds the hosted page to offering the skills of the release it serves, each one there to download.

Would be wrong if: the page offered the skills of another release than its own, a skill in `skills/` had no download, a guide link pointed at a file not in the repository, the host received a write, or a link to a class named in another case made a second class.

Builds on: drafts in the browser (change 016), the release's skill zips (change 024), the site check's release gates (change 054). Extends: `client/src/main.ts`, `client/src/guide.ts` (new), `src/prontoview/static/app.css`, `docs/build-your-own.md` (new), `README.md`, `tests/site/site.cjs`, specs 008 and 011.

## Oracle

- `tests/test_guide.py::test_a_visitor_finds_the_guide_and_builds_an_ontology_in_words` (Playwright, `tests/browser/guide.cjs`): on a read-only host, `#build` opens the guide; the button is visible and works by keyboard; the three ways and the guides are shown; the skill links are this release's assets for every skill; from the guide the visitor creates an ontology, adds Shift, links it to Volunteer (made), gives it a start date, links it again to "volunteer" (found, not made twice), and the downloaded Turtle holds exactly those statements. The host sees no request but GETs, and the console no error.
- `::test_the_guide_names_this_release_every_skill_and_guides_that_exist`, with planted defects: the release left at an old number, a new skill with no download, a download of a skill that does not exist, and a guide moved away. Each is found with its own words.
- `::test_the_built_page_carries_the_guide_of_this_release` and `::test_the_release_publishes_the_skills_the_guide_offers`.
- `tests/test_site.py`: the good host's check sees this release's skills; `::test_the_site_check_holds_a_release_to_the_checks_it_had` plants a site said to serve another release, and the check fails with "Build your own offers the skills of the release the site serves".
- `tests/test_workflows.py::test_the_install_line_names_this_release_not_main` now also reads `docs/build-your-own.md`.

## Specify

Spec 011: user story 4, H-05 with its acceptance row, plan and task T014. Spec 008: V-43 with its acceptance row and task T125. The register in `specs/README.md` lists both.

## Ship

Released as 0.24.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts`, and the install lines in the README, the wizard skill and the new guide move to it. After the release, the site's viewer release workflow must take it before the daily check holds the live page to H-05.
