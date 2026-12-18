# 063 Call them annotations

Tier: small. 18 December 2026. Spec 005-views-and-layout (V-36 changed; the term Annotation defined; task T024). Released as 0.25.4.

## Scope

Change 053 let a person give any term their own colour, tags and a note, and called these the person's "marks". The word reads oddly in the page: the menu offered **Download my marks**, and the form's button said **Keep my marks**. The ordinary word for notes a reader adds to a text for themselves is annotations, so the page now uses it wherever it names them: **Download my annotations** in the menu, **Keep my annotations** under the form, "Your annotations are kept in ..." for where they are kept, "Annotations on terms no longer in the source" in the tags panel, and the reasons the server gives when it refuses one.

Only words people read change. The personal file (`<stem>.prontoview.json`), its keys and the `marks` field of `POST api/personal` stay as they are, so every file written by an earlier release is read as before and nothing that calls the local server needs to change. The review marks of a draft under review, which say what is only proposed, are a different thing and keep their name.

Would be wrong if: any label, button, status line or accessible name in the page still called a person's colours, tags and notes marks; or a personal file written by 0.25.3 were no longer read.

Builds on: change 053. Extends: `client/src/personal.ts`, `client/src/main.ts`, `src/prontoview/server.py`, `src/prontoview/personal.py`, `README.md`.

## Oracle

- `tests/test_personal.py::test_on_a_read_only_host_marks_are_kept_in_the_browser` now reads the menu's download item, which must say Download my annotations, and every line of the page's text and every accessible name and title, with each folded section opened, none of which may call them marks. Planted defects: putting back **Download my marks** fails on the menu item; putting back **Keep my marks** alone fails on the page's words, once the folded form is opened. The first version of the check missed it because the form is folded after a reload, which is why the check now opens every folded section first. "Mark" as a verb, as the diagram key's "∪, ∩ and ¬ mark union", is not refused.
- `::test_a_mark_that_cannot_be_kept_is_refused_and_nothing_is_written` and the two tests of where they are kept check the new words in the server's refusals and the page's status line.
- The other tests of `tests/test_personal.py` are unchanged and still pass, which shows the file and the API kept their form.

## Specify

Spec 005: V-36 says the page calls them annotations; Annotation is defined among the key entities; the acceptance row of V-36 names the check above; the scenarios and V-37, V-38, V-49 use the word; task T024.

## Ship

Released as 0.25.4, a patch: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in the README, the wizard skill and the Build your own guide move to it. `npm run build` rebuilt the page. The whole suite was run before pushing.

## Lessons

- A check of the words on a page reads only what is shown; a word inside a folded section is invisible to it. A check of wording opens every folded section first.
