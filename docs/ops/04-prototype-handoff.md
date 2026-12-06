# Prototype handoff notes — NOT STARTED

These are raw build notes drafted during Ideate/Decide. **No implementation has been authorized yet.** The current phase is research/define/ideate documentation only. These notes are for the moment the team lead calls Prototype.

> ⚠️ **Scaffold status:** an earlier provisional code scaffold exists in this folder tree (`ward/`, `demo/`, `tests/`, `neo_db/ward.rl`, `pyproject.toml`, `requirements.txt`, `conftest.py`). It uses an older draft of the design (`d1`-style ids, `SUPERSEDES` pointing old→new, `neo_db/ward.rl` path) and is **superseded** by `../process/06-locked-spec.md`. Do not build on it; remove or replace it at Prototype kickoff. No new code has been written since that scaffold.

## Target repo structure (locked)

```
ward/
├── README.md                    # Devpost template, differentiation line at top
├── LICENSE                      # MIT
├── requirements.txt             # relate-db==1.5.0, requests; + neo4j-viz only if stretch tier 1 ships
├── ward.rl                      # THE committed .rl file (seeded graph)
├── decisions.md                 # baseline flat-file — the thing that loses
├── build_store.py               # generates ward.rl deterministically
│
├── ward/
│   ├── __init__.py
│   ├── __main__.py              # python -m ward check dec-1 / trace step-3
│   ├── schema.py                # create_schema(conn) — named, best-effort constraints
│   ├── seed.py                  # seed_demo(conn)
│   ├── check.py                 # existence check + named-path staleness query; 3 states
│   ├── trace.py                 # ward_trace(conn, step_id) -> provenance chain
│   ├── cli.py                   # argparse entry, read_only=True
│   └── visualize.py             # STRETCH TIER 1 only — Days 2–3 if slack
│
├── stub/
│   ├── __init__.py
│   └── server.py                # /api/v1/charge -> 410, /api/v2/charge -> 200
│
├── demo/
│   ├── run_baseline.py          # reads decisions.md, calls v1, gets 410, prints trace
│   ├── run_ward.py              # calls ward check, gets v2, calls v2, gets 200
│   └── video_script.md          # shot-by-shot 90s guide
│
├── prompts/
│   └── prompts_used.md          # required by the rules
│
├── neo_db/                      # "Neo DB" folder — schema + query spec docs
│   ├── schema.cypher
│   └── queries/*.cypher
│
└── pyproject.toml               # optional, clean install
```

**Open item to confirm at kickoff:** the locked spec places the store at repo root as `ward.rl`, while the earlier "sub folder Neo DB" requirement points to `neo_db/`. Recommendation: keep `ward.rl` at root so judges find it immediately; keep `neo_db/` as the documentation home for schema and Cypher. Flag this to the user rather than deciding silently.

## Seed data — exact nodes

| Node | Properties |
|---|---|
| `(:Task {id: "integrate-payments"})` | — |
| `(:Run {id: "run-1", started: "2026-11-01"})` | Session A |
| `(:Run {id: "run-2", started: "2026-11-15"})` | Session A.2 (supersedes) |
| `(:Run {id: "run-3", started: "2026-12-02"})` | Session B (the victim) |
| `(:Agent {id: "agent-a", name: "Agent A"})` | — |
| `(:Agent {id: "agent-b", name: "Agent B"})` | — |
| `(:Evidence {id: "ev-1", summary: "Client B integration docs v1.2 — fetched 2026-11-01. No v2 support.", source: "https://clientb.dev/docs/v1.2"})` | — |
| `(:Evidence {id: "ev-2", summary: "Client B changelog v2.0 — fetched 2026-11-15. v2 charge endpoint live, v1 deprecated, returns 410 after 2026-12-01.", source: "https://clientb.dev/changelog/v2.0"})` | — |
| `(:Decision {id: "dec-1", summary: "Use /api/v1/charge — Client B has no v2 support", status: "superseded"})` | — |
| `(:Decision {id: "dec-2", summary: "Use /api/v2/charge — Client B v2 now live, v1 returns 410 after Dec 1", status: "current"})` | — |
| `(:Decision {id: "dec-3", summary: "Set timeout to 30s for payment calls", status: "current"})` | **No evidence — deliberately unverifiable** |
| `(:Step {id: "step-1", action: "research-api-version", timestamp: "2026-11-01T10:00:00Z"})` | — |
| `(:Step {id: "step-2", action: "update-api-version", timestamp: "2026-11-15T14:00:00Z"})` | — |
| `(:Step {id: "step-3", action: "write-payment-call", timestamp: "2026-12-02T09:00:00Z"})` | Session B's step |
| `(:Step {id: "step-4", action: "set-timeout-config", timestamp: "2026-11-01T11:00:00Z"})` | Timeout decision, no evidence |

