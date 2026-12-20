# Writing RML mappings

An RML mapping is Turtle. Each `rr:TriplesMap` turns rows (or JSON objects, or XML elements) of one source into records of one class.

```turtle
@prefix rml: <http://semweb.mmlab.be/ns/rml#> .
@prefix rr:  <http://www.w3.org/ns/r2rml#> .
@prefix ql:  <http://semweb.mmlab.be/ns/ql#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ont: <https://example.org/ns/ontology#> .
@prefix map: <https://example.org/mapping/> .

map:Things a rr:TriplesMap ;
    rml:logicalSource [ rml:source "sources/things.csv" ; rml:referenceFormulation ql:CSV ] ;
    rr:subjectMap [ rr:template "https://example.org/data/thing-{id}" ; rr:class ont:Thing ] ;
    rr:predicateObjectMap
        [ rr:predicate ont:name ; rr:objectMap [ rml:reference "name" ] ] ,
        [ rr:predicate ont:madeOn ; rr:objectMap [ rml:reference "date" ; rr:datatype xsd:date ] ] ,
        [ rr:predicate ont:kind ; rr:objectMap [ rr:template "https://example.org/data/kind-{kind}" ; rr:termType rr:IRI ] ] .
```

Rules of thumb:

- **One triples map per class.** A source that fills two classes gets two maps over the same logical source.
- **Mint stable IRIs.** Build the subject from a key that never changes, in a namespace the organisation controls. The same key must give the same IRI in every map, so links join up.
- **Links are templates.** To link to another record, build that record's IRI with the same template and `rr:termType rr:IRI`.
- **Type every literal** that the shapes check with `sh:datatype`: dates, numbers, booleans.
- **Formats.** `ql:CSV` for CSV files, `ql:JSONPath` with `rml:iterator "$.items[*]"` for JSON, `ql:XPath` for XML. For a relational database, write R2RML with `rr:logicalTable [ rr:tableName "..." ]` or `rr:sqlQuery`, and give the connection in the processor's configuration, never in the mapping file.
- **No secrets in mappings.** Connection strings, passwords and keys go in the processor's environment.

Sources: the RML specification at https://rml.io/specs/rml/ and R2RML at https://www.w3.org/TR/r2rml/.
