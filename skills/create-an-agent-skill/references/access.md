# Access for agent skills

Four parts, each defined in one place.

| Part | Standard | Where | Who acts on it |
|---|---|---|---|
| Classification of each class, and of any property more sensitive than its class | SKOS concepts named by `so:classification` | `ontology/ontology.ttl` | the modeller |
| Policy: which role may read which classification, class, property or context | ODRL 2.2, one `odrl:Set` | `ontology/policy.ttl` | the data owner |
| The skill's role and context | Skill-O 1.4 `metadata.access-role` and `metadata.context` | `SKILL.md` | the skill |
| Enforcement on live data, with a log of every request | the query gateway, with PROV-O | the organisation's systems | the gateway |

## Reading a policy

Deny is the default: a role may read a class only if a permission names it, its classification or a context that includes it. A prohibition overrides any permission. A property that no rule names and that has no classification of its own is read with its record; a classified property follows its classification.

## Planted refusals

Each skill carries invalid examples that the Skill-O validator must catch:

- `so:breaks <a shape>`: a record that breaks one SHACL rule;
- `so:breaks so:ContextRule`: a record of a class the context does not include;
- `so:breaks so:AccessRule`: a record holding something the role may not read.

These prove the skill's context and role mean what they say. They are not enforcement.

## The gateway

The gateway, which may be offered to agents as an MCP connector, reads the skill's context and role, answers each query with only what the policy permits, refuses everything else, and records each request and its outcome with PROV-O. The skill's instructions tell the agent that a refusal is final and that it must not look for the data another way.
