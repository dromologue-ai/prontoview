"""Every source is shown as a taxonomy of its terms, concepts and classes (change 049, spec 005 V-28 to V-31): the concepts
a source declares, from broad to narrow, with the classes that fall into each, by arc:inGroup or dcterms:subject, directly
or through a superclass; and, for a source that declares no concept, a taxonomy inferred from its distinct terms, which a
person can describe and give synonyms to."""
import json
import os
from pathlib import Path
import subprocess
import threading

import pyoxigraph as ox
import pytest

from prontoview import index, views
from prontoview.hosted import ReadOnlyViewer
from prontoview.server import Session, make_server
from test_page import HERE, node_playwright

FIXTURES = Path(__file__).resolve().parent / 'taxonomy'
CLINIC = 'https://example.org/clinic#'
BOOK = 'https://example.org/bookings#'
SKOS = 'http://www.w3.org/2004/02/skos/core#'


def opened(path, tmp_path):
    return index.open_source(path, tmp_path / 'cache')


def labels(items):
    return [i['label'] for i in items]


def test_a_declared_taxonomy_holds_its_concepts_and_the_classes_in_them(tmp_path):
    ix = opened(FIXTURES / 'clinic.ttl', tmp_path)
    # The vocabulary reads scheme, concept, narrower concept and the classes in them as one outline; the hierarchy holds
    # the classes alone, every class shown (changes 056 and 060); the links are listed apart.
    assert labels(views.roots(ix, section='vocabulary')['items']) == ['Groupings']
    assert labels(views.roots(ix)['items']) == ['Scanner', 'Appointment', 'Clinician', 'Room']
    assert labels(views.roots(ix, section='links')['items']) == ['at room', 'note']
    assert labels(views.children(ix, CLINIC + 'Groupings', section='vocabulary')['items']) == ['Resources']
    assert labels(views.children(ix, CLINIC + 'Resources', section='vocabulary')['items']) == ['Clinician', 'Equipment', 'Room']
    assert labels(views.children(ix, CLINIC + 'Equipment', section='vocabulary')['items']) == ['Scanner']
    assert labels(views.children(ix, CLINIC + 'Scanner', section='hierarchy')['items']) == ['MRI scanner']
    assert labels(views.children(ix, CLINIC + 'Resources', section='hierarchy')['items']) == []
    told = views.taxonomy(ix)
    assert told['declared'] and told['counts'] == {'schemes': 1, 'concepts': 2, 'classes': 5, 'grouped': 4, 'ungrouped': 1}
    concepts = {c['label']: c for c in told['concepts']['items']}
    assert labels(concepts['Resources']['classes']['items']) == ['Clinician', 'Room']
    assert labels(concepts['Equipment']['broader']) == ['Resources'] and labels(concepts['Equipment']['schemes']) == ['Groupings']
    assert concepts['Equipment']['classes']['total'] == 2   # the scanner and, through it, the MRI scanner
    assert labels(told['ungrouped']['items']) == ['Appointment']
    # A subclass falls into its superclass's concept, and says through which class.
    place = views.detail(ix, CLINIC + 'MriScanner')['taxonomy']
    assert place['concepts'] == [{'iri': CLINIC + 'Equipment', 'label': 'Equipment', 'through': {'iri': CLINIC + 'Scanner', 'label': 'Scanner'}}]
    # An item of data whose dcterms:subject names a concept is not placed in the taxonomy: only a class is.
    assert 'taxonomy' not in views.detail(ix, CLINIC + 'leaflet-1')
    assert 'taxonomy' not in views.detail(ix, CLINIC + 'Appointment')


def test_without_its_grouping_links_the_classes_fall_into_no_concept(tmp_path):
    """The planted defect: the same clinic with its class-to-concept links renamed is read as having no grouped class."""
    text = (FIXTURES / 'clinic.ttl').read_text().replace('arc:inGroup', 'arc:unknownLink').replace(':Scanner a owl:Class ; dcterms:subject', ':Scanner a owl:Class ; dcterms:source')
    planted = tmp_path / 'planted.ttl'
    planted.write_text(text)
    told = views.taxonomy(opened(planted, tmp_path))
    assert told['counts']['grouped'] == 0 and told['counts']['ungrouped'] == 5
    assert all(c['classes']['total'] == 0 for c in told['concepts']['items'])


