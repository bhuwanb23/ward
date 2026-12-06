# The two Cypher operations

Both queries are **verified against Relate 1.5.0** (see `../research/04-relate-hands-on.md`). Canonical files: `../../neo_db/queries/check_stale.cypher` and `../../neo_db/queries/trace_provenance.cypher`. Python wrappers: `../../ward/queries.py`. If you change one, change both and run `python -m pytest tests/`.

## 1. Pre-action staleness check

```cypher
MATCH (d:Decision {id: $id})
OPTIONAL MATCH (d)-[:SUPERSEDES*1..10]->(newer:Decision)
WITH d, [n IN collect(DISTINCT newer) WHERE n IS NOT NULL] AS chain
RETURN d.id AS checked_id, d.statement AS original, size(chain) AS hops,
       CASE WHEN size(chain) = 0 THEN [d.id]
            ELSE [n IN chain WHERE NOT (n)-[:SUPERSEDES]->(:Decision) | n.id] END AS current_ids,
       CASE WHEN size(chain) = 0 THEN [d.statement]
            ELSE [n IN chain WHERE NOT (n)-[:SUPERSEDES]->(:Decision) | n.statement] END AS current_statements,
       size(chain) > 0 AS stale
```

**Contract**

| Field | Type | Meaning |
|---|---|---|
| `checked_id` | str | The decision that was checked |
| `original` | str | Its statement |
| `hops` | int | Number of supersessions forward |
| `current_ids` | list[str] | Tail decision(s); itself when not stale |
| `current_statements` | list[str] | Tail statements |
| `stale` | bool | True if any `SUPERSEDES` edge was found |

**Why it works:** `collect(DISTINCT newer)` gathers every decision reachable forward; filtering to nodes with no outgoing `SUPERSEDES` yields the current head. The `CASE` handles the zero-hop case so a current decision still reports itself. The `*1..10` bound is a safety net against a malformed cycle.

**Verified outputs**

```
ward check d1 -> stale=True,  hops=1, current_ids=['d2'], current_statements=['use v2']
ward check d2 -> stale=False, hops=0, current_ids=['d2'], current_statements=['use v2']
```

## 2. Post-hoc provenance trace

```cypher
MATCH (s:Step {id: $id})
OPTIONAL MATCH (s)-[:USED_DECISION]->(used:Decision)
OPTIONAL MATCH (s)-[:READ]->(ev:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(s)
OPTIONAL MATCH (r:Run)-[:HAS_STEP]->(s)
OPTIONAL MATCH (t:Task)-[:HAS_RUN]->(r)
WITH s, a, r, t,
     [u IN collect(DISTINCT used) WHERE u IS NOT NULL] AS decisions,
     [e IN collect(DISTINCT ev) WHERE e IS NOT NULL] AS evidence
RETURN s.id AS step_id, s.action AS action, a.name AS agent, t.title AS task, r.id AS run_id,
       [u IN decisions | {id: u.id, statement: u.statement, status: u.status, evidence_id: u.evidence_id}] AS decisions_used,
       [e IN evidence | {id: e.id, content: e.content, source: e.source}] AS evidence_read,
       [u IN decisions WHERE u.evidence_id IS NULL | u.id] AS unverifiable_decision_ids
```

**Contract**

| Field | Type | Meaning |
|---|---|---|
| `step_id`, `action` | str | The step being traced |
| `agent`, `task`, `run_id` | str/None | Attribution and context |
| `decisions_used` | list[dict] | `{id, statement, status, evidence_id}` for each relied-on decision |
| `evidence_read` | list[dict] | `{id, content, source}` for each evidence node read |
| `unverifiable_decision_ids` | list[str] | Decisions with no evidence — the "exceptions made visible" output |

**Why it works:** four independent `OPTIONAL MATCH` arms are collapsed with `collect(DISTINCT ...)`, then nulls are filtered in a list comprehension. Without that filter, a missing evidence node produces a bogus `{id: None}` row. The final list comprehension is the ABK-aligned exception report.

## CLI invocation from PowerShell

Use single quotes so PowerShell doesn't expand `$id`:

```powershell
relate -d .\neo_db\ward.rl --read-only --mode table 'MATCH (d:Decision {id: $id}) RETURN d.statement' --param id=d1
```
