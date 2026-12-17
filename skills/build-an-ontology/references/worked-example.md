# Worked example: a food bank's volunteer rota

The food bank, its venues and its volunteers are fictional. The ontology's address is under `https://dromologue.ai/ns/examples/`, which Dromopronto keeps for examples; a real team uses an address of its own.

## Input

Priya coordinates volunteers for Riverside Community Pantry, a food bank with two venues. She shares two documents: the rota spreadsheet, with the columns Date, Start, End, Venue, Volunteers needed, Volunteers booked and Notes, and the volunteer handbook, which says "every venue has one coordinator, who opens up and signs off the shift" and "nobody handles food until they have completed Food Hygiene Level 2". She wants a rota skill and a reminder skill to share one set of records.

Her questions:

1. Which shifts next week have fewer volunteers than they need?
2. Who coordinates each venue?
3. Which volunteers booked on a shift have not completed food hygiene training?

She has no web address of the pantry's own yet, and chose CC BY 4.0 as the licence. The skill read both documents and proposed a draft with evidence; Priya reviewed it, renamed "rota slot" to "shift", rejected "key holder" as a separate role, and agreed every term and rule below.

## Output

**What the ontology must answer**

1. Which shifts next week have fewer volunteers than they need?
2. Who coordinates each venue?
3. Which volunteers booked on a shift have not completed food hygiene training?

**Things**

| Thing | Archetype | Means | Example | Open term |
|---|---|---|---|---|
| Shift | Moment-interval, pink | A period when a venue is open and needs volunteers | Saturday 14 March, 9am to 1pm, St Mark's Hall | Specialises `prov:Activity`, agreed |
| Training completion | Moment-interval, pink | A volunteer finishing a course on a given day | Sam completed Food Hygiene Level 2 on 2 February | None |
| Volunteer | Role, yellow | A person's taking part in the pantry as a volunteer | Sam's volunteering, number V-012 | Aligned to `org:Membership`, agreed |
| Venue coordinator | Role, yellow | The person who opens a venue and signs off its shifts | Sam, coordinating St Mark's Hall | None |
| Person | Party, green | Someone who volunteers or coordinates | Sam | Specialises `foaf:Person`, agreed |
| Venue | Place, green | A place where the pantry hands out food | St Mark's Hall | None: Priya declined `schema:Place` |
| Course | Description, blue | A training course, the same for everyone who takes it | Food Hygiene Level 2 | None |

**Taxonomy**

| Concept | Broader | Things in it |
|---|---|---|
| Rota | None, top of the scheme | Shift |
| People | None, top of the scheme | Volunteer, Venue coordinator, Person |
| Venues | None, top of the scheme | Venue |
| Training | None, top of the scheme | Training completion, Course |

**Links and details**

| From | Link or detail | To | Means | How many |
|---|---|---|---|---|
| Shift | starts at (detail, `arc:startsAt`) | date and time | When the shift starts | Exactly one |
| Shift | ends at (detail, `arc:endsAt`) | date and time | When the shift ends | At most one |
| Shift | at venue (link) | Venue | Where the shift takes place | Exactly one |
| Shift | volunteers needed (detail) | whole number | How many people the shift needs | Exactly one, 1 to 20 |
| Shift | booked (link, a kind of `arc:participant`) | Volunteer | Who is booked on the shift | Any number |
| Training completion | on (detail, `arc:at`) | date | The day the course was completed | Exactly one |
| Training completion | trainee (link, a kind of `arc:participant`) | Volunteer | Who completed it | Exactly one |
| Training completion | course (link) | Course | Which course | Exactly one |
| Volunteer, Venue coordinator | played by (link, `arc:playedBy`) | Person | The person in the role | Exactly one |
| Venue | coordinated by (link) | Venue coordinator | The role that runs the venue | Exactly one |
| Person, Venue | name (detail, `arc:name`) | text | What the team calls them | Exactly one |
| Course | title (detail, `arc:typeName`) | text | The course's title | Exactly one |

**Rules**