## Seed data — exact relationships

```cypher
(integrate-payments)-[:HAS_RUN]->(run-1)
(integrate-payments)-[:HAS_RUN]->(run-2)
(integrate-payments)-[:HAS_RUN]->(run-3)

(run-1)-[:HAS_STEP]->(step-1)
(run-1)-[:HAS_STEP]->(step-4)
(run-2)-[:HAS_STEP]->(step-2)
(run-3)-[:HAS_STEP]->(step-3)

(step-1)-[:READ]->(ev-1)
(step-1)-[:PRODUCED]->(dec-1)
(step-2)-[:READ]->(ev-2)
(step-2)-[:PRODUCED]->(dec-2)
(step-4)-[:PRODUCED]->(dec-3)

(dec-2)-[:SUPERSEDES]->(dec-1)        // newer -> older

(dec-1)-[:BASED_ON]->(ev-1)
(dec-2)-[:BASED_ON]->(ev-2)
// dec-3 deliberately has NO BASED_ON edge

(step-3)-[:USED_DECISION]->(dec-1)    // THE stale link — entire demo depends on it

(agent-a)-[:PERFORMED]->(step-1)
(agent-a)-[:PERFORMED]->(step-2)
(agent-a)-[:PERFORMED]->(step-4)
(agent-b)-[:PERFORMED]->(step-3)
```

## Stub server contract

Plain `http.server` (no frameworks):

- `POST /api/v1/charge` → **410 Gone**, JSON body `{"error": "Gone", "message": "v1 endpoints deprecated. Use /api/v2/charge. See changelog v2.0."}`
- `POST /api/v2/charge` → **200**, JSON body `{"status": "success", "charge_id": "ch_demo_12345", "amount": 49.99}`
- Anything else → 404
- Silent logging for clean terminal output; listens on `localhost:8410`

## Baseline `decisions.md` — fair-fight content

```markdown
# Decisions Log

## 2026-11-01 — API Version Selection
- **Decision:** Use `/api/v1/charge` for Client B payments
- **Reason:** Client B docs (v1.2) show no v2 support
- **Owner:** Agent A

## 2026-11-01 — Timeout Configuration
- **Decision:** Set payment call timeout to 30s
- **Reason:** Seemed reasonable (no specific evidence)
- **Owner:** Agent A

## 2026-11-15 — API Version Update
- **Decision:** Use `/api/v2/charge` — v1 deprecated, returns 410 after Dec 1
- **Reason:** Client B changelog v2.0 confirms v2 endpoint live
- **Owner:** Agent A
```

The baseline must be *consulted*, not absent: Session B reads the first API-version entry it finds and has no structural way to notice the later update. That is the honest failure mode of a flat file.

## Agent assignments (for the day Prototype starts)

