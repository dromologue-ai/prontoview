# Feature specification: proposing changes through GitHub

**Folder**: `specs/014-github-proposals/` | **Status**: Active | **Changes**: 083, 084

Many ontologies are kept in a GitHub repository that belongs to somebody else. This feature lets a person sign in with
GitHub, open the Turtle or N-Triples files of such a repository, edit them with the forms ProntoView already has (spec
008), and send the change to the ontology's owner to review. The change is a **pull request**: GitHub's way of asking an owner
to take a change, which the owner reads, discusses, accepts or declines. A **fork** is a person's own copy of a
repository on GitHub, from which they can propose a change to a repository they may not write to. A **working copy** is
the file as ProntoView holds it on the person's computer while they edit it.

It works where ProntoView runs on the person's own computer. A hosted or published view stays read-only (constitution,
principle VII) and offers none of it.

## User scenarios and testing

### User story 1: sign in with GitHub (priority P1)

A person presses Open from GitHub, reads a short code, types it into GitHub's own page and comes back signed in.

**Why this priority**: nothing else can be done without it.

**Independent test**: sign in against a stand-in for GitHub, and look for the token in every answer and file.

**Acceptance scenarios**:

1. **Given** nobody is signed in, **when** the person signs in, **then** the page shows a code and a link to GitHub's
   page, and says who is signed in once GitHub agrees.
2. **Given** the person refuses, the code expires, or GitHub names a sign-in page that is not its own, **then** the page
   says so and nobody is signed in.

### User story 2: open an ontology and edit it (priority P1)

**Acceptance scenarios**:

1. **Given** a repository's name or address, **when** the person finds its ontologies, **then** the Turtle and N-Triples
   files of the branch are listed, and choosing one opens it as a source that every form can edit.
2. **Given** a change made yesterday and not submitted, **when** the file is opened again, **then** the change is there.
3. **Given** a file of another kind, a path that leaves the repository or a file that cannot be read, **then** it is
   refused.

### User story 3: submit the change to the owner (priority P1)

**Acceptance scenarios**:

1. **Given** a repository the person may not write to, **when** they submit, **then** a pull request is opened from their
   fork, and it differs from the owner's file only where they changed it.
2. **Given** a repository they may write to, **when** they submit, **then** the pull request comes from a new branch in
   it, and no branch that was there before is written to.
3. **Given** the owner asks for more, **when** the person edits and submits again, **then** the change joins the same
   pull request.
4. **Given** GitHub refuses any step, **then** its words are shown, no empty branch is left, and the person's change is
   still in their working copy.

### User story 4: change several files at once (priority P2)

An ontology's terms, its rules and its example records are often in separate files, and a change to one needs a change to
the others.

**Acceptance scenarios**:

1. **Given** changes to several files of one branch, **when** the person submits from any of them, **then** all of them go
   to the owner in one pull request, as one commit.
2. **Given** the same, **when** the person unticks a file, **then** it is not sent and its change is kept.
3. **Given** an open pull request with one file, **when** the person changes a second and submits, **then** it joins that
   pull request, unless they ask for a new one.

### Edge cases

- The files were opened at different times: the pull request starts from a version at which each is as the person read it.
  Where the owner's changes leave no such version, it is refused, and the files can be sent one at a time.
- Somebody else has changed a file on the pull request's branch: a further submission that would undo that is refused.

- The owner's file has moved on since it was opened: the page says so, and the pull request starts from the commit that
  was read, so GitHub itself tells the owner of a clash.
- The file names itself with a relative address, such as `<>`: it stays relative, and no folder of the person's computer
  is ever named in what is sent.
- An organisation that does not allow the app to open a pull request: the change is on the person's branch and the page
  links to GitHub's own page for opening it.

## Requirements

- G-01: Open from GitHub, in the page's menu, signs a person in by GitHub's device flow: it shows the code to type and a
  link to GitHub's own page, asks GitHub no more often than GitHub allows, and says who is signed in or why nobody is. It
  needs a public client ID and no secret. It asks for public repositories only, unless the person chooses to include
  private ones. A token in the environment variable `PRONTOVIEW_GITHUB_TOKEN` signs in without the page, and
  `--github-client` or `PRONTOVIEW_GITHUB_CLIENT` names another app. ProntoView makes no call to GitHub before the person
  opens the panel, or a source that came from GitHub.
- G-02: The token is held in the server's memory only. It is written to no file, given to no page and sent to no host but
  GitHub's API; a redirect to another host is refused. It is forgotten on Sign out, when GitHub no longer accepts it, and
  when ProntoView stops.
- G-03: The person chooses one of their repositories, or gives any repository's name or address, with a branch if they
  want one other than the main one, and is shown the Turtle and N-Triples files in it. Only such a file, by a path
  inside the repository, can be opened.
- G-04: A file opened from GitHub is a working copy in ProntoView's cache, with the original beside it and the commit it
  was read at. It is a source like any other and is edited, with history and undo, by the forms and checks of spec 008;
  it needs no `--edit`, since it is no file of the person's own. A working copy that holds a change is kept when
  ProntoView stops and carried on with when the file is opened again. The person can throw the change away, on a second
  press.
- G-05: A change is written into the owner's own text: a statement removed is taken out where it stands, one added is
  put after the last about the same subject, and every other character, comments included, stays as it was. What is sent
  is read back first and must say exactly what the working copy says. A text that cannot be followed is sent in
  ProntoView's normal form instead, and the page and the pull request both say so. Nothing sent names a folder of the
  person's computer.
