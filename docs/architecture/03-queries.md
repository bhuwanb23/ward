# The two operations — and the temporal annotation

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
| `NOT_FOUND` | existence check returns nothing | `{status: "NOT_FOUND", decision_id, message, action: "stop", suggestions, affected_steps}`; error to stderr, exit code 2 |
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

## 3. Temporal annotation — `ward trace --at YYYY-MM-DD`

This is a flag on `trace`, not a third operation. It answers a different question from today's staleness: *was the decision current when the step acted?*

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(newer:Decision)
WHERE newer.made_at <= $at
RETURN newer.id AS id, newer.made_at AS made_at,
       newer.summary AS summary, length(path) AS hops
ORDER BY newer.made_at DESC, hops ASC
```

If the decision itself was made after `$at`, it is `NOT_YET_MADE`. If newer decisions exist on or before `$at`, it is `STALE_AT_TIME`; otherwise `CURRENT_AT_TIME`. The query is mirrored in `neo_db/queries/temporal_trace.cypher`.

## 4. Batch stale audit — `ward check --stale`

This is a flag on `check`, not a new operation. It runs the existing staleness check for every Decision and returns only the `STALE` results, ordered by decision ID. `--json` returns `{status, count, decisions}`. The command exits 0 on success; the per-row `action` tells the caller what to do. `--fail-on-stale` changes the exit code to 3.

## 4a. Coverage audit — `ward check --coverage`

The coverage query adds direct and producing-step evidence links to each Decision:

```cypher
MATCH (d:Decision)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct:Evidence)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin:Step)-[:READ]->(read:Evidence)
WITH d,
     count(DISTINCT direct) AS direct_evidence,
     count(DISTINCT read) AS read_evidence
RETURN d.id AS id, d.summary AS summary, d.status AS status,
       direct_evidence + read_evidence > 0 AS verified
ORDER BY d.id
```

The report combines those rows with `list_stale`. An unverified decision has no evidence link at all; Ward reports the gap instead of treating the decision as proven.

## 4b. Manifest audit — `ward check --manifest FILE`

A manifest is a plain-text list of Decision IDs (one per line, `#` comments allowed) or JSON (a list, or an object with `decisions` / `decision_ids`). Each ID goes through the same `ward_check`. A missing ID exits 2; `--fail-on-stale` exits 3 when a stale row exists.

## 4c. Impact and suggestions

Every `ward_check` result includes `affected_steps` from:

```cypher
MATCH (s:Step)-[:USED_DECISION]->(:Decision {id: $decision_id})
RETURN s.id AS id, s.name AS name
ORDER BY s.id
```

`NOT_FOUND` also returns close IDs from `difflib`. The guard still stops; the suggestions are only a recovery aid.

## 4d. Trace path and handoff

`trace_path` builds unique citation edges from the trace rows:
`USED_DECISION`, `BASED_ON`, `PRODUCED`, `PERFORMED`, `READ`, and `HAS_STEP`. The JSON payload and MCP tool return this as `path`. `trace --handoff` wraps the same rows in a compact next-agent brief; `--fail-on-unverifiable` exits 3 when any row has no evidence.

## 5. Full graph view — `ward viz`

The optional view now loads all nodes and all relationships, not only Decisions and `SUPERSEDES`. Node colors follow label; superseded Decisions are red and current Decisions are green. Relationship captions use the relationship type. It remains a read-only convenience, not a third core operation.

## 6. MCP interface

`ward/mcp_server.py` exposes the same two operations as read-only MCP tools over stdio:

- `ward_check {decision_id}`
- `ward_trace {step_id, at?}`

The server validates arguments, opens the store with `read_only=True`, and returns the same JSON objects as the CLI's `--json` mode. It is an interface, not a third operation. It uses only the standard library and does not listen on a network port. The store path comes from `--store` or `WARD_STORE`, defaulting to `ward.rl`.

It also exposes read-only resources `ward://decisions` and `ward://schema`, and prompts `check-before-edit` and `handoff-after-step`. These are context helpers, not tools.

## CLI shape (to build at Prototype)

```
python -m ward check dec-1     # STALE dec-1 -> dec-2 (hops_behind=1)
python -m ward check dec-2     # CURRENT dec-2
python -m ward check dec-999   # NOT_FOUND (stderr, exit 2)
python -m ward trace step-3
python -m ward trace step-3 --at 2026-11-20   # CURRENT_AT_TIME
python -m ward check dec-1 --json             # action: redirect, affected_steps
python -m ward check --coverage               # stale + unverified
python -m ward check --manifest session.txt   # audit a session list
python -m ward trace step-3 --handoff         # next-agent brief
python -m ward trace step-4 --fail-on-unverifiable  # exit 3
```

`ward/cli.py` routes `command ∈ {check, trace}` and defaults `--store` to the committed `.rl`. It uses a small manual argument parser, not argparse. Open the store with `relate.connect(path, read_only=True)` — **confirmed supported**. `--json`, `--at`, `--stale`, `--coverage`, `--manifest`, `--handoff`, `--fail-on-stale`, and `--fail-on-unverifiable` are optional flags on the existing operations.

## Prototype verification list (Agent 2, ~2 minutes)

- `check dec-2` → CURRENT
- `check dec-999` → NOT_FOUND
- `check dec-1` → STALE with `dec-2`
- Optional, non-gating: try the old composed query for curiosity; do not change code paths.
