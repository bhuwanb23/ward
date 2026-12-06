# Decision log — ideas considered and closed

Do not relitigate these. Each entry records the decision, the owner, and the reason, so agents can move instead of reopening settled questions.

## Idea-level decisions

| # | Decision | Status | Reason |
|---|---|---|---|
| 1 | **Python** stack (`pip install relate-db==1.5.0`) | Locked | Best current docs/tutorial coverage, fastest path for agents to write code — less time debugging the tool itself |
| 2 | **Loom** — multi-agent shared memory graph | ❌ Killed | Generic agent memory is the most saturated idea in the ecosystem (Synapse, Cairn, RewindAI, CodeMeridian, Blitzy, Neo4j's own "Agent memory" page). Would look like a copy of the sponsor's marketing |
| 3 | **Fault Lines** — dependency-risk / blast-radius graph | ❌ Killed | Neo4j's own launch blog demo'd exactly this (per-dependency throwaway Relate instances + deps.dev) |
| 4 | **Circuit** — microservice incident blast-radius mapper | ❌ Killed | AFTERMATH already submitted: Relate-powered cascading infrastructure failure simulation — head-to-head with a polished entry |
| 5 | Staleness guard / "DecisionTrail" as a name | ⚠️ Reframed | "DecisionTrail" is generic-memory-coded. Pain sharpened from "memory loss" to "silent staleness at a handoff" — a guard, not a store |
| 6 | **Ward** — guard + forensic trace on one graph | ✅ Locked | Supersession-chain pre-action check is structurally unique in the gallery; two-sided product differentiates; graph is the mechanism |
| 7 | Scripted demo vs. live MCP | ✅ **Hybrid, MCP demoted to stretch** | Wire MCP for real so judges can run it, but demo the scripted version. Embedded Python is the committed baseline — the rules accept CLI, embedded, WASM, MCP, Bolt, HTTP. Do not let MCP burn Days 1–5 |
| 8 | Single-file `.rl` store | ✅ Locked | Clone → run → inspect with zero setup; makes "persist your graph" literal and video-friendly |
| 9 | Three-week timeline | ❌ Killed | Deadline is Dec 11; today is Dec 6 — five days. Re-scoped to a 5-day sprint |
| 10 | Two Cypher operations, no more | ✅ Locked | Scope fence from Define; prevents scope creep |
| 11 | Baseline must fail on the same seeded scenario | ✅ Locked | Lyon's public with-graph-vs-without-graph structure; real measurement instead of a vibe |
| 12 | Fallback if MCP eats time | ✅ Approved | Scripted harness simulating two agent processes — same schema, same queries, only Functionality polish drops |

## Design-level decisions (from the latest round)

| # | Decision | Status | Reason |
|---|---|---|---|
| 13 | Keep the name **Ward** | ✅ Locked | Short, memorable, non-generic, no "memory" in it; double meaning (guard / thing kept in care) is subtle. No more naming cycles |
| 14 | Add `(:Decision)-[:BASED_ON]->(:Evidence)` | ✅ Accepted | Closes the provenance loop in one visible hop; cleaner Cypher and a chain a judge can see when opening the `.rl` file — "ease of judges exploring" is explicitly in the rubric |
| 15 | Lock the two queries verbatim as supplied | ⚠️ Superseded by #28 | `trace` unchanged; the original `check` composition (`NOT EXISTS {}` + `shortestPath()`) was later replaced by the named-path query for verifiability |
| 16 | `SUPERSEDES` direction = newer → older | ✅ Locked | `(dec-2)-[:SUPERSEDES]->(dec-1)`; `ward check` walks incoming edges. Reverses the earlier provisional scaffold — this direction is authoritative |
| 17 | Single writer, sequential sessions | ✅ Locked | Relate allows one writable process per store. Sequential sessions are the honest, realistic framing, not a race-condition demo |
| 18 | Stub server with real HTTP 410 / 200 | ✅ Locked | "Visible damage" must be an actual error in an actual terminal. `/api/v1/charge` → 410 Gone, `/api/v2/charge` → 200 |
| 19 | Baseline `decisions.md` must be realistic and *consulted* | ✅ Locked | Fair fight: Session B reads the first API-version entry and has no structural way to notice the later update. Not a strawman |
| 20 | Differentiation line near top of README | ✅ Locked | Judges comparing hundreds of entries need it in one breath; it is structural, not narrative |
| 21 | Deterministic string ids, no `uuid4()` | ✅ Locked | `.rl` must be byte-identical on every rebuild |
| 22 | Dependencies = `relate-db==1.5.0` + `requests` only | ✅ Locked | Judges clone, `pip install -r requirements.txt`, done |
| 23 | MIT license | ✅ Locked | — |
| 24 | Root `ward.rl` vs `neo_db/ward.rl` | ⚠️ Open | Latest spec says root `ward.rl`; earlier "Neo DB subfolder" requirement says `neo_db/`. Recommend root for discoverability, `neo_db/` for schema/query docs. Confirm at Prototype kickoff — do not decide silently |
| 25 | No implementation in this phase | ✅ Locked | User directive: we are drafting raw details in research/define/ideate. The earlier provisional scaffold is marked superseded, not extended |
| 26 | `relate.connect(path, read_only=True)` | ✅ Confirmed | Documented in PyPI docs and across language bindings: "Load once, refuse writes and checkpoints". Use as written in CLI and `run_ward.py` |
| 27 | Constraint syntax: name before `IF NOT EXISTS` | ✅ Locked | Relate uses Neo4j 5+/GQL form: `CREATE CONSTRAINT ward_decision_id IF NOT EXISTS FOR (d:Decision) REQUIRE d.id IS UNIQUE`. Best-effort try/except; drop all constraints on error — deterministic ids already guarantee uniqueness |
| 28 | `ward check` = named-path query, no conditional | ✅ Locked | `MATCH path ... WHERE NOT (pattern) ... length(path)`. `NOT EXISTS {}` + `shortestPath()` work individually but their composition was untested; fallback is identical for a linear chain and removes the last branch point. Curiosity test allowed, non-gating |
| 29 | `NOT_FOUND` state added | ✅ Locked | Existence check runs first; a missing id must never silently return CURRENT — judges will type wrong ids within 30 seconds |
| 30 | Tone: mechanism-focused, not aspirational | ✅ Locked | "Demonstrates a guard and trace on a seeded scenario" ✅; "solves multi-agent coordination" ❌. Verified claims over aspirational ones — credibility signal |
| 31 | Stretch tier 1: `ward viz` HTML graph | ⚠️ Conditional | Days 2–3 only if slack; `neo4j-viz` + `relate.viz.to_visualization_graph` → `ward_graph.html`; non-core third command; cut if it threatens Day 3 docs deadline or if shots 1–6 aren't clean |
| 32 | Stretch tier 2: MCP wiring | ⚠️ Conditional | Day 4 only, after tier 1 is resolved (shipped or cut). Embedded Python is the committed baseline |
| 33 | `neo4j-viz` dependency | ⚠️ Conditional | Added to requirements only if stretch tier 1 ships; core deps remain `relate-db==1.5.0` + `requests` |
| 34 | `07-final-idea-document.md` is narrative source of truth | ✅ Locked | Agents build from that document; `06-locked-spec.md` is the technical spec; `research/07-api-assumption-checks.md` holds verification |
| 35 | Ground Ward in W3C PROV-DM | ✅ Locked (docs only) | Schema is a domain-specific projection of a W3C standard; `SUPERSEDES` fuses `wasDerivedFrom` + `wasInvalidatedBy`. Credibility with judges who know graph theory; no schema change |
| 36 | Name the algorithms: DAG leaf reachability + backward derivation-path traversal | ✅ Locked (docs only) | `ward check` = in-degree-zero topological filter (Git HEAD analogue); `ward trace` = PROV-DM §3.3.1 derivation path. Shows algorithmic literacy, zero code change |
| 37 | Append-only event-sourcing framing + unverifiable-decision novelty | ✅ Locked (docs only) | Decisions superseded not mutated; graph = event log. Honest coverage-gap reporting is Ward's genuine contribution. No code change |
| 38 | `docs/architecture/00-canonical-architecture.md` is the single agent reference | ✅ Locked | Consolidation pass: all architecture decisions already locked; one document so agents have an unambiguous source. Earlier architecture drafts are subordinate |
| 39 | Tech stack final, non-negotiable | ✅ Locked | `relate-db==1.5.0`, Python 3.10+, Cypher via Relate (Rust/PyO3), `http.server` stub on 8410, `requests` for demo, `neo4j-viz` stretch only. Zero framework deps in core |
| 40 | No further stack redesign | ✅ Locked | Python speed is irrelevant (Rust engine, 10 nodes); raw Neo4j would disqualify (30/100 points are Relate). Every agent reads canonical architecture sections 3–6 before writing anything |
| 41 | `docs/ops/00-master-plan.md` is the execution source of truth | ✅ Locked | Phase 0–6 master plan; the 410 vs 200 contrast is the single argument every phase builds toward or protects |
| 42 | Phase 1 is first when build is called | ✅ Locked | Nothing downstream is real until `check dec-1` = STALE and baseline/Ward produce 410 vs 200. First action at kickoff is the Phase 1 integration test |
| 43 | Submit Dec 10, one day early | ✅ Locked | Buffer for Devpost issues; repo stays public through winner announcement |

## Names explicitly considered

Loom · Fault Lines · Circuit · DecisionTrail · Stale · Handoff · Tripwire · **Ward** (final, locked)
