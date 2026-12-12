# Locked specification — technical source of truth

**Status:** Ideate → Decide is CLOSED. This document is the canonical *technical* spec. The canonical *narrative* source of truth is [`07-final-idea-document.md`](07-final-idea-document.md) — agents build from that document. API verification results are in [`../research/07-api-assumption-checks.md`](../research/07-api-assumption-checks.md). Earlier process notes and the provisional scaffold are subordinate. Implementation begins only at Prototype; no code is written in this phase.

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

## 5. Locked queries — final

### `ward check` (staleness check) — named-path version, no conditional fallback

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
```

The earlier `NOT EXISTS {}` + `shortestPath()` composition was individually supported but never tested together. The named-path form is semantically identical for a linear chain and removes the last "if X fails, do Y" branch. See `../research/07-api-assumption-checks.md`.

**Existence check runs FIRST** so a missing id never masquerades as CURRENT:

```cypher
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id
LIMIT 1
```

Three output states: `STALE`, `CURRENT`, `NOT_FOUND`. CLI: STALE → `STALE dec-1 -> dec-2 (hops_behind=1)`; CURRENT → `CURRENT dec-2`; NOT_FOUND → single-line error to stderr, exit code 2 recommended.

**Shipped audit flag — `check --stale`:** run the same staleness check for every Decision and return only the stale rows. It is a flag, not a third operation. `--json` returns `{status, count, decisions}`.

### `ward trace` (provenance reconstruction)

```cypher
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision, d.summary AS what_was_decided,
       d.made_at AS decision_made_at,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary
```

**Shipped extension — `--at YYYY-MM-DD`:** a flag on `trace`, not a third command. It answers whether the decision was current on the date the step acted. The canonical temporal annotation query is mirrored in `neo_db/queries/temporal_trace.cypher`:

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(newer:Decision)
WHERE newer.made_at <= $at
RETURN newer.id AS id, newer.made_at AS made_at,
       newer.summary AS summary, length(path) AS hops
ORDER BY newer.made_at DESC, hops ASC
```

Statuses: `CURRENT_AT_TIME` (no newer decision yet), `STALE_AT_TIME` (a newer decision already existed), `NOT_YET_MADE` (the decision itself did not exist on that date).

### Return contracts

`ward_check(conn, decision_id) -> dict`:

- NOT_FOUND → `{status: "NOT_FOUND", decision_id, message, action: "stop", suggestions, affected_steps, affected_steps_count}` (existence check returns nothing)
- STALE → `{status: "STALE", decision_id, current_decision, current_summary, hops_behind, action: "redirect", affected_steps, affected_steps_count}`
- CURRENT → `{status: "CURRENT", decision_id, action: "proceed", affected_steps, affected_steps_count}` (exists, but no incoming `SUPERSEDES`)

`affected_steps` lists `{id, name}` for every `Step -[:USED_DECISION]-> Decision` edge. It is the blast radius.

`ward_trace(conn, step_id, at=None) -> list[dict]`, each item:
`{decision, what_was_decided, decision_made_at, decided_by, decided_by_id, evidence_id, evidence_summary, unverifiable, origin_step_id, origin_step_name, producing_run_id, producing_run_started, read_evidence_id, based_on_evidence_id, superseded_by, temporal}`

`trace_path(step_id, rows) -> list[dict]` returns unique `{source, type, target}` edges for citation. `trace --json` and MCP include it as `path`.

`temporal` is `None` unless `--at` is set; otherwise it carries `{at, status, current_decision, current_made_at, superseded_by, superseded_at, hops_behind}`.

Both operations support `--json` for agent harnesses; `action` is one of `proceed`, `redirect`, or `stop`.

`list_stale(conn) -> list[dict]` returns the same row shape as `ward_check` for every stale decision. `check --stale` prints those rows; `--json` wraps them as `{status, count, decisions}`.

`coverage_report(conn) -> dict` returns `{status: "COVERAGE", decisions, stale, unverified, stale_decisions, unverified_decisions}`. `unverified` means the decision has neither a direct `BASED_ON` edge nor evidence read by its producing step.

`check --manifest FILE` reads plain text (one ID per line, `#` comments allowed) or JSON (list, or object with `decisions`/`decision_ids`). It prints `{status: "MANIFEST", count, stale, not_found, results}` with `--json`. A missing ID exits 2; `--fail-on-stale` exits 3 on a stale row.

`--fail-on-stale` and `--fail-on-unverifiable` are policy flags. They do not change the result; they change the exit code to 3. `trace --handoff` prints a compact next-agent brief; `--json --handoff` returns it as JSON.

