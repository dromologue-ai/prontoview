# 090 Save in an account

Tier: large. 28 December 2026. Spec 016-saving (new: A-01 to A-07); 008-editing (V-12 modified), 012-releases-and-ci (R-19
modified). Constitution 2.4.0. Released as 0.39.0.

## Scope

**Problem.** What a person makes on the site is kept in one browser. On another computer, or once that browser's data is
cleared, it is gone. The owner asked on 28 December 2026 that people be able to save their ontologies, come back to them,
and sign in with accounts they already have.

**Hypothesis.** If the page can sign a person in to a service that its host names, and save there after each change, a
person can carry on with their work anywhere, and a site stays static.

**Would be wrong if**: anything left the browser before the person signed in; a change made in one place wrote over one made
in another; the page said that something was saved when it was not; or the key opened more than the saved ontologies.

**Builds on**: changes 087 (drafts) and 089 (the start page).

## Oracle

`tests/browser/saving.cjs`, against `tests/saving_stand_in.py`, judged by `tests/test_saving.py`, as the evidence of A-01
to A-06 lists. The stand-in checks each part of the sign-in and refuses a second use of a code.

## Specify

A-01 to A-07. V-12 said that a draft is never sent anywhere; it is now never sent unless the person signs in and saves it.
R-19 adds the site's client document and its link to what was saved. Principle VII of the constitution is amended, on the
owner's request above: a hosted page may save a person's own drafts to a service the host names, once they sign in. The
host itself still receives only GETs.

## Ship

`client/src/account.ts`, `client/src/saving.ts`, `prontoview publish --save-to` and its companions, and `docs/saving.md`, which any
service can follow. The site names Dromopronto.

Lessons. A page left while its key was being renewed lost the new one, and the next page was signed out: the stand-in ended
the old refresh token at once. The page cannot prevent this, so the document asks services to accept the old one for some
seconds. A new draft can take the name of one deleted, so a name alone must not decide which saved ontology a draft is:
the tie is now cut whenever a draft is made or deleted. The address of the account opened it only on a page not yet open;
a run against a real service found it, and the browser test now goes there from an open draft. The front page, a guide and
two panels still told people that their work never left the browser, or put that promise first. Words that promise what is
kept are part of a feature that changes it: A-07 now holds them, and a test looks for the old sentences.

**Verdict.** Read on 30 December 2026; released as 0.39.0 at 13:12 UTC on 28 December. The hypothesis held as far as
its tests reach. The release's 565 tests passed, and the 18 tests of `tests/test_saving.py` pass again on the main
branch at 0.48.0: nothing is sent before a person signs in, a change made in one place does not write over one made in
another, and the page says that something is saved only when it is. The one fault that the stand-in missed, an
account's address that did not open from an open draft, was found against a real service and mended before the
release. No issue has been reported. A person carrying on with their own work on a second computer has not been
observed; that is what remains to be learnt.