| Rule | Kind | Why it matters | Message shown |
|---|---|---|---|
| Each thing's usual rules | Usual (warning) | Flags a record that is unusual for its archetype, without refusing it | The archetype's own message, such as "A role is usually played by exactly one party, place or thing" |
| An interval does not end before it starts | Usual (warning) | Catches a shift typed the wrong way round | An interval cannot end before it starts |
| A shift has a volunteer booked | Usual (warning), on the pantry's own word | The archetype's rule that a role takes part, stated on "booked" because SHACL does not follow `rdfs:subPropertyOf` | A shift usually has at least one volunteer booked |
| A shift has exactly one venue and needs 1 to 20 volunteers | The pantry's (violation) | A shift with no venue cannot be staffed; the spreadsheet has held 0 and 200 by mistake | A shift needs exactly one venue; A shift needs between 1 and 20 volunteers |
| A venue has exactly one coordinator | The pantry's (violation) | The handbook says so, and question 2 needs one answer per venue | A venue needs exactly one coordinator |
| A training completion names one trainee, one course and one date | The pantry's (violation) | Question 3 reads all three | A training completion needs exactly one trainee |

**ontology.ttl**

```turtle
@prefix : <https://dromologue.ai/ns/examples/riverside-pantry#> .
@prefix arc: <https://dromologue.ai/ns/archetypes#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix prov: <http://www.w3.org/ns/prov#> .
@prefix org: <http://www.w3.org/ns/org#> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .

<https://dromologue.ai/ns/examples/riverside-pantry#> a owl:Ontology ;
  rdfs:label "Riverside Community Pantry rota" ;
  skos:definition "The shifts, volunteers, coordinators, venues and training the pantry's rota records." ;
  owl:imports <https://dromologue.ai/ns/archetypes> ;
  dcterms:license <https://creativecommons.org/licenses/by/4.0/> ;
  owl:versionInfo "1.0.0" ;
  owl:versionIRI <https://dromologue.ai/ns/examples/riverside-pantry/1.0.0> .

# The taxonomy: the areas of the rota as SKOS concepts. Each thing names its
# concept with arc:inGroup; a subclass would share its superclass's.
:Areas a skos:ConceptScheme ; skos:prefLabel "Rota areas"@en ;
  skos:definition "The areas of the pantry's rota, from broad to narrow."@en ;
  skos:hasTopConcept :Rota, :People, :Venues, :Training .
:Rota a skos:Concept ; skos:inScheme :Areas ; skos:topConceptOf :Areas ; skos:prefLabel "Rota"@en ;
  skos:definition "The shifts the pantry plans and staffs."@en .
:People a skos:Concept ; skos:inScheme :Areas ; skos:topConceptOf :Areas ; skos:prefLabel "People"@en ;
  skos:definition "The people who take part and the ways they take part."@en .
:Venues a skos:Concept ; skos:inScheme :Areas ; skos:topConceptOf :Areas ; skos:prefLabel "Venues"@en ;
  skos:definition "The places the pantry hands out food."@en .
:Training a skos:Concept ; skos:inScheme :Areas ; skos:topConceptOf :Areas ; skos:prefLabel "Training"@en ;
  skos:definition "The courses volunteers take and their completions."@en .

# Open terms, declared one by one rather than imported.
prov:Activity a owl:Class ; rdfs:label "Activity" ; rdfs:isDefinedBy <http://www.w3.org/ns/prov#> .
foaf:Person a owl:Class ; rdfs:label "Person" ; rdfs:isDefinedBy <http://xmlns.com/foaf/0.1/> .
org:Membership a owl:Class ; rdfs:label "Membership" ; rdfs:isDefinedBy <http://www.w3.org/ns/org#> .

:Shift a owl:Class ; arc:archetype arc:MomentInterval ; arc:inGroup :Rota ; rdfs:subClassOf prov:Activity ;
  rdfs:label "Shift" ; skos:definition "A period when a venue is open and needs volunteers." ;
  arc:madeBy "plan-rota" .
:TrainingCompletion a owl:Class ; arc:archetype arc:MomentInterval ; arc:inGroup :Training ;
  rdfs:label "Training completion" ; skos:definition "A volunteer finishing a course on a given day." .
:Volunteer a owl:Class ; arc:archetype arc:Role ; arc:inGroup :People ; skos:closeMatch org:Membership ;
  rdfs:label "Volunteer" ; skos:definition "A person's taking part in the pantry as a volunteer." .
:VenueCoordinator a owl:Class ; arc:archetype arc:Role ; arc:inGroup :People ;
  rdfs:label "Venue coordinator" ; skos:definition "The person who opens a venue and signs off its shifts." .
:Person a owl:Class ; arc:archetype arc:Party ; arc:inGroup :People ; rdfs:subClassOf foaf:Person ;
  rdfs:label "Person" ; skos:definition "Someone who volunteers or coordinates." .
:Venue a owl:Class ; arc:archetype arc:Place ; arc:inGroup :Venues ;
  rdfs:label "Venue" ; skos:definition "A place where the pantry hands out food." .
:Course a owl:Class ; arc:archetype arc:Description ; arc:inGroup :Training ;
  rdfs:label "Course" ; skos:definition "A training course, the same for everyone who takes it." .

:atVenue a owl:ObjectProperty ; rdfs:label "at venue" ;
  skos:definition "Where the shift takes place." ; rdfs:domain :Shift ; rdfs:range :Venue .
:booked a owl:ObjectProperty ; rdfs:subPropertyOf arc:participant ; rdfs:label "booked" ;
  skos:definition "A volunteer booked on the shift." ; rdfs:domain :Shift ; rdfs:range :Volunteer .
:trainee a owl:ObjectProperty ; rdfs:subPropertyOf arc:participant ; rdfs:label "trainee" ;
  skos:definition "The volunteer who completed the course." ; rdfs:domain :TrainingCompletion ; rdfs:range :Volunteer .
:course a owl:ObjectProperty ; rdfs:label "course" ;
  skos:definition "The course that was completed." ; rdfs:domain :TrainingCompletion ; rdfs:range :Course .
:coordinatedBy a owl:ObjectProperty ; rdfs:label "coordinated by" ;
  skos:definition "The role that runs the venue." ; rdfs:domain :Venue ; rdfs:range :VenueCoordinator .
:volunteersNeeded a owl:DatatypeProperty ; rdfs:label "volunteers needed" ;
  skos:definition "How many people the shift needs." ; rdfs:domain :Shift ; rdfs:range xsd:integer .
```

