# Worked example: Pronto's ontology, viewed and edited

This example opens the ontology that the Pronto site shows and makes two edits through Pronto: one that Pronto refuses and one that it accepts.

## Open it

```sh
export PRONTO_AUTHOR_TOKEN=...                       # from your own secret store
pronto authoring serve --mode local                  # in the framework folder
prontoview serve --pronto . --authoring http://127.0.0.1:8092
```

Search for `Practice`. The Practice class is the focus. Its domain and range groups are on the left, and the detail panel gives its definition.

![Pronto's Practice class](images/pronto-practice-focus.png)

Press **Show as text**. The same view becomes a list that a keyboard or a screen reader can use.

![The same view as text](images/pronto-practice-text.png)

Press **Map** for the whole ontology as tiles.

![The map](images/pronto-map.png)

## Edit a practice

Search for a practice in your framework, such as `data-01` in the worked example. The detail panel offers **save practice**, with the form filled from the record. It names any field it could not fill, so you can check those fields before saving.

1. Put `invented-measure` in **measure** and save. Pronto refuses: "Unknown measure: invented-measure". Nothing changes.
2. Put `practice-conformance` in **measure**, change the label and save. Pronto accepts the change as a new revision, and the view shows the new label straight away.

ProntoView passed both requests to Pronto's authoring interface as the operation `save-practice`, and Pronto made both decisions.