- G-06: Before anything is sent, the page shows, for each file, the lines that will change, as text; how many statements
  are added and removed; and whether the owner's file has changed since it was opened. It says where the change will go and
  who can read it. What is sent is what was shown: a file changed since then is refused until it is looked at again.
  Looking sends nothing to the repository.
- G-07: Submit takes a title and an optional explanation and opens a pull request to the branch the file was opened from.
  It comes from a new branch, `prontoview/...`, in the repository when the person may write to it and otherwise in their
  fork, which is made if they have none. No branch that existed before is written to, and ProntoView merges nothing. A
  refusal is shown in GitHub's words, and the working copy keeps the change. When only the last step is refused, the
  page links to where the person can open the pull request on GitHub.
- G-08: While the pull request is open, a further submission is one more commit on it. Once it is closed, a further
  submission opens a new one. Once it is merged and nothing more was changed, opening the file starts from the owner's
  file as it now is.
- G-09: None of this exists on a read-only session, a hosted build or a published view. Locally, each step that changes
  anything is taken only from ProntoView's own page, with its session token (S-02).
- G-10: The changed files of one branch of one repository go together in one pull request, in one commit, whichever of
  them the person submits from; that includes a changed copy kept from before and not open now. The person can untick any
  of them. A file not yet submitted joins the pull request already open for that branch, or goes in a new one when the
  person chooses. A file in another open pull request stays with that one; a change the owner has taken is not sent
  again, and one the owner declined goes again only if ticked. The branch starts at a commit where every file is as the
  person read it, and somebody else's change to a file is never undone: where either cannot be kept, nothing is sent and
  the page says why. A file that cannot be written holds up no other.

### Key entities

- **Working copy**: the repository, branch, path and commit a file was read from, the original, the edited file, and the
  proposal it was last sent in.
- **Proposal**: the pull request's number and address, and the branch it comes from.

## Success criteria

- SC-01: One label added to a commented file changes two lines of it and no other.
- SC-02: Every editable Turtle file in this repository, with statements added and removed at random, is followed in its own text.
- SC-03: The token appears in no answer to the page and in no file.

## Acceptance

| Requirement | Evidence |
|---|---|
| G-01 | `tests/test_github.py::test_signing_in_shows_a_code_and_keeps_the_token_in_memory_only`, `::test_a_sign_in_that_fails_says_why_and_leaves_nobody_signed_in`, `::test_slow_down_is_obeyed_and_private_repositories_are_asked_for_only_when_chosen`, `::test_without_a_client_id_or_with_a_false_page_there_is_no_sign_in` (a planted sign-in page that is not GitHub's) and `::test_a_person_signs_in_edits_and_submits_in_the_page` (a real browser). `Manual:` one sign-in with GitHub itself, since no test may hold a person's account |
| G-02 | `tests/test_github.py::test_signing_in_shows_a_code_and_keeps_the_token_in_memory_only`, `::test_a_token_from_the_environment_signs_in_and_one_no_longer_good_is_forgotten` and `::test_a_redirect_never_carries_the_token_elsewhere` (planted redirects) |
| G-03 | `tests/test_github.py::test_the_files_offered_are_the_ones_that_can_be_edited`, `::test_a_repository_is_named_or_pasted` and `::test_a_name_that_is_no_repository_is_refused` |
| G-04 | `tests/test_github.py::test_edits_outlive_a_restart_and_can_be_thrown_away` |
| G-05 | `tests/test_patch.py::test_only_the_changed_lines_differ_and_comments_stay`, `::test_the_file_named_by_itself_stays_relative_and_no_local_folder_is_named`, `::test_a_text_that_cannot_be_followed_is_written_whole_and_said_to_be` (a planted patch that loses a statement) and `::test_random_changes_to_real_files_are_followed_exactly` |
| G-06 | `tests/test_github.py::test_a_change_goes_to_the_owner_from_a_fork_and_shows_only_what_changed` and `::test_the_owners_newer_file_is_said_and_the_change_starts_from_the_one_read` |
| G-07 | `tests/test_github.py::test_a_change_goes_to_the_owner_from_a_fork_and_shows_only_what_changed`, `::test_a_person_who_may_write_gets_a_branch_and_never_the_owners_branch` and `::test_a_refusal_is_shown_in_githubs_words_and_leaves_no_empty_branch` (a planted refusal at each step) |
| G-08 | `tests/test_github.py::test_more_edits_join_the_open_pull_request_and_a_merged_one_is_finished` |
| G-09 | `tests/test_github.py::test_a_read_only_view_has_no_github_and_a_change_needs_the_pages_token` |
| G-10 | `tests/test_github.py::test_every_changed_file_goes_in_one_pull_request_as_one_commit`, `::test_a_file_left_out_stays_and_joins_the_open_pull_request_or_starts_another`, `::test_files_of_other_places_and_finished_changes_are_not_sent_along` (planted files that must stay behind), `::test_files_read_at_different_times_start_from_a_version_that_fits_them_all`, `::test_somebody_elses_commit_on_the_pull_request_is_never_undone` (a planted commit), `::test_a_file_that_cannot_be_sent_holds_up_no_other_and_a_mode_is_kept` and `::test_a_person_signs_in_edits_and_submits_in_the_page` |
