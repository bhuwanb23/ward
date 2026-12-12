# 🏗️ Ward — Architecture Document (Final)

> **Canonical agent reference.** This is the single unambiguous architecture document for Ward. Every agent reads sections 3–6 before writing anything. Anything not in this document is out of scope for this sprint. Earlier architecture drafts are subordinate.
>
> **Phase note:** this document was produced during the drafting phase. Per the standing directive, **Prototype has not started and no code has been written.** The "immediate status check" in the source discussion assumed Day 1 was underway; that assumption is not true for this workspace. Agents are dispatched only when the team lead / user calls Prototype.

---

## 1. System Overview

Ward is a **two-operation graph guard** for multi-agent coding workflows, backed by a single-file Relate property graph store (`ward.rl`).

```
┌─────────────────────────────────────────────────────────┐
│                     CLI  (ward/)                        │
│         ward check <decision_id>                        │
│         ward trace <step_id>                            │
└────────────────────┬────────────────────────────────────┘
                     │  Python function calls
┌────────────────────▼────────────────────────────────────┐
│               Core Logic Layer                          │
│    check.py  ──────── ward_check(conn, id)              │
│    trace.py  ──────── ward_trace(conn, id)              │
└────────────────────┬────────────────────────────────────┘
                     │  relate DB-API 2.0 (conn.execute)
┌────────────────────▼────────────────────────────────────┐
│           Relate Store  (ward.rl)                       │
│   Single-file persistent property graph                 │
│   Cypher queries, in-process via PyO3                   │
│   Append-only  ·  One writer  ·  Read-only copies OK    │
└─────────────────────────────────────────────────────────┘
```

**No server. No daemon. No network hop.** `relate.connect("ward.rl")` opens the store in-process.

## 2. Tech Stack (Locked — Non-Negotiable)

| Layer | Technology | Version / Notes |
|---|---|---|
| **Graph store** | `relate-db` | `==1.5.0` — pip install only |
| **Query language** | Cypher (via Relate) | Variable-length paths, EXISTS{}, named paths |
| **Runtime** | Python | 3.10+ |
| **CLI** | Manual parser in `ward/cli.py` | `python -m ward check / trace`; no argparse dependency |
| **HTTP stub** | `http.server` (stdlib) | Port 8410, no external deps |
| **Demo scripts** | Plain Python + `requests` | `demo/run_baseline.py`, `demo/run_ward.py` |
| **Stretch viz** | `neo4j-viz` | Day 2–3 only, never blocks core |
| **Serialization** | Human text by default; `--json` for stdout | Both operations emit a JSON contract on request |

**Zero external dependencies for core path.** `requests` only needed for demo scripts hitting the stub.

> Reconciliation: the locked `ward check` query uses the **named-path** form (`MATCH path … WHERE NOT (pattern) … length(path)`), not the `EXISTS {}` + `shortestPath()` composition. `EXISTS{}` remains a supported Cypher capability, not the shipped query. Python floor is **3.10+** — this supersedes the earlier `>=3.9` note. See `../research/07-api-assumption-checks.md`.

## 3. Component Map

```
ward/
│
├── schema.py        → CREATE constraints + node/rel definitions
│                      (PROV-DM mapping comments required)
│
├── seed.py          → Writes all nodes + rels → ward.rl
│                      Idempotent (MERGE, not CREATE)
│
├── check.py         → ward_check(conn, decision_id) → dict
│                      Returns: STALE | CURRENT | NOT_FOUND
│
├── trace.py         → ward_trace(conn, step_id) → list[dict]
│                      Returns: decision chain + evidence + agent
│
├── cli.py           → command router + policy flags
├── mcp_server.py    → read-only MCP tools, resources, prompts
│                      check → check.py, trace → trace.py
│
└── __main__.py      → Entry point: python -m ward <cmd> <id>

stub/
└── server.py        → POST /api/v1/charge → 410 Gone
                       POST /api/v2/charge → 200 OK

demo/
├── run_baseline.py  → Reads decisions.md → calls v1 → HTTP 410
└── run_ward.py      → Calls ward_check(dec-1) → STALE
                       → redirects to dec-2 → calls v2 → HTTP 200
```

## 4. Graph Schema (W3C PROV-DM Aligned)

```
(:Task)-[:HAS_RUN]->(:Run)-[:HAS_STEP]->(:Step)
(:Step)-[:READ]->(:Evidence)
(:Step)-[:PRODUCED]->(:Decision)
(:Decision)-[:SUPERSEDES]->(:Decision)
(:Decision)-[:BASED_ON]->(:Evidence)
(:Step)-[:USED_DECISION]->(:Decision)
(:Agent)-[:PERFORMED]->(:Step)
```

