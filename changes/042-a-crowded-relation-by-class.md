# 042 A crowded relation opened by class first

Tier: small. 14 December 2026. Released with changes 038 to 041 and 043 to 045 as 0.18.0. Spec 005-views-and-layout (V-21 added).

## Scope

Makes true that a term with many neighbours of different kinds can be read by kind. A crowded relation (more than ten members) of two or more classes now opens into one group per class, largest first, and one for members of no class; a large class opens into label ranges as before. A relation of one class is split by label ranges only. `api/groups` takes `class=`, `-` for no class.

Would be wrong if: a relation of one class were grouped by class, a member were counted in no group, or an unknown class were answered instead of refused.

Builds on: the splitting of a crowded relation by label ranges (spec 005). Extends: `src/prontoview/views.py`, `server.py`, `client/src/main.ts`.

## Oracle

`tests/test_readings.py::test_a_crowded_relation_of_several_classes_is_grouped_by_class_first`: fourteen people, four services and three untyped members grouped in that order; each class opened; a relation of one class still split by label; an unknown class refused. In a real browser, `tests/test_extensions.py`.

## Specify

Spec 005: V-21 with its acceptance row; task T015.

## Ship

Released in 0.18.0.