The optional `ward viz` now loads all nodes and all relationship types. It is a read-only convenience, not a core operation.

MCP also exposes read-only resources `ward://decisions` and `ward://schema`, and prompts `check-before-edit` and `handoff-after-step`. They do not add tools.

## 6. Locked technical decisions

| Decision | Call |
|---|---|
| Single-writer constraint | Relate allows one writable process per store. Sessions are **sequential**, never concurrent. Frame honestly as a design choice: "Session A finishes, Session B starts later and inherits stale state" — the realistic bug, not a race condition. Say this explicitly in the README. |
| MCP wiring | **Shipped as a read-only stdio server** in `ward/mcp_server.py`. It exposes `ward_check` and `ward_trace` as tools, plus read-only resources and prompts, not a third operation. Embedded Python remains the core baseline. Rules accept CLI, embedded use, WASM, MCP, Bolt or HTTP — embedded use alone satisfies "meaningful use of Relate". |
| Build order | schema → queries → scripted two-session demo → optional viz → read-only MCP server. |
| Version / install | `pip install relate-db==1.5.0` |
| API surface | DB-API 2.0–flavoured: `relate.connect(path, read_only=True)`, `execute`, `executemany`, cursors, `commit`/`rollback`, context manager. Single-file store: `relate.connect("ward.rl")`. `Node`/relationship `element_id` equals Cypher `elementId()`. |
| `read_only=True` | ✅ **Confirmed** in the PyPI docs and across language bindings: "Load once, refuse writes and checkpoints". Use as written. |
| Constraints | Use **Neo4j 5+ / GQL named form**: `CREATE CONSTRAINT ward_decision_id IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE`. Name each constraint. If any errors, drop all constraint lines — deterministic ids already guarantee uniqueness. |
| Dependencies | Core: `relate-db==1.5.0` and `requests`. Stretch adds `neo4j-viz` only if tier 1 ships. |
| Determinism | IDs are fixed strings (`dec-1`, `ev-1`, `step-3`). No `uuid4()` anywhere — the `.rl` must be reproducible. |
| License | MIT. |

No remaining verification branches: all three API assumptions were resolved before Prototype. See `../research/07-api-assumption-checks.md`.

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

## 10. Tone and honesty discipline

The demo is a **seeded demonstration of a mechanism**, not a claim that Ward solves multi-agent coordination broadly. README and Devpost language must stay mechanism-focused:

- ✅ "Ward demonstrates a staleness guard and forensic trace on a seeded scenario"
- ✅ "The same Cypher operations generalize to longer supersession chains"
- ❌ "Ward solves the multi-agent coordination problem"
- ❌ "Ward prevents all stale decisions in production"

Modest language about scope, confident language about mechanism. This is a credibility signal — judges (especially ABK) reward verified claims over aspirational ones.

## 11. Stretch tiers — strict ordering

- **Core (non-negotiable):** `ward check` + `ward trace` only.
- **Stretch tier 1 — interactive HTML graph visualization (shipped):** `neo4j-viz`; query all nodes and all relationship types; color by label, with superseded Decisions red and current Decisions green; render `ward_graph.html` that a judge can double-click; optional third command `python -m ward viz` clearly labeled non-core. Ships only after check/trace are working and tested; never appears in the video unless shots 1–6 are already clean.
- **Stretch tier 2 — read-only MCP server (shipped):** `ward/mcp_server.py` exposes `ward_check` and `ward_trace` over stdio, plus `ward://decisions` / `ward://schema` resources and two prompts. It has no network listener and adds no dependency.

## 12. Updated repo structure

```
ward/
├── README.md
├── LICENSE (MIT)
├── requirements.txt          # relate-db==1.5.0, requests, (neo4j-viz if tier 1 ships)
├── ward.rl                   # committed single-file store
├── decisions.md              # flat baseline — deliberately stale
├── build_store.py
├── ward/
│   ├── __init__.py
│   ├── __main__.py
│   ├── schema.py             # named constraints, best-effort
│   ├── seed.py
│   ├── check.py              # existence check + named-path staleness query
│   ├── trace.py
│   ├── cli.py
│   └── visualize.py          # stretch tier 1 only
├── stub/{__init__.py,server.py}
├── demo/{run_baseline.py,run_ward.py,video_script.md}
├── prompts/prompts_used.md
└── pyproject.toml
```

Open item unchanged: root `ward.rl` vs `neo_db/ward.rl` (decision log #24).
