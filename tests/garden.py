"""A small, fictional botanic garden for the tests of the data reading (change 082): an ontology with eight facets,
shapes that order the columns of a plant, a bed whose class states no order, links stated from one end only, links
gathered by sh:group, and one bed that holds more than forty plants."""
G, D = 'https://example.org/garden#', 'https://example.org/plants/'
FACETS = [('Collection', 'What grows here.'), ('Places', 'Where it grows.'), ('Care', 'Who looks after it, and how.'), ('Origins', 'Where it came from.'),
          ('Weather', 'What the sky did.'), ('Visitors and events', 'Who comes to see it.'), ('Seeds and exchange', 'What is kept and swapped.'), ('Records', 'What is written down.')]
PLANTS = 46


def ontology() -> str:
    lines = [f'''@prefix : <{G}> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
<https://example.org/garden> a owl:Ontology ; rdfs:label "Garden" .
:Facets a skos:ConceptScheme ; rdfs:label "Facets" .''']
    for n, (name, words) in enumerate(FACETS, 1):
        lines.append(f':F{n} a skos:Concept ; skos:inScheme :Facets ; rdfs:label "{name}" ; sh:order {n} ; skos:definition "{words}" .')
    lines.append('''
:Plant a owl:Class ; rdfs:label "Plant" ; rdfs:comment "One plant, in one bed." ; dcterms:subject :F1 .
:Species a owl:Class ; rdfs:label "Species" ; dcterms:subject :F1 .
:Bed a owl:Class ; rdfs:label "Bed" ; dcterms:subject :F2 .
:Gardener a owl:Class ; rdfs:label "Gardener" ; dcterms:subject :F3 .
:Storm a owl:Class ; rdfs:label "Storm" ; dcterms:subject :F5 .
:Country a owl:Class ; rdfs:label "Country" ; dcterms:subject :F4 .
:Visit a owl:Class ; rdfs:label "Visit" ; dcterms:subject :F6 .
:Seed a owl:Class ; rdfs:label "Seed" ; dcterms:subject :F7 .
:Note a owl:Class ; rdfs:label "Note" ; dcterms:subject :F8 .
:inBed a owl:ObjectProperty ; rdfs:label "in bed" .
:holds a owl:ObjectProperty ; rdfs:label "Holds these plants" ; owl:inverseOf :inBed .
:ofSpecies a owl:ObjectProperty ; rdfs:label "of species" .
:wateredBy a owl:ObjectProperty .
:tendedBy a owl:ObjectProperty ; rdfs:label "tended by" .
:planted a owl:DatatypeProperty ; rdfs:label "date of planting" .
:height a owl:DatatypeProperty ; rdfs:label "height" .
:soil a owl:DatatypeProperty ; rdfs:label "Soil" .
:aspect a owl:DatatypeProperty ; rdfs:label "Aspect" .
:areaInMetres a owl:DatatypeProperty .
:garden a owl:DatatypeProperty ; rdfs:label "Garden" .
:PlantShape a sh:NodeShape ; sh:targetClass :Plant ;
  sh:property [ sh:path :height ; sh:name "Height in cm" ; sh:order 3 ] ;
  sh:property [ sh:path :inBed ; sh:name "Bed" ; sh:order 1 ] ;
  sh:property [ sh:path :planted ; sh:name "Planted on" ; sh:order 2 ; sh:description "The day it went into the ground" ] ;
  sh:property [ sh:path :ofSpecies ; sh:name "Species" ; sh:order 4 ] ;
  sh:property [ sh:path rdfs:comment ; sh:name "Remarks" ] .
:Upkeep a sh:PropertyGroup ; rdfs:label "Upkeep" ; sh:order 2 .
:Planting a sh:PropertyGroup ; rdfs:label "Planting" ; sh:order 1 .
:BedShape a sh:NodeShape ; sh:targetClass :Bed ;
  sh:property [ sh:path :tendedBy ; sh:group :Upkeep ] ;
  sh:property [ sh:path [ sh:inversePath :inBed ] ; sh:group :Planting ] .
:Q1 a sh:SPARQLSelectExecutable ; rdfs:label "Which plants are in each bed?" ; dcterms:subject :Plant ; rdfs:comment "Every plant, by bed." ;
  sh:select """PREFIX g: <https://example.org/garden#> SELECT ?bed ?plant WHERE { ?plant g:inBed ?bed } ORDER BY ?bed ?plant""" .''')
    for n in range(2, 14):
        lines.append(f''':Q{n} a sh:SPARQLSelectExecutable ; rdfs:label "Question {n}: who waters what?" ; dcterms:subject :F3 ;
  sh:select """PREFIX g: <https://example.org/garden#> SELECT ?plant ?who WHERE {{ ?plant g:wateredBy ?who }}""" .''')
    return '\n'.join(lines) + '\n'


def data() -> str:
    lines = [f'@prefix g: <{G}> .', f'@prefix d: <{D}> .', '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .',
             '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .',
             'd:north a g:Bed ; rdfs:label "North border" ; g:soil "clay" ; g:aspect "shade" ; g:areaInMetres 40 ; g:garden "Main" ; g:tendedBy d:ada .',
             'd:south a g:Bed ; rdfs:label "South border" ; g:soil "sand" ; g:aspect "sun" ; g:areaInMetres 9 ; g:garden "Main" ; g:tendedBy d:bea ; g:holds d:late .',
             'd:pond a g:Bed ; rdfs:label "Pond edge" ; g:soil "silt" ; g:aspect "sun" ; g:areaInMetres 100 ; g:garden "Main" ; g:tendedBy d:ada .',
             'd:ada a g:Gardener ; rdfs:label "Ada" .', 'd:bea a g:Gardener ; rdfs:label "Bea" .',
             'd:fern a g:Species ; rdfs:label "Fern" .', 'd:iris a g:Species ; rdfs:label "Iris" .',
             'd:late a g:Plant ; rdfs:label "A late arrival" ; rdfs:comment "<b>Not</b> yet measured." .']
    for n in range(1, PLANTS + 1):
        bed = 'pond' if n % 23 == 0 else 'north'
        lines.append(f'd:p{n} a g:Plant ; rdfs:label "Plant {n}" ; g:inBed d:{bed} ; g:planted "2024-{n % 12 + 1:02d}-{n % 28 + 1:02d}"^^xsd:date ; '
                     f'g:height {n * 7 % 111} ; g:ofSpecies d:{"iris" if n % 3 else "fern"} ; g:wateredBy d:{"ada" if n % 2 else "bea"} .')
    return '\n'.join(lines) + '\n'


def write(folder) -> dict:
    (folder / 'garden.ttl').write_text(ontology(), encoding='utf-8')
    (folder / 'plants.ttl').write_text(data(), encoding='utf-8')
    return {'garden': folder / 'garden.ttl', 'plants': folder / 'plants.ttl'}
