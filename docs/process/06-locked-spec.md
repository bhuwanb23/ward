# Locked specification — single source of truth

**Status:** Ideate → Decide is CLOSED. This document is the canonical design. Everything in `../research/`, the earlier process notes, and the provisional scaffold is subordinate to this file. Implementation begins only at Prototype.

---

## 1. Final one-paragraph Devpost description

> Ward is a Relate-backed guard for multi-agent and multi-session coding workflows. When one agent session records a decision and a later session supersedes it, nothing today tells a third session that the ground moved — it silently acts on stale information. Ward closes that gap with two commands sharing one graph: `ward check`, which an agent calls before relying on a cached decision, walking the supersession chain to surface the current truth; and `ward trace`, which a developer runs after something breaks, walking backward through decisions to the evidence and agent that produced them. The demo shows a stale API-version decision causing a real HTTP 410 failure without Ward, and Ward catching it before the call is made — on the same Relate `.rl` store, committed to the repo, queryable by anyone who clones it.

## 2. Differentiation line — put this near the top of the README, verbatim

> Memory Dial lets you toggle which memories an agent sees. Memory PR catches memory loss at a git merge. Agent Trail shows who changed what. Ward is the only one where the same graph both stops an agent from acting on stale information and reconstructs why it failed when something still slips through — a guard and a forensic trace, sharing one schema.

This is defensible structurally, not just narratively: none of the four named competitors close both loops on the same graph.

## 3. Name

**Ward** — locked. Short, memorable, non-generic, no "memory" in it. Double meaning (a guard; a thing kept in care) is subtle enough that judges won't overthink it. No further naming cycles.

## 4. Locked schema

```cypher
(:Task)-[:HAS_RUN]->(:Run)-[:HAS_STEP]->(:Step)
(:Step)-[:READ]->(:Evidence)
(:Step)-[:PRODUCED]->(:Decision)
(:Decision)-[:SUPERSEDES]->(:Decision)
(:Decision)-[:BASED_ON]->(:Evidence)
(:Step)-[:USED_DECISION]->(:Decision)
(:Agent)-[:PERFORMED]->(:Step)
```

**Direction convention (critical):** `SUPERSEDES` points **from the newer decision to the older one** — `(dec-2)-[:SUPERSEDES]->(dec-1)`. Therefore `ward check` walks **incoming** `SUPERSEDES` (←) from the decision being checked to find the current head. This is the opposite of the earlier provisional scaffold; this direction is authoritative.

**Why `BASED_ON` was added:** it closes the provenance loop directly, so `ward trace` walks a single visible hop-chain `Decision → Evidence` instead of detouring through `Decision ← PRODUCED ← Step → READ → Evidence`. Cleaner Cypher, and the graph reads as an obvious chain when a judge opens the `.rl` file — "ease of judges exploring it" is explicitly in the rubric.

## 5. Locked queries — verbatim, accepted with no changes

### `ward check` (staleness check)

```cypher
MATCH (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT EXISTS { (current)<-[:SUPERSEDES]-(:Decision) }
RETURN current.id AS current_decision, current.summary AS current_summary,
       length(shortestPath((d)<-[:SUPERSEDES*]-(current))) AS hops_behind
```

If this returns rows, the queried decision is **stale** and the current head is returned. If it returns nothing, the decision is **current**.

### `ward trace` (provenance reconstruction)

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

### Return contracts

`ward_check(conn, decision_id) -> dict`:

- STALE → `{status: "STALE", queried_decision, current_decision, current_summary, hops_behind}`
- CURRENT → `{status: "CURRENT", queried_decision}`

`ward_trace(conn, step_id) -> list[dict]`, each item:
`{decision, what_was_decided, decided_by, evidence_id, evidence_summary, verifiable: evidence_id is not None}`

## 6. Locked technical decisions

| Decision | Call |
|---|---|
| Single-writer constraint | Relate allows one writable process per store. Sessions are **sequential**, never concurrent. Frame honestly as a design choice: "Session A finishes, Session B starts later and inherits stale state" — the realistic bug, not a race condition. Say this explicitly in the README. |
| MCP wiring | **Stretch goal.** Embedded Python is the committed baseline. Rules accept CLI, embedded use, WASM, MCP, Bolt or HTTP — embedded use alone satisfies "meaningful use of Relate". Do not let an agent burn Days 1–5 on MCP plumbing. |
| Build order | schema → queries → scripted two-session demo → MCP wiring only after that is solid. |
| Version / install | `pip install relate-db==1.5.0` |
| API surface | DB-API 2.0–flavoured: `relate.connect(path)`, `execute`, `executemany`, cursors, `commit`/`rollback`, context manager. Single-file store: `relate.connect("ward.rl")`. `Node`/relationship `element_id` equals Cypher `elementId()`. |
| Dependencies | Core: `relate-db==1.5.0` and `requests` only. Nothing else. |
| Determinism | IDs are fixed strings (`dec-1`, `ev-1`, `step-3`). No `uuid4()` anywhere — the `.rl` must be reproducible. |
| License | MIT. |

**To verify at build time (not yet):** whether `relate.connect(path, read_only=True)` is a supported keyword in 1.5.0. If not, open normally but perform no writes in the read commands and document that choice.

## 7. Locked demo scenario — real damage, not narration

1. **Evidence `ev-1`:** "Client B integration docs, v1.2, fetched 2026-11-01" → **Decision `dec-1`:** "Use `/api/v1/charge` endpoint — client B has no v2 support".
2. **New Evidence `ev-2`:** "Client B changelog, v2.0, fetched 2026-11-15 — v2 charge endpoint now live, v1 deprecated, returns 410 after 2026-12-01" → superseding **Decision `dec-2`**.
3. **Session B (post Dec 1, in-fiction)** writes a function calling `/api/v1/charge`.
   - **Baseline run:** actually execute it against a stub server returning **HTTP 410 Gone** → real stack trace, real failure, on camera.
   - **Ward run:** same session calls `ward check` first → sees superseded, current decision surfaced with the v2 endpoint and the changelog evidence → writes against `/api/v2/charge` → stub returns **200**.
4. One decision (`dec-3`) is deliberately left without evidence; `ward trace` flags it as **unverifiable** rather than papering over it.

## 8. Rubric projection (from the team-lead analysis)

| Criterion | Points | Projection | Note |
|---|---|---|---|
| Creativity | 10 | 7–8 | Supersession exists in Memory Dial; guard+trace combination is novel |
| Relate and connected context | 30 | 25–28 | Both operations are pure traversals; show both queries in README, commit `.rl`, make baseline visually obvious |
| Functionality and completeness | 25 | 20–23 | Two commands, narrow scope; main risk is MCP |
| Usefulness | 20 | 16–18 | Universal multi-agent failure; demo must show visible damage |
| Documentation and reproducibility | 15 | 12–14 | Follow the template exactly |
| **Total** | **100** | **80–91** | Competitive for a top-3 finish |

## 9. Hard requirements recap

- New projects must be started on or after **November 11, 2026**.
- Public GitHub repo with topic **`relate`** (required) and **`relate-neo4j-hackathon`** (recommended).
- Persistent `.rl` store committed; judges clone, run, and see the graph without asking anything.
- Demo video 1–2 minutes, showing it actually running.
- Prompts used with Relate included (`prompts/prompts_used.md`).
- Submit by **December 11, 6:00pm PST**; internal target December 10.
