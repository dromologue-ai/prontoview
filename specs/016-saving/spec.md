# Feature specification: saving in an account

**Folder**: `specs/016-saving/` | **Status**: Active | **Changes**: 090

A draft lives in one browser (spec 008, V-12 and V-55). This feature lets a person sign in to a service that keeps what
they make, save a draft there, and open it on another computer. ProntoView runs no such service. It publishes, in
[docs/saving.md](../../docs/saving.md), what a service must answer; any host may name one that does, and a page whose
host names none offers nothing of this. The **service** is that place. A **key** is what the service gives the page once
the person agrees: OAuth 2's access token and refresh token.

ProntoView's own site names Dromopronto, where people sign in with Claude, Google or GitHub.

## User scenarios and testing

### User story 1: save and come back (priority P1)

A person makes an ontology, chooses to save it, signs in, and opens it the next day on another computer.

**Why this priority**: it is the whole of the feature.

**Independent test**: a real browser against a stand-in for the service, then a second browser that shares nothing with
the first.

**Acceptance scenarios**:

1. **Given** a draft and nobody signed in, **when** the person chooses Sign in to save it, **then** they sign in on the
   service's own page and come back to the draft, which is saved.
2. **Given** a saved draft, **when** the person changes it, **then** the change is saved without being asked for, and
   the page says when.
3. **Given** another browser, **when** the person signs in, **then** the start page lists what they saved and opens it.

### User story 2: nothing is lost (priority P1)

**Acceptance scenarios**:

1. **Given** the ontology was saved from somewhere else since, **when** the person changes the older one, **then** the
   save is refused, both are kept, and the person chooses.
2. **Given** the service does not answer, or has ended the key, **when** the person makes a change, **then** the page says
   that it is not saved in the account, and it is kept in the browser.

## Requirements

- A-01: A host names the service with `prontoview publish --save-to`, `--save-label` and `--save-client`, and may say how
  people sign in there with `--save-ways`. An address that is not a plain `https` one is refused, except on the person's
  own computer. A page whose host names no service offers no signing in and no saving.
- A-02: Until the person chooses to sign in, the page asks the service for nothing. Making, opening, editing and
  downloading need no account.
- A-03: Signing in is OAuth 2's authorisation code flow with PKCE, on the service's own page. The page finds the service's
  addresses from its metadata, takes an answer only to a request that this tab made and from the issuer it asked, removes the
  answer from its own address at once, and never sees a password. It keeps one key, for one service. Sign out
  forgets the key and asks the service to end it. A sign-in that fails says why, and nobody is signed in.
- A-04: A person who is signed in can save a draft, see on the start page what they saved, open it and, on a second press,
  delete it. A draft that is also in the account is listed once. Deleting from the account leaves the browser's copy, and
  deleting the browser's copy leaves the account's. Data mapped onto an ontology is not saved, and the page says so.
- A-05: The browser keeps every change first. A draft that has been saved is saved again after each change. The page says
  when it was last saved, or that it was not and why. Each save names the revision it was made from; where the account
  holds another, nothing is written over, and the person keeps both or opens the account's. A draft with no change of its
  own takes in what was saved from elsewhere when it is opened.
- A-06: A page that can hold a key carries its own Content Security Policy: it runs no script but its host's and speaks to
  no address but its host's and the service's.
- A-07: Where saving is offered, the page and ProntoView's own site say what is stored: a copy of what a signed-in person
  saves, in their account at the named service, until they delete it. They say that work not saved there is kept only in the
  browser. Nowhere do they say that a person's work never leaves it.

## Success criteria

- SC-01: A person with a draft open has it saved in an account after one choice on the page, not counting the steps on the
  service's own page.
- SC-02: No sequence of changes in two browsers loses a statement that either page said was kept.

## Acceptance

| Requirement | Evidence |
|---|---|
| A-01 | `tests/test_saving.py::test_a_host_names_where_people_save_and_the_page_is_sealed_to_it`, `::test_a_service_that_cannot_be_trusted_is_refused` (planted: each part missing, plain http, an address that would add to the page's policy or markup) |
| A-02 | `tests/test_saving.py::test_nothing_is_asked_of_the_service_before_the_person_signs_in` |
| A-03 | `tests/test_saving.py::test_signing_in_is_held_to_the_standard_and_leaves_no_code_behind` (planted: the person refuses, an answer from another issuer, an answer nobody asked for), `::test_deleting_and_signing_out_leave_the_drafts_in_the_browser` |
| A-04 | `tests/test_saving.py::test_what_is_saved_is_kept_up_to_date_and_opens_elsewhere`, `::test_deleting_and_signing_out_leave_the_drafts_in_the_browser` |
| A-05 | `tests/test_saving.py::test_a_change_made_elsewhere_is_never_written_over`, `::test_a_save_that_fails_says_so_and_loses_nothing` (planted: the service down, the key ended elsewhere) |
| A-06 | `tests/test_saving.py::test_the_page_can_speak_to_nobody_else` (planted: a request to a third address) |
| A-07 | `tests/test_saving.py::test_the_page_says_what_is_stored_and_where`, `tests/test_official_site.py::test_the_site_says_what_it_stores` (planted: the two sentences it replaced) |
