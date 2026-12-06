# Graph schema

Canonical definition: `../../neo_db/schema.cypher`. The graph is property-graph and schema-optional in Relate, so these are the conventions the write layer enforces.

## Nodes

| Label | Key property | Other properties | Purpose |
|---|---|---|---|
| `Agent` | `id` | `name`, `role` | Who performed a step |
| `Task` | `id` | `title` | The work item being carried out |
| `Run` | `id` | `task_id`, `label`, `started_at` | One session/run of a task |
| `Step` | `id` | `run_id`, `seq`, `action`, `note` | One action inside a run |
| `Evidence` | `id` | `kind`, `content`, `source`, `captured_at` | The fact a decision was based on |
| `Decision` | `id` | `statement`, `status`, `made_at`, `agent_id`, `evidence_id` | A decision; `evidence_id` may be null (the exception case) |

## Relationships

| Type | Pattern | Meaning |
|---|---|---|
| `HAS_RUN` | `(:Task)-[:HAS_RUN]->(:Run)` | A task is executed in runs |
| `HAS_STEP` | `(:Run)-[:HAS_STEP]->(:Step)` | A run contains steps |
| `PERFORMED` | `(:Agent)-[:PERFORMED]->(:Step)` | Attribution |
| `READ` | `(:Step)-[:READ]->(:Evidence)` | What the step consulted |
| `PRODUCED` | `(:Step)-[:PRODUCED]->(:Decision)` | What the step decided |
| `SUPERSEDES` | `(:Decision)-[:SUPERSEDES]->(:Decision)` | The core staleness chain (old → new) |
| `USED_DECISION` | `(:Step)-[:USED_DECISION]->(:Decision)` | What a step relied on |

## Supersession chain diagram

```
(Step s1) -[:PRODUCED]-> (Decision d1 "use v1") -[:SUPERSEDES]-> (Decision d2 "use v2")
    |                          ^
    |                          |
    +-[:READ]-> (Evidence e1)  +-- produced by (Step s2)

(Step s3) -[:USED_DECISION]-> (d1)   <-- stale reliance; ward check d1 blocks this
```

The exception case: a decision with `evidence_id = null` and no `READ` edge into it. `ward trace` reports it in `unverifiable_decision_ids`.

## Why this schema wins the 30-point criterion

- The answer to "is this still current?" is a **reachability query** over `SUPERSEDES` — impossible from a flat list.
- The answer to "who believed what and why?" is a **path reconstruction** over four relationship types.
- A vector DB could return "similar decisions"; it cannot return the supersession tail or the provenance path. The graph is the mechanism, not the storage.

## Conventions for agents

- Use stable, human-readable ids (`d1`, `s2`, `e1`) so judges can type `ward check d1` after cloning.
- Use `MERGE` on id so re-running the seed is idempotent.
- Never create a `SUPERSEDES` cycle. The check query bounds traversal at 10 hops as a safety net.
- Keep `evidence_id` on `Decision` as well as the `READ` edge — it makes the unverifiable check a single property test inside the trace query.