| Agent | Delivers | Done when |
|---|---|---|
| **Agent 1** | `ward/schema.py` (named constraints, best-effort), `ward/seed.py`, generated `ward.rl` | `python -m ward check dec-1` returns STALE with `dec-2` as current |
| **Agent 2** | `ward/check.py` (existence check + named-path query + 3 states), `ward/trace.py`, `ward/cli.py`, `ward/__main__.py` | `check dec-2` → CURRENT, `check dec-999` → NOT_FOUND, `check dec-1` → STALE; `trace step-3` → `dec-1` with `agent-a` and `ev-1` |
| **Agent 3** | `stub/server.py`, `decisions.md`, `demo/run_baseline.py`, `demo/run_ward.py` | Baseline shows 410, Ward run shows 200, in the same terminal session |

All three work in parallel. Integration point: run both demo scripts back-to-back at end of day.

## Daily plan (5 days from Prototype kickoff)

| Day | Focus | Owner |
|---|---|---|
| 1 | schema, seed, `.rl`, check, trace, CLI, stub, baseline, Ward run | Agents 1–3 in parallel |
| 2 | Integration test, trace demo with `dec-3` (unverifiable), CLI output polish, `--verbose` | Agents 1 + 2 |
| 3 | README to Devpost template, `prompts_used.md`, video shot list | Agents 3 + 4 |
| 4 | Record video; MCP stretch wiring only if time | You + Agent 3 |
| 5 | Fresh-clone QA, `.rl` committed, topics `relate` + `relate-neo4j-hackathon`, submit | All |

## API assumptions — already resolved, no branching at build time

Full report: `../research/07-api-assumption-checks.md`.

- `relate.connect(path, read_only=True)` is **confirmed** — use it in `cli.py` and `run_ward.py`.
- Constraints must be **named before `IF NOT EXISTS`**: `CREATE CONSTRAINT ward_decision_id IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE`. Wrap each in try/except; if any errors, drop all constraints — deterministic ids are the real guard.
- `ward check` uses the **named-path query** (`MATCH path ... WHERE NOT (pattern) ... length(path)`), not `NOT EXISTS {}` + `shortestPath()`. This is locked, not conditional.
- An **existence check** runs first; a missing id returns `NOT_FOUND`, never CURRENT.

## Stretch ordering (strict)

1. **Core:** `check` + `trace`. Nothing else ships until both are tested.
2. **Tier 1 — `ward viz`:** Day 2–3 only if slack; `relate.viz.to_visualization_graph` + `neo4j-viz` → `ward_graph.html`; stale red, current green; optional third command labeled non-core. Cut if it threatens the Day 3 README/prompts deadline; never in the video before shots 1–6 are clean.
3. **Tier 2 — MCP skill wiring:** Day 4 only, after tier 1 is resolved (shipped or cut).

## Tone discipline

Mechanism-focused, not aspirational: "demonstrates a staleness guard and forensic trace on a seeded scenario" ✅; "solves multi-agent coordination" ❌. See `../process/07-final-idea-document.md`.

## Documentation uplift — architectural grounding (no code change)

Research: `../research/08-prov-and-graph-foundations.md`; quick reference: `../architecture/05-formal-foundations.md`.

- **Agent 3 (README + docs):** add the `## Architecture` section (already drafted in root README), add the PROV-DM sentence to the Devpost description, and add to `prompts_used.md`: "Researched W3C PROV-DM alignment to ground Ward's schema in established provenance standards."
- **Agent 1 (`schema.py`):** add PROV-DM mapping annotations as comments on node/relationship creation lines, e.g. `# Decision = prov:Entity; SUPERSEDES = prov:wasDerivedFrom + prov:wasInvalidatedBy`.
- **No other agents affected.** Schema, queries, and demo do not change. This is documentation only — do not add features.

## Three things that must be right

1. **Determinism:** fixed string ids, no `uuid4()` — `.rl` byte-identical on every rebuild.
2. **Dependencies:** `relate-db==1.5.0` and `requests`; add `neo4j-viz` only if stretch tier 1 ships.
3. **The `step-3 → USED_DECISION → dec-1` edge** is the whole demo. Seed it wrong and nothing works.