**shapes.ttl**

```turtle
@prefix : <https://dromologue.ai/ns/examples/riverside-pantry#> .
@prefix arc: <https://dromologue.ai/ns/archetypes#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

# Usual rules, as warnings.
:ShiftUsual a sh:NodeShape ; sh:targetClass :Shift ; sh:severity sh:Warning ;
  sh:node arc:MomentIntervalUsual, arc:IntervalOrder ;
  sh:property [ sh:path :booked ; sh:minCount 1 ; sh:severity sh:Warning ;
    sh:message "A shift usually has at least one volunteer booked" ] .
:TrainingCompletionUsual a sh:NodeShape ; sh:targetClass :TrainingCompletion ; sh:severity sh:Warning ;
  sh:node arc:MomentIntervalUsual .
:VolunteerUsual a sh:NodeShape ; sh:targetClass :Volunteer ; sh:severity sh:Warning ; sh:node arc:RoleUsual .
:VenueCoordinatorUsual a sh:NodeShape ; sh:targetClass :VenueCoordinator ; sh:severity sh:Warning ;
  sh:node arc:RoleUsual .
:PersonUsual a sh:NodeShape ; sh:targetClass :Person ; sh:severity sh:Warning ; sh:node arc:PartyPlaceThingUsual .
:VenueUsual a sh:NodeShape ; sh:targetClass :Venue ; sh:severity sh:Warning ; sh:node arc:PartyPlaceThingUsual .
:CourseUsual a sh:NodeShape ; sh:targetClass :Course ; sh:severity sh:Warning ; sh:node arc:DescriptionUsual .

# The pantry's own rules, as violations.
:ShiftRule a sh:NodeShape ; rdfs:label "A shift has one venue and a sensible number of volunteers" ;
  sh:targetClass :Shift ;
  sh:property [ sh:path :atVenue ; sh:class :Venue ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A shift needs exactly one venue" ] ;
  sh:property [ sh:path arc:startsAt ; sh:datatype xsd:dateTime ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A shift needs exactly one start date and time" ] ;
  sh:property [ sh:path :volunteersNeeded ; sh:datatype xsd:integer ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:minInclusive 1 ; sh:maxInclusive 20 ; sh:message "A shift needs between 1 and 20 volunteers" ] .
:VenueRule a sh:NodeShape ; rdfs:label "A venue has exactly one coordinator" ;
  sh:targetClass :Venue ;
  sh:property [ sh:path :coordinatedBy ; sh:class :VenueCoordinator ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A venue needs exactly one coordinator" ] .
:TrainingCompletionRule a sh:NodeShape ; rdfs:label "A training completion names its trainee, course and date" ;
  sh:targetClass :TrainingCompletion ;
  sh:property [ sh:path :trainee ; sh:class :Volunteer ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A training completion needs exactly one trainee" ] ;
  sh:property [ sh:path :course ; sh:class :Course ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A training completion needs exactly one course" ] ;
  sh:property [ sh:path arc:at ; sh:datatype xsd:date ; sh:minCount 1 ; sh:maxCount 1 ;
    sh:message "A training completion needs exactly one date" ] .
```

