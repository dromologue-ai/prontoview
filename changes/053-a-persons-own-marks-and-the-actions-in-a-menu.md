# 053 A person's own marks, a kept layout, and the actions in one menu

Tier: medium. 17 December 2026. Spec 005-views-and-layout (V-36 to V-39 added, user story 7, task T019). Released as 0.21.0.

## Scope

Makes true that a person can make a source their own without changing it: give any term a colour, tags and a note, and have the picture keep the terms they moved. It also makes the heading of the page cleaner by putting its actions in one menu.

- **Marks beside the source, never in it.** The marks are kept in a JSON file beside the source: `clinic.ttl` has `clinic.prontoview.json`. Each term's marks are keyed by its IRI and keep the label they were made under. The file names its kind and version (`"prontoview": "personal"`, `"version": 1`). The source is never written, so the ontology stays exactly as its authors wrote it and the marks can be kept, shared or put under version control apart from it. A personal file is never read as a source, even when it lies in a folder opened as one, since `.json` is otherwise read as JSON-LD.
- **Tolerant of change.** When a term leaves the source, its marks are kept and listed as being on a term no longer in the source, with a Forget button. A damaged mark, such as a colour mended badly by hand, drops only itself. Keys this version does not know are kept when the file is written again, and a file of a later version is read and never written, so nothing a newer ProntoView wrote is lost.
- **Checked like any change.** `GET api/personal` and `POST api/personal` are served by the local server only, behind the same token and same-origin checks as every edit. A colour must be `#` and six hexadecimal digits; a term takes at most 20 tags of at most 40 characters and a note of at most 4,000; control characters and unknown marks are refused; and a file of that name that is not a personal file is refused and left as it is. The file is written whole beside itself and moved into place, so no reader sees half of it. A read-only session writes nothing, and a host's read-only build has no path for marks.
- **In the page.** The detail panel says a term's marks in words, with a swatch beside the colour, and a folded form sets them. The picture marks the term with its colour and the text twin says the colour and the tags, so nothing depends on seeing colour. The tags are listed with their counts above the hierarchy, and each lists the terms that carry it. A note is set as text and never as markup.
- **A kept layout.** The terms a person moves in the picture are kept for each focus, as fractions of the picture's width and height, so they land in the same place in a window of another size; Reset layout forgets them. The view a person last chose for a source is kept too, and the source opens in it. This closes the open task "Remember a dragged layout between visits".
- **Where the server cannot write.** On a read-only or published view, for a draft, and for a source read through an authoring service, the marks are kept in the person's browser in the same form. **Download my marks** saves them as the same file, to place beside the source.
- **The actions in one menu.** Create, Open a file, Map a data file, Download as Turtle, Delete this draft, Download my marks and High contrast sit in one **Menu** beside the title. It opens as a list, and closes with Escape, a click outside it, or a choice; deleting a draft keeps it open for the second press. The bar below keeps only the source, search and the views.
- **The pressed view.** A page opened at an address that names no view now shows the picture's button as pressed; before, no view button was pressed until one was chosen.

Would be wrong if: a mark changed the source in any way; a personal file was read as statements; a mark on a term that left the source was lost; a refused mark, or a file that is not ours, was written; a read-only view wrote to disk or sent anything but GETs; a moved term was not where it was left; or an action was no longer reachable by keyboard.

Builds on: changes 011 and 012 (the radial layout and dragging), 016 (drafts in the browser), 039 (addresses). Extends: `src/prontoview/personal.py` (new), `server.py`, `index.py`, `client/src/personal.ts` (new), `ring.ts`, `main.ts`, `src/prontoview/static/`, `README.md`.

## Oracle

- `tests/test_personal.py::test_marks_are_kept_beside_the_source_and_never_in_it`: a colour, tags and a note on Room kept in `clinic.prontoview.json`, the colour folded to lower case and a repeated tag dropped; the tags counted; clearing every mark removes the entry; the source byte for byte unchanged.
- `::test_a_mark_on_a_term_that_has_gone_is_kept_and_said_to_be_absent`: Room removed from the source is listed absent with its note kept; forgetting it twice is refused.
- `::test_a_mark_that_cannot_be_kept_is_refused_and_nothing_is_written`: seven planted marks, each refused with its reason, and no file made.
- `::test_a_note_is_kept_as_text_and_never_as_markup` and `::test_a_file_of_the_same_name_that_is_not_ours_is_never_written_over`.
- `::test_a_later_version_is_read_and_never_written_and_unknown_keys_are_kept`: a damaged colour dropped alone, an unknown key kept, and a version 2 file read and left byte for byte.
- `::test_the_layout_is_kept_and_checked`: a view and a moved term kept; five planted layouts refused.
- `::test_a_read_only_view_keeps_no_marks_on_disk` and `::test_a_folder_opened_as_a_source_does_not_read_marks_as_statements` (an ordinary JSON-LD file beside it is still read).
- `::test_a_person_marks_terms_in_the_page` (browser, `tests/browser/personal.cjs`): the menu closed, then opened with its actions; the marks set, said in words and in the twin, the ring in the colour, the note not markup, the tags listed; a dragged term where it was left after a reload, with the picture pressed.
- `::test_on_a_read_only_host_marks_are_kept_in_the_browser` (browser, `tests/browser/personal-hosted.cjs`): marks kept across a reload and downloaded as `clinic.prontoview.json`; the host received only GETs.
- The page tests that pressed the actions directly (`drafts.cjs`, `vocab.cjs`, `layers.cjs`) open the menu first; the site check opens it when the host's release has one, and leaves the personal form out of its count of edit forms, since a visitor's marks change nothing on the host.

## Specify

Spec 005: user story 7, V-36 to V-39 with their acceptance rows, the personal file as a key entity, two edge cases, the design in `plan.md`, task T019, and the open task closed; the register lists the new IDs.

## Ship

`npm run build` rebuilt the page. The whole suite passed before pushing. Released as 0.21.0: the package version, the skills pack and the install lines move to it.
