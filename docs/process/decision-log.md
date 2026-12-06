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
| 15 | Lock the two queries verbatim as supplied | ✅ Accepted | `check` walks `SUPERSEDES*1..` to the head with `NOT EXISTS {}`; `trace` walks `USED_DECISION → PRODUCED/BASED_ON → Agent`. No changes |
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

## Names explicitly considered

Loom · Fault Lines · Circuit · DecisionTrail · Stale · Handoff · Tripwire · **Ward** (final, locked)
