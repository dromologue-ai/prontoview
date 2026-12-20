# Modelling in colour

Peter Coad's four archetypes sort the things a business talks about. Check each term against them in this order; the first that fits is its colour.

1. **Moment-interval (pink, `dmo:MomentInterval`).** Something that happens at a moment, or lasts for an interval, that the business must track for business or legal reasons: a sale, an order, a loan, a tenancy, an inspection, an approval. Ask: does it have a date or a period, and would someone ask "show me all of them"? Moment-intervals are where the business's value and risk sit, so find them first.
2. **Role (yellow, `dmo:Role`).** A way in which a party, place or thing takes part in a moment-interval: buyer, approver, tenant, borrower. Ask: is this something a person or thing *is* only in a certain relationship?
3. **Description (blue, `dmo:Description`).** A catalogue-like entry that describes many things alike: a product type, a grade, a model, a policy level. Ask: does it hold values that many things share?
4. **Party, place or thing (green, `dmo:Thing`).** Someone or something uniquely identifiable: a person, an organisation, a site, an asset. This is the default when nothing above fits.

## The domain-neutral shape

Link the four in one shape, and adapt it rather than invent links from scratch:

- a party, place or thing plays one or more roles;
- a role takes part in moment-intervals;
- a moment-interval may have details (its line items), a prior or next moment-interval, and a plan against an actual;
- a description describes many parties, places or things.

Add a plug-in point, a place where another component could attach, only where the person says flexibility is needed.

## Recording the map

In `colour-map.md`, list the terms under the four colours, then the links between them in the shape above. In the ontology, give each class `dmo:archetype` with its colour.

Source: Coad, Lefebvre and De Luca, *Java Modeling in Color with UML*, 1999, chapter 1.
