# Prompts Used With Relate

This file records the Cypher queries submitted to Relate during Ward's
development, the reason for each query, and what it verified. The queries are
the ones used to build and check the committed `ward.rl` store.

All counts below are from the seeded graph. The confirmed totals are
**15 nodes and 20 relationships**.

---

## 1. Schema Design — Named Uniqueness Constraints

**Purpose:** Prevent duplicate nodes and give `SHOW CONSTRAINTS` stable names so
`schema.py` can skip constraints that already exist.

**Query (one representative; all five use the same shape):**

```cypher
CREATE CONSTRAINT ward_decision_id IF NOT EXISTS
FOR (d:Decision) REQUIRE d.id IS UNIQUE
```

The other four names are `ward_step_id`, `ward_evidence_id`, `ward_agent_id`,
and `ward_task_id`.

**What we learned:** Named constraints are not required by this Relate build —
an unnamed `CREATE CONSTRAINT IF NOT EXISTS FOR ...` is accepted — but named
constraints are useful: the name is stable, `SHOW CONSTRAINTS` can report it,
and `create_schema()` can skip it on a second build. The deterministic string
ids are still the real uniqueness guarantee.

---

## 2. Seed Verification — Node Count

**Purpose:** Confirm every node was created and that a second build does not
duplicate anything.

**Query:**

```cypher
MATCH (n)
RETURN labels(n)[0] AS label, count(*) AS n
ORDER BY label
```

**Expected result:**

| label | count |
|---|---:|
| Agent | 2 |
| Decision | 3 |
| Evidence | 2 |
| Run | 3 |
| Step | 4 |
| Task | 1 |

**Confirmed total:** 15 nodes. Running `python build_store.py` twice leaves
these counts unchanged.

---

## 3. Seed Verification — Relationship Count

**Purpose:** Confirm every relationship was created in the right direction and
that a second build does not duplicate edges.

**Query:**

```cypher
MATCH ()-[r]->()
RETURN type(r) AS rel, count(*) AS n
ORDER BY rel
```

**Expected result:**

| rel | count |
|---|---:|
| BASED_ON | 2 |
| HAS_RUN | 3 |
| HAS_STEP | 4 |
| PERFORMED | 4 |
| PRODUCED | 2 |
| READ | 2 |
| SUPERSEDES | 1 |
| USED_DECISION | 2 |

**Confirmed total:** 20 relationships.

> Correction from an earlier draft: `PRODUCED` is **2**, not 3. `dec-3` has no
> producing step by design, so there is no `PRODUCED` edge for it.

---

## 4. Verifying the Critical Stale Link

**Purpose:** Confirm the edge that drives the whole demo — `step-3` used
`dec-1`, which is now superseded.

**Query:**

```cypher
MATCH (s:Step {id: 'step-3'})-[:USED_DECISION]->(d:Decision)
RETURN s.id AS step, d.id AS decision, d.status AS status
```

**Expected result:**

| step | decision | status |
|---|---|---|
| step-3 | dec-1 | superseded |

If this edge is missing, `ward trace step-3` has nothing to trace.

---

## 5. Verifying the Supersession Direction

**Purpose:** Confirm `SUPERSEDES` points newer → older, which is the direction
`ward check` relies on.

**Query:**

```cypher
MATCH (newer:Decision)-[:SUPERSEDES]->(older:Decision)
RETURN newer.id AS newer, older.id AS older
```

**Expected result:**

| newer | older |
|---|---|
| dec-2 | dec-1 |

**What we learned:** Direction matters. `(dec-2)-[:SUPERSEDES]->(dec-1)` means
"dec-2 supersedes dec-1." `ward check` starts at the queried decision and walks
**incoming** `SUPERSEDES` edges (`<-[:SUPERSEDES*1..]`) to find anything newer.
Reversing this traversal would make `ward check dec-2` report `STALE` instead
of `CURRENT`.

---

## 6. Ward Check — Staleness Query

**Purpose:** Find the current leaf of the supersession chain and measure how
many hops behind the queried decision is.

**Final query:**

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       current.made_at AS current_made_at,
       length(path) AS hops_behind
```

**What it does:**

- Starts at the queried decision.
- Walks reverse `SUPERSEDES` edges, so it finds decisions that supersede it
  transitively.
- Keeps only nodes with zero in-degree on the supersession subgraph — the
  topological sources, i.e. current decisions.
- Returns the current decision and the exact path length.

**Tests:**

```cypher
-- dec-1 is one hop behind dec-2
MATCH path = (d:Decision {id: 'dec-1'})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current, length(path) AS hops_behind

