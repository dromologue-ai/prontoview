# 045 A larger published site, measured

Tier: small. 14 December 2026. Released with changes 038 to 044 as 0.18.0. Spec 011-hosted-and-published-views (V-17 added, H-04 changed).

## Scope

Makes true that `prontoview publish` takes sources of up to 200,000 statements, four times the earlier 50,000, and that this size is a measured claim. A test publishes a fictional ontology and data of that size, opens the site in a real browser and holds the first view, a search, a new focus, the table and the check against the rules to budgets of 10, 2, 1.5, 4 and 4 seconds. Measured on a laptop: 1.6, 0.3, 0.1, 0.6 and 0.7 seconds, with 148 MB of script memory.

Would be wrong if: one statement over the limit were published, or a step over its budget passed unreported.

Builds on: change 027 (publish a static view). Extends: `src/prontoview/publish.py`.

## Oracle

`tests/test_published_size.py`: the site at the limit opened within every budget; one statement more refused; a planted slow step reported.

## Specify

Spec 011: V-17 with its acceptance row, H-04's limit, task T013, and the register.

## Ship

Released in 0.18.0.