### PROV-DM Mapping

| Ward Node/Rel | PROV-DM Equivalent | Notes |
|---|---|---|
| `Decision`, `Evidence` | `prov:Entity` | Things that exist and can be used |
| `Step` | `prov:Activity` | Work done by an agent |
| `Agent` | `prov:Agent` | Who did it |
| `PRODUCED` | `prov:wasGeneratedBy` | Step created a Decision |
| `READ`, `USED_DECISION` | `prov:used` | Step consumed something |
| `SUPERSEDES` | `prov:wasDerivedFrom` + `prov:wasInvalidatedBy` | Fused — supersession implies invalidation |
| `PERFORMED` | `prov:wasAssociatedWith` | Agent ↔ Step |
| `BASED_ON` | `prov:wasDerivedFrom` | Decision grounded in Evidence |

> **Design choice:** `SUPERSEDES` fuses two PROV-DM relations into one edge. Valid simplification for linear decision chains where supersession always implies invalidation.

See `08-prov-and-graph-foundations.md` in `docs/research/` for the full rationale.

## 5. Operation Architecture

### Operation 1 — `ward check` (Staleness Guard)

**Algorithm:** DAG leaf reachability

```
Step 1: Existence check
  MATCH (d:Decision {id: $id}) RETURN d.id LIMIT 1
  → NOT_FOUND if no row

Step 2: Staleness query (named-path traversal)
  MATCH path = (d)<-[:SUPERSEDES*1..]-(current:Decision)
  WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
  RETURN current.id, current.summary, length(path) AS hops_behind
  → STALE if row returned (current ≠ queried node)
  → CURRENT if no row (queried node IS the leaf)
```

**Three states — exhaustive, no silent falls-through:**

```
NOT_FOUND  → decision_id doesn't exist in store
CURRENT    → decision is the DAG leaf (zero in-degree on SUPERSEDES)
STALE      → a newer decision exists; hops_behind tells you how far back
```

**Algorithmic grounding:** The `WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)` clause is a **zero in-degree filter on the SUPERSEDES subgraph** — equivalent to finding topological sources in a DAG. Identical to how Git resolves `HEAD` on a branch. Well-studied, O(depth) traversal, correct at all chain lengths.

### Operation 2 — `ward trace` (Forensic Provenance)

**Algorithm:** Backward derivation-path traversal (PROV-DM §3.3.1)

```
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id, d.summary, a.name, evidence_id, evidence_summary
```

**Walk direction:** Step → Decision → producing Step → Evidence/Agent

**Key behavior — unverifiable detection:** If `dec-3` has no evidence chain, `ward trace` flags it as `⚠ unverifiable — no evidence recorded`. Ward **reports its own coverage gaps** rather than asserting completeness. This is intentional and algorithmically honest.

**Shipped additions (all flags or read-only context):**

- `check` returns `affected_steps` — the Steps that used the Decision.
- `NOT_FOUND` returns close-ID `suggestions`; the guard still stops.
- `check --coverage` reports stale and unverified Decisions.
- `check --manifest FILE` audits a session list.
- `--fail-on-stale` exits 3 for CI.
- `trace --handoff` prints a next-agent brief.
- `trace --json` includes a `path` of citation edges.
- `--fail-on-unverifiable` exits 3 on an evidence gap.
- MCP resources: `ward://decisions`, `ward://schema`.
- MCP prompts: `check-before-edit`, `handoff-after-step`.

## 6. Data Architecture — Seed Scenario

```
Nodes (15):
  Task:     integrate-payments
  Run:      run-1, run-2, run-3
  Agent:    agent-a, agent-b
  Evidence: ev-1 (v1 docs, no v2), ev-2 (v2 changelog, v1 deprecated → 410 after Dec 1)
  Decision: dec-1 (use /api/v1/charge, SUPERSEDED),
            dec-2 (use /api/v2/charge, CURRENT),
            dec-3 (timeout 30s, CURRENT, NO evidence ← unverifiable)
  Step:     step-1 (research), step-2 (update), step-3 (write-payment-call), step-4 (timeout)

Critical relationship:
  (step-3)-[:USED_DECISION]->(dec-1)   ← the stale link the entire demo hinges on
  (dec-2)-[:SUPERSEDES]->(dec-1)       ← chain ward check traverses
```

