# The two Cypher operations — LOCKED, verbatim

Canonical design: `../process/06-locked-spec.md`. These statements were accepted with **no changes**. Earlier query drafts are superseded (they walked `SUPERSEDES` in the opposite direction).

## 1. `ward check` — pre-action staleness check

```cypher
MATCH (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT EXISTS { (current)<-[:SUPERSEDES]-(:Decision) }
RETURN current.id AS current_decision, current.summary AS current_summary,
       length(shortestPath((d)<-[:SUPERSEDES*]-(current))) AS hops_behind
```

**Contract**

- Rows returned → the queried decision is **STALE**. Return:
  `{status: "STALE", queried_decision, current_decision, current_summary, hops_behind}`
- No rows → the decision is **CURRENT**. Return:
  `{status: "CURRENT", queried_decision}`

**How it works:** starting at `d`, walk incoming `SUPERSEDES` edges (newer → older, so incoming from `d` means *newer than d*) to any reachable decision. `WHERE NOT EXISTS { (current)<-[:SUPERSEDES]-(:Decision) }` keeps only the head of the chain — the decision with nothing newer than it. `shortestPath` reports the hop count.

**Expected result on the seeded graph:** `ward_check(conn, "dec-1")` → STALE, current `dec-2`, 1 hop behind. `ward_check(conn, "dec-2")` → CURRENT.

## 2. `ward trace` — post-hoc provenance reconstruction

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

**Contract** — returns a list of dicts:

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

**How it works:** `USED_DECISION` finds what the step relied on; `PRODUCED`/`READ` reconstruct the original step's evidence; `BASED_ON` gives the direct edge; `Agent → PERFORMED` gives attribution; `coalesce` prefers the direct evidence and falls back to the step-read evidence. A decision with neither (`dec-3`) returns null evidence and `verifiable: False`.

**Expected result on the seeded graph:** `ward_trace(conn, "step-3")` → `dec-1`, `Agent A`, `ev-1`, verifiable. `ward_trace(conn, "step-4")` → `dec-3`, null evidence, **unverifiable**.

## CLI shape (to build at Prototype)

```
python -m ward check dec-1
python -m ward trace step-3
```

`ward/cli.py` uses argparse with `command ∈ {check, trace}`, an `id` argument, and `--store` defaulting to the committed `.rl` file. Output JSON for machine readability. `ward/__main__.py` enables `python -m ward ...`.

## Verification note

To be checked at build time, not assumed: whether `relate.connect(path, read_only=True)` is a supported keyword in 1.5.0. If not, open normally and issue no writes in the read commands, documenting that choice.