def test_a_source_without_concepts_is_given_a_taxonomy_of_its_distinct_terms(tmp_path):
    ix = opened(FIXTURES / 'bookings.ttl', tmp_path)
    told = views.taxonomy(ix)
    assert not told['declared'] and 'concepts' not in told
    terms = {t['key']: t for t in told['terms']['items']}
    assert list(terms) == ['booking', 'booking line', 'guest'] and told['terms']['total'] == 3
    line = terms['booking line']
    # A link is never a term (change 051, V-32): the class BookingLine is the term, and the link "booking line", which
    # reads the same, is not merged into it but shown with the classes it connects.
    assert line['iri'] == BOOK + 'BookingLine' and [u['kind_label'] for u in line['uses']] == ['Class']
    assert line['broader'] == {'iri': BOOK + 'Booking', 'label': 'Booking'}
    link = {'iri': BOOK + 'bookingLine', 'label': 'booking line'}
    assert terms['booking']['links'] == [{**link, 'direction': 'out', 'other': {'iri': BOOK + 'BookingLine', 'label': 'BookingLine'}}]
    assert line['links'] == [{**link, 'direction': 'in', 'other': {'iri': BOOK + 'Booking', 'label': 'Booking'}}]
    assert terms['guest']['links'] == [] and told['loose_links'] == {'total': 0, 'items': []}
    assert labels(told['ungrouped']['items']) == ['Booking', 'Guest']
    # Labels that do not read the same stay two terms.
    assert index.term_key('Booking') != index.term_key('Bookings') and index.term_key('BookingLine') == index.term_key('booking_line')


def test_links_are_shown_with_the_classes_they_connect(tmp_path):
    """Change 051, V-32: a link is listed with the class it starts from and the class it leads to, and a link that names
    neither is listed apart. The planted defect, the same link without its domain and range, belongs to no class."""
    told = views.taxonomy(opened(FIXTURES / 'clinic.ttl', tmp_path))
    at_room = {'iri': CLINIC + 'atRoom', 'label': 'at room'}
    assert told['ungrouped']['items'][0]['links'] == [{**at_room, 'direction': 'out', 'other': {'iri': CLINIC + 'Room', 'label': 'Room'}}]
    resources = next(c for c in told['concepts']['items'] if c['label'] == 'Resources')
    room = next(m for m in resources['classes']['items'] if m['label'] == 'Room')
    assert room['links'] == [{**at_room, 'direction': 'in', 'other': {'iri': CLINIC + 'Appointment', 'label': 'Appointment'}}]
    assert told['loose_links'] == {'total': 1, 'items': [{'iri': CLINIC + 'note', 'label': 'note'}]}
    planted = tmp_path / 'planted.ttl'
    planted.write_text((FIXTURES / 'clinic.ttl').read_text().replace('rdfs:domain :Appointment ; rdfs:range :Room ', ''))
    told = views.taxonomy(opened(planted, tmp_path / 'planted'))
    assert told['ungrouped']['items'][0]['links'] == [] and labels(told['loose_links']['items']) == ['at room', 'note']


def test_a_large_taxonomy_is_browsed_by_letter_and_by_words(tmp_path):
    """Change 052, V-33: the taxonomy counts its concepts or terms under each initial, and a letter or words keep only
    those that match, lone classes too. A letter that files nothing shows nothing."""
    ix = opened(FIXTURES / 'clinic.ttl', tmp_path)
    told = views.taxonomy(ix)
    assert told['letters'] == [{'letter': 'E', 'count': 1}, {'letter': 'R', 'count': 1}]
    assert labels(views.taxonomy(ix, letter='r')['concepts']['items']) == ['Resources']
    found = views.taxonomy(ix, q='EQUIP')
    assert labels(found['concepts']['items']) == ['Equipment'] and found['ungrouped']['total'] == 0
    assert labels(views.taxonomy(ix, letter='A')['ungrouped']['items']) == ['Appointment']
    none = views.taxonomy(ix, letter='Z')
    assert none['concepts']['total'] == 0 and none['ungrouped']['total'] == 0
    terms = views.taxonomy(opened(FIXTURES / 'bookings.ttl', tmp_path / 'b'), letter='B')
    assert terms['letters'] == [{'letter': 'B', 'count': 2}, {'letter': 'G', 'count': 1}] and terms['terms']['total'] == 2
    assert views.initial('Équipe') == 'E' and views.initial('2nd floor') == '#'


def test_the_concepts_and_the_classes_of_an_ontology_are_listed_on_their_own(tmp_path):
    """Change 052, V-34: the table lists only the concepts, or only the classes, owl:Class and rdfs:Class alike; a
    source with none of a kind lists none rather than failing, and an unknown class is still refused."""
    ix = opened(FIXTURES / 'clinic.ttl', tmp_path)
    assert labels(views.table(ix, of_class=SKOS + 'Concept', layer='ontology')['rows']) == ['Equipment', 'Resources']
    classes = views.table(ix, of_class='http://www.w3.org/2002/07/owl#Class', layer='ontology')['rows']
    assert sorted(labels(classes)) == ['Appointment', 'Clinician', 'MRI scanner', 'Room', 'Scanner']
    mixed = tmp_path / 'mixed.ttl'
    mixed.write_text('@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
                     '<https://example.org/m#A> a owl:Class ; rdfs:label "A" . <https://example.org/m#B> a rdfs:Class ; rdfs:label "B" .\n')
    mix = opened(mixed, tmp_path / 'm')
    assert labels(views.table(mix, of_class='http://www.w3.org/2002/07/owl#Class')['rows']) == ['A', 'B']
    assert views.table(mix, of_class=SKOS + 'Concept')['total'] == 0
    with pytest.raises(KeyError):
        views.table(mix, of_class='https://example.org/m#Nothing')