## 7. Store Architecture

| Property | Value |
|---|---|
| **File** | `ward.rl` — committed to repo, never `.gitignore`'d |
| **Concurrency** | Single-writer. Sequential sessions, not concurrent — by design |
| **Mutation policy** | Append-only. Decisions are **superseded, never deleted or mutated** |
| **Pattern** | Event sourcing applied to a property graph |
| **Why append-only matters** | Full history queryable → forensic trace possible at any point in time |

> **README framing (locked):** "Ward uses sequential sessions, not concurrent writes — most real staleness bugs are exactly this, not a race condition. Single-writer is a design choice, not a limitation."

> **Open item (decision log #24):** the source discussion uses repo-root `ward.rl`; the earlier requirement named a `neo_db/` subfolder. Recommendation remains root store + `neo_db/` for schema/query docs. Needs user confirmation.

## 8. Demo Architecture

```
Terminal Tab A (always running):
  python stub/server.py
  → Listening on port 8410
  → POST /api/v1/charge → 410 Gone
  → POST /api/v2/charge → 200 OK

Terminal Tab B (video recording):
  Shot 1: cat decisions.md              ← flat file, dec-1 looks current
  Shot 2: python demo/run_baseline.py   ← reads decisions.md → v1 → HTTP 410
  Shot 3: [text card]
  Shot 4: python demo/run_ward.py       ← ward_check(dec-1) = STALE → v2 → HTTP 200
  Shot 5: python -m ward trace step-3   ← chain + ⚠ dec-3 unverifiable
  Shot 6: python one-liner querying ward.rl directly
  Shot 7: [end card]
```

**Demo mode:** Deterministic seeded data. Same Relate engine, controlled inputs. No live MCP during recording — reliability over impressiveness.

## 9. Stretch Architecture (Day 2–3 Only)

```
ward/visualize.py
  → Query all nodes + all relationship types
  → Color by label; superseded=red, current=green
  → Build neo4j-viz Node/Relationship objects
  → VG.render() → save ward_graph.html
  → python -m ward viz (optional third command)

Scope rule: Ships only if check+trace are fully working and clean.
            Never in video unless shots 1–6 are already locked.
```

## 10. What the Architecture Does NOT Include

| Thing | Why |
|---|---|
| Hosted / SSE MCP server | Ward ships a read-only stdio MCP server; no network listener |
| REST API | No server, no daemon — Relate is in-process |
| Database migrations | Append-only, no mutations to manage |
| Auth / multi-user | Out of scope — single-writer is the design |
| Docker / containerization | Unnecessary, plain `pip install` |
| Any framework (Flask, FastAPI) | Zero framework deps in core path |

## ✅ Tech Stack Final Confirmation

```
Core:    relate-db==1.5.0  +  Python stdlib only
Demo:    requests (HTTP calls to stub)
Stub:    http.server (stdlib)
Stretch: neo4j-viz (Day 2–3, conditional)
Repo:    GitHub, public, tagged `relate` + `relate-neo4j-hackathon`
```

---

## Appendix A — No-redesign call (locked)

Further debate on the stack is closed. Rationale recorded so it is not reopened:

- **Python performance:** Relate's query engine is Rust compiled via PyO3; Python is only the caller. The graph is 10 nodes / 12 relationships; queries complete in single-digit milliseconds. Performance is not a factor at any scale a judge will test. Past winners in this hackathon used Python; judges expect it.
- **Neo4j vs Relate:** the hackathon requires **Relate**, not Neo4j. Relate uses Cypher syntax but is a different engine — single-file, in-process, no server. `relate-db==1.5.0` is the only graph dependency. Switching to raw Neo4j would disqualify us — 30 of 100 rubric points are "Relate and connected context."
- **Precise choices already locked:** graph store `relate-db==1.5.0`; language Python 3.10+; query engine Cypher via Relate (Rust/PyO3); HTTP stub `http.server`; demo client `requests`; stretch viz `neo4j-viz` (Day 2–3 conditional). Zero framework dependencies.

**Judge clone path:** `pip install -r requirements.txt` → `python -m ward check dec-1`. That is the entire stack.

## Appendix B — Agent dispatch status

The implementation lives in `ward/`, `demo/`, `stub/`, `tests/`, and `build_store.py`; this document remains the technical reference. The judge-facing entry point is the root `README.md`; the gallery research behind the ten shipped additions is in `docs/research/09-hackathon-gallery-features.md`.