-- dec-2 is already current: no rows
MATCH path = (d:Decision {id: 'dec-2'})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current, length(path) AS hops_behind
```

A separate in-memory probe with `d1 ← d2 ← d3` confirmed the traversal is
variable-length: `d1` → `d3` at 2 hops, `d2` → `d3` at 1 hop, and `d3` →
`CURRENT`.

---

## 7. Ward Check — Existence Check

**Purpose:** Distinguish `NOT_FOUND` from `CURRENT`. Without this query, a
missing ID produces no staleness rows and can silently fall through to
`CURRENT`.

**Query:**

```cypher
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id,
       d.summary AS summary,
       d.status AS status,
       d.made_at AS made_at
LIMIT 1
```

**Why it exists:** This is the guard against the silent-`CURRENT` failure mode.
The existence check runs first; if it returns no rows, `ward check` returns
`NOT_FOUND` and never runs the staleness query. That is why
`python -m ward check dec-999` exits 2 instead of printing `CURRENT dec-999`.
It also returns the summary and timestamps used by `--verbose`.

---

## 8. Ward Trace — Backward Traversal

**Purpose:** Reconstruct what a step believed, who decided it, what evidence
grounded it, and which run/step produced it.

**Final query:**

```cypher
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)
OPTIONAL MATCH (origin_step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (producing_run:Run)-[:HAS_STEP]->(origin_step)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision,
       d.summary AS what_was_decided,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary,
       origin_step.id AS origin_step_id,
       origin_step.name AS origin_step_name,
       producing_run.id AS producing_run_id,
       producing_run.started AS producing_run_started,
       e.id AS read_evidence_id,
       direct_ev.id AS based_on_evidence_id
```

**What `OPTIONAL MATCH` does here:**

- Not every decision has a producing step (`dec-3` was recorded inline).
- Not every producing step read evidence (the demo's `step-3` did not).
- `OPTIONAL MATCH` keeps the row and returns null for a missing path instead of
  dropping the decision.
- `coalesce()` prefers the direct `BASED_ON` evidence over evidence read by the
  producing step.

**Expected result for `step-3`:** `dec-1`, `agent-a`, `ev-1`, origin
`step-1`, producing run `run-1`. For `step-4`, the same query returns `dec-3`
with null evidence, which is what triggers the unverifiable warning.

---

## 9. Unverifiable Detection — Confirming `dec-3` Has No Evidence

**Purpose:** Verify both evidence paths are empty for `dec-3` before trusting
the unverifiable flag.

**Query:**

```cypher
MATCH (d:Decision {id: 'dec-3'})
OPTIONAL MATCH (d)-[:BASED_ON]->(e:Evidence)
OPTIONAL MATCH (d)<-[:PRODUCED]-(s:Step)-[:READ]->(re:Evidence)
RETURN d.id AS id, e.id AS direct_evidence, re.id AS step_evidence
```

**Expected result:**

| id | direct_evidence | step_evidence |
|---|---|---|
| dec-3 | null | null |

If either column returned a value, `ward trace step-4` would not be
unverifiable.

---

## 10. Step Lookup — Distinguishing Missing Steps

**Purpose:** A missing step must produce a clean `NOT_FOUND` (stderr, exit 2),
not an empty trace that looks like a valid zero-decision result.

**Query:**

```cypher
MATCH (s:Step {id: $step_id})
OPTIONAL MATCH (r:Run)-[:HAS_STEP]->(s)
RETURN s.id AS id,
       s.name AS name,
       s.description AS description,
       r.id AS run_id,
       r.started AS run_started
LIMIT 1
```

**Expected result for `step-3`:** `step-3`, `write-payment-call`,
`run-2`, `2026-11-15`. For `step-999`, no rows, so `ward trace` exits 2 before
running the provenance query.

---

## 11. Listing Decisions — `ward check --list`

**Purpose:** Give the `NOT_FOUND` error a recovery path. The CLI points users
to this query when an ID does not exist.

**Query:**

```cypher
MATCH (d:Decision)
RETURN d.id AS id, d.summary AS summary, d.status AS status
ORDER BY d.id
```

**Expected result:** `dec-1` (superseded), `dec-2` (current), `dec-3`
(current).

---

## 12. Full Graph Inspection

**Purpose:** Development utility for checking the complete graph shape and edge
directions at a glance.

**Query:**

```cypher
MATCH (n)-[r]->(m)
RETURN labels(n)[0] AS from_type, n.id AS from_id,
       type(r) AS relationship,
       labels(m)[0] AS to_type, m.id AS to_id
ORDER BY type(r), from_id
```

**What we used it for:** Confirm that `SUPERSEDES` points `dec-2 → dec-1`,
that `USED_DECISION` points `step-3 → dec-1`, and that no accidental edges
connect the wrong node types.