**examples.ttl**

```turtle
@prefix : <https://dromologue.ai/ns/examples/riverside-pantry#> .
@prefix rec: <https://dromologue.ai/ns/examples/riverside-pantry/records#> .
@prefix arc: <https://dromologue.ai/ns/archetypes#> .
@prefix rv: <https://dromologue.ai/ns/review#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

rec:sam a :Person ; arc:name "Sam" .
rec:alex a :Person ; arc:name "Alex" .
rec:sam-volunteers a :Volunteer ; arc:playedBy rec:sam ; arc:assignedNumber "V-012" .
rec:alex-volunteers a :Volunteer ; arc:playedBy rec:alex ; arc:assignedNumber "V-031" .
rec:sam-coordinates a :VenueCoordinator ; arc:playedBy rec:sam .
rec:st-marks a :Venue ; arc:name "St Mark's Hall" ; :coordinatedBy rec:sam-coordinates .
rec:food-hygiene a :Course ; arc:typeName "Food Hygiene Level 2" ; arc:itemNumber "FH-2" .
rec:sam-trained a :TrainingCompletion ; :trainee rec:sam-volunteers ; :course rec:food-hygiene ;
  arc:at "2027-02-02"^^xsd:date .
rec:sat-14-march a :Shift ; :atVenue rec:st-marks ; arc:startsAt "2027-03-14T09:00:00"^^xsd:dateTime ;
  arc:endsAt "2027-03-14T13:00:00"^^xsd:dateTime ; :volunteersNeeded 3 ;
  :booked rec:sam-volunteers , rec:alex-volunteers .

# Breaks a rule on purpose: this shift has no venue.
rec:sun-15-march a :Shift ; arc:startsAt "2027-03-15T10:00:00"^^xsd:dateTime ; :volunteersNeeded 2 ;
  :booked rec:sam-volunteers ; rv:breaks :ShiftRule .
# Breaks a rule on purpose: this venue has no coordinator.
rec:annexe a :Venue ; arc:name "Church hall annexe" ; rv:breaks :VenueRule .
# Breaks a rule on purpose: this training completion names no trainee.
rec:unknown-trained a :TrainingCompletion ; :course rec:food-hygiene ; arc:at "2027-02-09"^^xsd:date ;
  rv:breaks :TrainingCompletionRule .
```

**Checks**

Checked by running code, with `prontoview validate ontology.ttl shapes.ttl examples.ttl`. All three files parse as Turtle, and read back the same after conversion to N-Triples, RDF/XML and JSON-LD. Every SKOS, PROV-O, ORG and FOAF term used exists in the stored copy of its vocabulary. The shapes are valid SHACL. The ontology has a label, a version, a version address and a licence, every thing has a definition and one archetype, and every thing carries its archetype's usual rules. The ontology is in the OWL 2 DL profile and the HermiT reasoner accepts it. The records for Sam, Alex, St Mark's Hall, the course, Sam's training and the Saturday shift break no rule of the pantry's. Each of the three records marked to break a rule breaks that rule and no other: the Sunday shift fails with "A shift needs exactly one venue", the annexe with "A venue needs exactly one coordinator", and the unnamed training completion with "A training completion needs exactly one trainee". No record raises a warning under the usual rules.

How each question is answered:

1. A shift whose count of booked volunteers is lower than its volunteers needed, starting in the coming week. The Saturday shift needs 3 and has 2.
2. A venue's coordinated by, then who plays that role. St Mark's Hall is coordinated by Sam.
3. A shift's booked volunteers with no training completion for Food Hygiene Level 2. Alex is on the Saturday shift and has none.

**Open questions**

- The spreadsheet's Notes column holds allergy warnings for some shifts. No question uses them, so they are left out; Priya will decide whether a reminder skill needs them.
- "A volunteer may not work more than two shifts a week" counts across records, which SHACL Core cannot hold. It is kept in words here, for a skill to check.
- The handbook mentions key holders. Priya judged a key holder is a coordinator, so it is not a role of its own; if the pantry later gives keys to others it becomes one.
- The pantry has no web address of its own yet. Before the files are shared, the address moves to one the pantry controls and the version stays 1.0.0, since nothing has been shared.

**Next steps**

Open the three files in ProntoView to see the seven things in their colours and check the records against the rules there. Keep the files beside the rota and reminder skills, or host the ontology on Dromopronto so the pantry's other venue can download it; hosting needs a paid plan. Point both skills at the ontology's address and version 1.0.0.
