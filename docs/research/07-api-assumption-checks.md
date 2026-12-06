# API assumption checks — risk retired before Prototype

Three assumptions were verified against Relate's published docs and repo before any implementation. Two confirmed safe, one needed a syntax adjustment, one composition was untested and has been replaced with a locked fallback. **This removes the last conditional branch from the plan.**

## Results

| Assumption | Status | Agent action |
|---|---|---|
| `read_only=True` | ✅ Confirmed | Use as written — `relate.connect("./ward.rl", read_only=True)` |
| `CREATE CONSTRAINT ... REQUIRE ... IS UNIQUE` | ⚠️ Syntax tweak | Name the constraint **before** `IF NOT EXISTS`; if it still errors, drop all constraint lines |
| `EXISTS {}` + `shortestPath()` composed | ⚠️ Untested composition | **Do not use.** Locked query is the named-path fallback instead |

## 1. `read_only=True` — confirmed safe

The PyPI docs for `relate-db` explicitly state "use `read_only=True` for readers". The persistence table shows: **Read-only — load once, refuse writes and checkpoints**, with syntax `relate.connect("./friends", read_only=True)`. The Ruby client docs confirm the same `read_only` option across language bindings ("Load once and refuse writes and checkpoints (default false)").

**Verdict:** `cli.py` and `demo/run_ward.py` can use `read_only=True` exactly as planned. No change.

## 2. Constraints — syntax tweak, with zero-cost fallback

Relate's own repo confirms constraints exist and are actively worked on. A recent PR tests the syntax `CREATE CONSTRAINT null IF NOT EXISTS FOR (n:L1) REQUIRE n.p1 IS UNIQUE` against the Relate parser — the **Neo4j 5+ / GQL form**, where the constraint **name comes before `IF NOT EXISTS`**.

The earlier draft used the older Neo4j 4.x form without a name. Correct form:

```cypher
CREATE CONSTRAINT ward_decision_id IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE
```

**Required names:** `ward_decision_id`, `ward_step_id`, `ward_evidence_id`, `ward_task_id`, `ward_run_id`, `ward_agent_id`.

**Fallback (zero cost):** if any constraint errors at runtime, **drop all constraint lines from `schema.py`**. Deterministic string IDs already guarantee uniqueness by construction, so constraints are nice-to-haves only. Belt-and-suspenders shape:

```python
def create_schema(conn):
    """Idempotent schema + constraints. Run once."""
    constraints = [
        "CREATE CONSTRAINT ward_decision_id IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE",
        "CREATE CONSTRAINT ward_step_id IF NOT EXISTS FOR (s:Step) REQUIRE s.id IS UNIQUE",
        "CREATE CONSTRAINT ward_evidence_id IF NOT EXISTS FOR (e:Evidence) REQUIRE e.id IS UNIQUE",
        "CREATE CONSTRAINT ward_task_id IF NOT EXISTS FOR (t:Task) REQUIRE t.id IS UNIQUE",
        "CREATE CONSTRAINT ward_run_id IF NOT EXISTS FOR (r:Run) REQUIRE r.id IS UNIQUE",
        "CREATE CONSTRAINT ward_agent_id IF NOT EXISTS FOR (a:Agent) REQUIRE a.id IS UNIQUE",
    ]
    for stmt in constraints:
        try:
            conn.execute(stmt)
        except Exception as e:
            print(f"Constraint skipped (non-fatal): {e}")
    conn.commit()
```

## 3. `EXISTS {}` + `shortestPath()` — individually supported, composition untested

- **shortestPath:** confirmed working. Release notes: "every spelling of a shortest-path query — the `shortestPath()` expression, SHORTEST k selectors, quantified relationships — now rides the dedicated shortest-route engine". jexp (Michael Hunger, a judge) has landed shortest-path validation fixes in `relatedb/relate` (PR #177).
- **EXISTS {}:** confirmed working. Release notes: "EXISTS over two MATCH clauses agrees with COUNT on relationship uniqueness".
- **Composition in the exact `ward check` query:** NOT confirmed — `NOT EXISTS {}` as a filter inside a `MATCH` with a variable-length pattern, plus `shortestPath()` in `RETURN` referencing both endpoints.

### Decision: lock the fallback as primary, no branch

Have Agent 2 "test then decide" would create a branch point that can eat time mid-build. The fallback was locked in advance:

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
```

Reasons:

- Semantically identical for a linear chain — all the demo needs.
- One fewer untested composition to debug under time pressure.
- `shortestPath()` only earns its keep with branching supersession DAGs, which are explicitly out of scope.
- `NOT (pattern)` is the older, universally supported pattern-predicate syntax; `length(path)` on a named path is exact because there is one chain per decision.

Running the old composed query out of curiosity is permitted **only if spare time exists** and must not change any code path.

## Newly discovered gap: missing IDs must not read as CURRENT

`ward_check`'s earlier shape returned `CURRENT` for both a live decision and a nonexistent ID, because both produce zero rows. A judge typing `dec-999` would read that as a bug.

**Required behavior (locked):**

- `ward check dec-2` (live) → `CURRENT` — must be exercised once in testing, not assumed.
- `ward check dec-999` (missing) → `NOT_FOUND` with a clear message.

**Existence check first:**

```cypher
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id
LIMIT 1
```

**Implementation shape for Agent 2:**

```python
def ward_check(conn, decision_id: str) -> dict:
    # 1) existence check
    exists = conn.execute(
        "MATCH (d:Decision {id: $decision_id}) RETURN d.id AS id LIMIT 1",
        {"decision_id": decision_id},
    ).fetchone()

    if not exists:
        return {
            "status": "NOT_FOUND",
            "decision_id": decision_id,
            "message": f"Decision '{decision_id}' not found in store.",
        }

    # 2) staleness check (locked named-path query)
    row = conn.execute(
        """
        MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
        WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
        RETURN current.id AS current_decision,
               current.summary AS current_summary,
               length(path) AS hops_behind
        """,
        {"decision_id": decision_id},
    ).fetchone()

    if row:
        return {
            "status": "STALE",
            "decision_id": decision_id,
            "current_decision": row["current_decision"],
            "current_summary": row["current_summary"],
            "hops_behind": row["hops_behind"],
        }

    return {"status": "CURRENT", "decision_id": decision_id}
```

**CLI output expectations:**

- `NOT_FOUND`: single-line error to stderr + exit code `2` recommended (returning the status alone is acceptable if avoiding scope creep)
- `CURRENT`: `CURRENT dec-2`
- `STALE`: `STALE dec-1 -> dec-2 (hops_behind=1)`

## Agent 2 marching orders (for Prototype)

1. Replace the staleness query with the **named-path** version above — no branching.
2. Add the **existence check**; return `{"status": "NOT_FOUND"}` when absent.
3. Spend 2 minutes tops running: `check dec-2` → CURRENT, `check dec-999` → NOT_FOUND, `check dec-1` → STALE with `dec-2`.
4. If spare time only: try the composed query for curiosity; do not gate anything on it.

**No implementation has been authorized in this phase.** These are handoff notes.
