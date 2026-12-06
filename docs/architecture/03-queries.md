# The two Cypher operations — FINAL

Narrative source of truth: `../process/07-final-idea-document.md`. Technical spec: `../process/06-locked-spec.md`. API verification: `../research/07-api-assumption-checks.md`. Earlier query drafts are superseded.

## 1. `ward check` — pre-action staleness guard

**Step 1 — existence check (always runs first):**

```cypher
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id
LIMIT 1
```

**Step 2 — staleness query (locked, named-path version — no conditional fallback):**

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
```

`SUPERSEDES` points newer → older, so the query walks **incoming** edges from the decision under check to find the head of the chain (the decision with nothing newer than it). `length(path)` on a named path equals hop count because the demo's chain is linear.

### Three output states — no silent misclassification

| State | Condition | Return / CLI |
|---|---|---|
| `NOT_FOUND` | existence check returns nothing | `{status: "NOT_FOUND", decision_id, message}`; error to stderr, exit code 2 recommended |
| `STALE` | existence check passes, staleness query returns a row | `{status: "STALE", decision_id, current_decision, current_summary, hops_behind}`; print `STALE dec-1 -> dec-2 (hops_behind=1)` |
| `CURRENT` | exists, but no incoming `SUPERSEDES` | `{status: "CURRENT", decision_id}`; print `CURRENT dec-2` |

`ward check dec-999` must **never** return CURRENT — a judge typing a wrong id will read that as a bug. `ward check dec-2` must be exercised once in testing, not merely assumed.

### Why not `NOT EXISTS {}` + `shortestPath()`

Both features are individually supported in Relate, but their composition in this exact query was never confirmed. The named-path form is semantically identical for a linear chain, has one fewer untested composition to debug under time pressure, and removes the last conditional branch in the plan. See `../research/07-api-assumption-checks.md`.

## 2. `ward trace` — post-hoc forensic provenance

```cypher
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision, d.summary AS what_was_decided,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary
```

Returns a list of dicts:

```python
{
  "decision": "dec-1",
  "what_was_decided": "Use /api/v1/charge ...",
  "decided_by": "Agent A",
  "evidence_id": "ev-1",
  "evidence_summary": "Client B integration docs v1.2 ...",
  "verifiable": True,          # evidence_id is not None
}
```

`coalesce` prefers the direct `BASED_ON` evidence, falling back to the step-read evidence. A decision with neither (`dec-3`) returns null evidence → **unverifiable**, which is the deliberate exception case.

Expected on the seeded graph: `trace step-3` → `dec-1`, Agent A, `ev-1`, verifiable; `trace step-4` → `dec-3`, null evidence, unverifiable.

## CLI shape (to build at Prototype)

```
python -m ward check dec-1     # STALE dec-1 -> dec-2 (hops_behind=1)
python -m ward check dec-2     # CURRENT dec-2
python -m ward check dec-999   # NOT_FOUND (stderr, exit 2)
python -m ward trace step-3
```

`ward/cli.py` uses argparse with `command ∈ {check, trace}` and `--store` defaulting to the committed `.rl`. Open the store with `relate.connect(path, read_only=True)` — **confirmed supported**.

## Prototype verification list (Agent 2, ~2 minutes)

- `check dec-2` → CURRENT
- `check dec-999` → NOT_FOUND
- `check dec-1` → STALE with `dec-2`
- Optional, non-gating: try the old composed query for curiosity; do not change code paths.