def test_a_host_answers_the_taxonomy_read_only(tmp_path):
    viewer = ReadOnlyViewer({'clinic': FIXTURES / 'clinic.ttl'}, tmp_path / 'cache')
    status, told = viewer.answer('api/taxonomy', {'source': 'clinic'})
    assert status == 200 and told['counts']['concepts'] == 2
    status, told = viewer.answer('api/taxonomy', {'source': 'clinic', 'letter': 'E'})
    assert status == 200 and labels(told['concepts']['items']) == ['Equipment']
    assert viewer.answer('api/taxonomy', {'source': 'nowhere'})[0] == 404


@pytest.mark.skipif(node_playwright() is None, reason='needs Node with Playwright')
def test_terms_are_described_and_given_synonyms_in_the_page_and_a_draft_reads_its_taxonomy(pinned, tmp_path):
    path = tmp_path / 'bookings.ttl'
    path.write_text((FIXTURES / 'bookings.ttl').read_text())
    session = Session({'bookings.ttl': path}, tmp_path / 'cache', contract=pinned, edit=True)
    server = make_server(session)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f'http://127.0.0.1:{server.server_port}/?token={session.token}'
        run = subprocess.run(['node', str(HERE / 'browser/taxonomy.cjs'), url, str(FIXTURES / 'clinic.ttl'),
                              os.environ.get('PRONTOVIEW_TAXONOMY_SHOT', '')],
                             capture_output=True, text=True, timeout=180, env=dict(os.environ, NODE_PATH=node_playwright()))
        assert run.returncode == 0, run.stderr
        seen = json.loads(run.stdout.strip().splitlines()[-1])
    finally:
        server.shutdown(); server.server_close()
    assert seen['terms'] == ['Booking', 'BookingLine', 'Guest']
    assert seen['saved'].startswith('Saved: Describe BookingLine')
    graph = {(str(t.subject), str(t.predicate), str(t.object)) for t in ox.parse(path.read_bytes(), format=ox.RdfFormat.TURTLE)}
    line = f'<{BOOK}BookingLine>'
    assert (line, f'<{SKOS}definition>', '"One item of a booking."@en') in graph
    assert {o for s, p, o in graph if s == line and p == f'<{SKOS}altLabel>'} == {'"Order line"@en', '"Booking item"@en'}
    # The link was named beside its class (change 052, V-35): its label replaced, nothing else of it changed.
    assert seen['named'] == ['has line']
    assert {o for s, p, o in graph if s == f'<{BOOK}bookingLine>' and p.endswith('rdf-schema#label>')} == {'"has line"@en'}
    assert (f'<{BOOK}bookingLine>', '<http://www.w3.org/2000/01/rdf-schema#domain>', f'<{BOOK}Booking>') in graph
    assert seen['rowAfter'] == ['BookingLine', 'Booking', 'One item of a booking.', 'Order line, Booking item'] or \
        seen['rowAfter'][2] == 'One item of a booking.'
    # The same taxonomy, read in the browser from a draft as the server reads it.
    assert seen['draftConcepts'] == [['Equipment', '', '', 'Resources', 'Groupings', 'Scanner and 1 class through their superclasses'],
                                     ['Resources', 'The people, rooms and equipment an appointment uses.', '', '', 'Groupings', 'Clinician, Room']]
    assert seen['draftLone'] == ['Appointment']
    # Links with their classes, a link with no class apart, the letters (051, 052), and the parts in the table's filter (066).
    assert seen['draftLinks'] == ['at room from Appointment', 'at room to Room'] and seen['loose'] == ['note']
    assert seen['letters'] == ['All', 'E', 'R'] and seen['lettered'] == ['Resources']
    assert seen['parts'] == ['Example clinic (ontology)']   # once, with none of its parts (change 066)
    assert seen['filter'] == ['Every term', 'Only its classes', 'Only its concepts']
    assert seen['concepts'] == ['Equipment', 'Resources'] and seen['conceptCount'].startswith('2 concepts')
    assert seen['classes'] == 5 and seen['classCount'].startswith('5 classes') and seen['backToTaxonomy']
    assert seen['serverLinks'] == ['booking line to BookingLine']
    assert seen['roles'] == ['class', 'class', 'class', 'class']  # the hierarchy's outline holds classes alone (change 060)
    assert seen['place'] == 'Falls into Equipment through Scanner'
    assert seen['errors'] == []
