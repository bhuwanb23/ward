# Graph schema — LOCKED

Canonical design: `../process/06-locked-spec.md`. This file reflects the final schema, including the `BASED_ON` edge and the corrected `SUPERSEDES` direction. Earlier drafts are superseded.

## Locked schema

```cypher
(:Task)-[:HAS_RUN]->(:Run)-[:HAS_STEP]->(:Step)
(:Step)-[:READ]->(:Evidence)
(:Step)-[:PRODUCED]->(:Decision)
(:Decision)-[:SUPERSEDES]->(:Decision)
(:Decision)-[:BASED_ON]->(:Evidence)
(:Step)-[:USED_DECISION]->(:Decision)
(:Agent)-[:PERFORMED]->(:Step)
```

## Direction convention — critical

`SUPERSEDES` points **from the newer decision to the older one**:

```cypher
(dec-2)-[:SUPERSEDES]->(dec-1)
```

Therefore `ward check` starts at the decision being checked and walks **incoming** `SUPERSEDES` (←) to find the current head. This is the reverse of the earlier provisional scaffold; this direction is authoritative.

## Nodes

| Label | Key property | Other properties | Purpose |
|---|---|---|---|
| `Task` | `id` (`integrate-payments`) | — | The work item |
| `Run` | `id` (`run-1` … `run-3`) | `started` | One session |
| `Step` | `id` (`step-1` … `step-4`) | `action`, `timestamp` | One action in a session |
| `Agent` | `id` (`agent-a`, `agent-b`) | `name` | Who performed a step |
| `Evidence` | `id` (`ev-1`, `ev-2`) | `summary`, `source` | The source a decision rests on |
| `Decision` | `id` (`dec-1`, `dec-2`, `dec-3`) | `summary`, `status` | A decision; `dec-3` has no evidence on purpose |

## Relationships

| Type | Pattern | Meaning |
|---|---|---|
| `HAS_RUN` | `Task → Run` | Three sequential sessions on one task |
| `HAS_STEP` | `Run → Step` | Steps within a session |
| `PERFORMED` | `Agent → Step` | Attribution |
| `READ` | `Step → Evidence` | What the step consulted |
| `PRODUCED` | `Step → Decision` | What the step decided |
| `SUPERSEDES` | `Decision → Decision` (new → old) | Staleness chain |
| `BASED_ON` | `Decision → Evidence` | **Direct provenance edge** — one hop from decision to source |
| `USED_DECISION` | `Step → Decision` | What a later step relied on — what `check` guards |

## The demo's critical edge

```cypher
(step-3)-[:USED_DECISION]->(dec-1)
```

Session B's step relies on the stale decision. If this edge is seeded wrong, nothing works.

## Why `BASED_ON` matters for the 30-point criterion

Without it, provenance is `Decision ← PRODUCED ← Step → READ → Evidence` — two hops through a step. With it, a judge opening the `.rl` file sees `Decision → Evidence` directly, and the `ward trace` query is cleaner. The rubric explicitly names "how easily judges can ... explore with Relate working as described"; a visible one-hop chain earns that.

## Exceptions made visible

`dec-3` ("Set timeout to 30s for payment calls") deliberately has **no `BASED_ON` edge** and no `READ` edge from its producing step. `ward trace step-4` therefore returns `verifiable: false` / null evidence — answering ABK's public emphasis on making exceptions visible.

## Seed details

Exact node and relationship lists, including all properties, are in `../ops/04-prototype-handoff.md`.
