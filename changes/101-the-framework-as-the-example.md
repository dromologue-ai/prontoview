# 101 The framework as the example

Tier: small. 29 December 2026. Spec 012-releases-and-ci (R-14 changed). Released as 0.48.0.

## Scope

**Problem.** ProntoView's site opened first on the Dromologue practices (change 085). That example mixed two things: a
framework of terms, and one application of it, with skills, runs, holds and 120 records of disciplines and practices. A
visitor could not tell which terms were the framework and which belonged to the one use of it. It was also a second
ontology under the Dromologue name, kept here, beside the one Dromologue publishes at https://ontology.dromologue.ai/.

**Hypothesis.** If the viewer opens instead on the Dromologue ontology alone, a framework with no business in it, then
a visitor sees a simple, abstract example: the six top concepts every ontology sits under, the method's vocabulary, and
the Operators core, which says who may act and on what authority. An ontology of one business belongs in a worked
example of the framework in use, not in the framework.

**In.** The first example is the three files the ontology skills already carry (`skills/create-an-ontology/references/`:
`dromologue.ttl`, `method.ttl` and `operators.ttl`), joined with nothing added, in the viewer and on the Downloads page
as `dromologue.ttl`; `examples/practices/` removed from the site and this repository. **Out.** The tool library, which
stays second and is labelled as a made-up example; the wording of the framework itself, which belongs to its publisher
and reaches ProntoView through the check of change 075.

**Would be wrong if**: ProntoView kept a copy of the framework that could drift from the published one; the example
declared a term outside the framework's own addresses; a statement were lost between the files and the site; or any
file of the site still named a term of the example it replaced.

**Builds on**: change 075 (every release carries the ontology skills as last published, so the example follows the
framework with no step of its own), changes 066, 076 and 085 (one source for each example), and the start points of
spec 013.

## Oracle

In `tests/test_official_site.py`. `test_the_first_example_is_the_framework_whole_and_nothing_else`: the download is the
three files byte for byte, the viewer's source holds their every statement, the six top concepts are there, every term
declared has an address of the framework, and no file of the site names the practices' namespace (planted: the
Operators core left out; a class of one particular business declared beside the framework, which the check names).
`test_a_visitor_opens_the_framework_first_and_then_its_records`: in a real browser the viewer opens on the Dromologue
ontology, on a class the framework declares, with the framework's fixed answers behind the Data switch, counted from the
files and not written into the test, so a new version of the framework needs no change here.

## Specify

R-14 names the new example and says where it comes from. Its acceptance row names the new tests; V-07 and V-52 name
the browser test by its new name.

## Ship

`tools/official_site.py` joins the three files where it joined the practices' four. The kit's archetypes are no longer
joined in, because the framework names its archetypes itself, in its method vocabulary. The framework names no place to
start (`void:exampleResource`), and nothing is added to it to give one, so the viewer opens on the first of its
classes; its concepts are what the first diagram shows.

The introduction's last section describes the new example.

The ontology skills are taken as last published (`tools/ontology_skills.py update`): create-an-ontology 1.3.0,
extend-an-ontology 1.3.0, create-an-agent-skill 1.3.0 and test-an-ontology 2.0.0. With them come the framework's scheme
1.1.1, method vocabulary 1.1.1 and Operators core 1.1.0, whose definitions and examples name no particular business. The
example needed no change to follow them. The version moves to 0.48.0 in the package, the skills pack, the page and the
install lines.

**Lesson.** An example that a product shows first is read as the pattern to follow. One that mixes a framework with a
use of it teaches the mixture. The check that every declared term has an address of the framework keeps the two apart.

**Verdict.** Read on 31 December 2026; released as 0.48.0 at 16:46 UTC on 29 December. What the change had to guard against
has not happened: the release's 760 tests passed, and its check of https://prontoview.ai/ found the site serving 0.48.0
with no problem. The 39 tests of `tests/test_official_site.py` pass again on the main branch: the first example is
the framework's three files whole, with no term from outside it, and a browser opens on it. No issue has been reported.
Whether a visitor finds it a simpler example than the one before has not been observed.
