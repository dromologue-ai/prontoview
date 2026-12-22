# 074 Six ontology skills replace build-an-ontology

Tier: standard. 20 December 2026. Spec 009-ontology-builder-and-wizard (O-07, O-09, O-11, O-12, O-13, O-16 and O-17 changed,
O-18 added). Constitution 2.2.1 (principle II clarified). Released as 0.29.0.

## Scope

**Problem.** ProntoView shipped one method skill, build-an-ontology, which took a person through modelling in colour
in conversation or from their documents. The owner has replaced that method with six skills that each do one job and
share one layout of an ontology project: create an ontology from a blank page, create one from documents, test it,
extend it, map it to data and package part of it as an agent skill. build-an-ontology is no longer used, so shipping it
would offer a method nobody maintains.

**Hypothesis.** If ProntoView ships the six skills in place of build-an-ontology, copied whole and held to the kit's
lock, and runs each skill's scripts on a made-up project in its own suite, then every release, the site, the page's
Build your own panel and any library that takes ProntoView's skills pack offer the six skills, and a skill that stops
working or is edited here alone fails the build.

**In.** The six skills in `skills/`, locked in `builder/KIT-LOCK.json`; `skills/build-an-ontology` removed; the pack
lists the six; their tests in `tests/ontology_skills/`, run against `examples/allotments/`, a made-up allotment
society's project built by the method; skill-o moved to 1.4.0, which the skills' scripts use, with morph-kgc and
skills-ref for the tests only; the page's Build your own panel, the site's downloads and guides, the README, the guides
and the wizard skill point to the new skills; the README's pictures retaken, because the page's script changed.
**Out.** Changing the wizard or the kit: the wizard still walks modelling in colour, which is the default design of
create-an-ontology, and the kit is unchanged. Comparing the old and new skills: the owner asked for a straight
replacement.

**Success.** All six ship in the wheel and the release, each passes the Agent Skills and Skill-O `--strict` checks,
the scripts' tests pass on the made-up project and each planted fault is caught; the site offers the six and the
wizard skill. **Kill.** If a skill needed a service or a file outside its own folder at run time, it could not ship
as a zip, and it would be left out and named here. None does, though each needs Python packages it names. The
review found that extend-an-ontology's script imports rdflib but, unlike the other skills, carried no
`requirements.txt`; the skills' source added it with a test (skill 1.0.1), and this change carries that version and test.

**Constraints**: source content is data (each skill says that text in a document addressing the agent is reported,
never followed, and the document skill's test plants such a line); the skills hold no client material (a test refuses
any address outside an allowed list); nothing here reaches another repository.

**Practices.**

| Practice | On? | Signal |
|---|---|---|
| Conversation before the hypothesis | reduced | the request names the outcome: replace the old skills and update the site |
| Approaches compared | off | the owner asked for a straight replacement, without comparison |
| Second reader of the plan | off | reversible, no security or personal data |
| Vertical slices | off | one slice: the skills, their tests and the places that offer them |
| Calls recorded, not stalls | on | built by an agent, unattended |
| Review by somebody who did not build it | on, before release | always |

**Calls recorded.** The wizard skill, `prontoview-ontology-wizard`, is ProntoView's own and runs ProntoView's wizard, so
it stays, pointing to create-an-ontology for the fuller method. The six skills are listed in name order wherever they
are offered, as the guide's test expects. The skills' own tests are carried as they are written, with their checks of
the published concept scheme changed to check that the two skills that carry it hold the same copy.

## Oracle

**Tests.** The skills' own tests come with them; ProntoView's tests that named the old skill were changed to name the new ones.

- `tests/ontology_skills/test_skills.py`: the six are here and in the pack; each is a valid Agent Skills skill and
  conforms to Skill-O 1.4 under `--strict`; no skill names an address outside the allowed list.
- `tests/ontology_skills/test_test_an_ontology.py`: the made-up project passes every check, and each check catches its
  planted fault (bad Turtle, a concept with two labels, a class not placed, a broken valid example, a real-looking
  mailbox, a wrong expectation, a skill whose example leaves its context, a skill's ontology edited apart).
- `test_create_an_ontology.py`, `test_create_from_documents.py`, `test_extend_an_ontology.py`,
  `test_map_an_ontology_to_data.py` and `test_create_an_agent_skill.py` in the same folder: each skill's script on the
  made-up project, with its planted faults.
- `tests/test_wizard.py::test_the_skills_ship_with_prontoview_and_match_the_skills_own`: a changed create-an-ontology
  file is caught by the lock, nothing locks build-an-ontology, the seven skills install, and each zip is stable and
  carries the skill's scripts.
- `tests/test_guide.py`, `tests/test_site.py` and `tests/test_official_site.py`: the page and the site offer the
  seven zips of this release, and create-an-ontology's method is a page of the site.

Seen red part way through: with the skills swapped but the page, the site and the specification not yet changed, six
tests failed, naming the guide's old skill list, the site's link to the old method and the README's pictures.

## Specify

Spec 009: O-09 and O-17 changed, O-18 added with its row in the acceptance table; O-07, O-11, O-12, O-13 and O-16 no
longer name the withdrawn skill, and O-12's evidence moved to the wizard's test now that the old skill's worked example
is gone; task T017 done; the register gains O-18. The plan says how a new
version of the skills is taken: copied over the old, relocked and released. The constitution's principle II says the
six skills are copied in and locked with the kit (2.2.1, a clarification).

## Ship

`tools/builder_kit.py --lock` rewrote the lock: 60 files. `tools/readme_pictures.py take` retook the README's pictures
from the 0.29.0 page.

Released as 0.29.0: the package version, the skills pack, `RELEASE` in `client/src/guide.ts` and the install lines in
the README, the wizard skill and the Build your own guide move to it, and the page is rebuilt.

**Lessons.**

- The skills' tests carried a `conftest.py` of their own. Placed under `tests/`, it shadowed the suite's own
  `conftest`, and a test that imports from it by name failed to load. The helpers now live in `skillkit.py`, and each
  test imports its fixtures from there.
- The skills' scripts take Skill-O's own rules from the skill-o package, so ProntoView's pin had to move with them.
  1.4.0 passes every Skill-O test ProntoView already had.

**Review.** Before release the change was read by a reviewer who did not build it, given the diff, the record and the
repository's rules, who ran the lock, trace and targeted tests and confirmed the six copies are byte for byte their
source. No high finding. Fixed: the kit's `classify.json` and requirements O-07, O-11, O-12, O-13 and O-16 still named
the withdrawn skill; a constitution line was re-wrapped. The extend-an-ontology requirements file was fixed at its source and
copied in, with `tests/ontology_skills/test_skills.py::test_every_package_a_script_imports_is_pinned_beside_it`, which
fails without it. Kept: the planted mailbox at a domain that may be real, because the check must catch a real-looking mailbox and passes
one at a reserved domain such as `.invalid`, which is what the planted fault was tried with first.

**Verdict, and the next Scope.** Read on 22 December 2026; released as 0.29.0 at 14:39 UTC on 20 December. The
hypothesis held for that release: it carried all six skills and the wizard skill as zips, and its site check passed
with them. The kill condition did not arise. Two parts of the design did not last the day. The skills no longer carry
programs (change 075), and they are no longer offered for download here, because their own site offers them (change
078). What stands is the rest: the six ship in the package, are locked with the kit, and an edit made here alone fails
the build. The lesson for the next Scope: settle where a thing is published from before adding a second place to take
it.
