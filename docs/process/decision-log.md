# Decision log — ideas considered and closed

Do not relitigate these. Each entry records the decision, the owner, and the reason, so agents can move instead of reopening settled questions.

| # | Decision | Status | Reason |
|---|---|---|---|
| 1 | **Python** stack (`pip install relate-db`) | Locked | Best current docs/tutorial coverage, fastest path for agents to write code, GraphAcademy Python course exists — less time debugging the tool itself |
| 2 | **Loom** — multi-agent shared memory graph | ❌ Killed | Generic agent memory is the single most saturated idea in the ecosystem (Synapse, Cairn, RewindAI, CodeMeridian, Blitzy, Neo4j's own "Agent memory" page). Would look like we copied the sponsor's marketing; weak Creativity |
| 3 | **Fault Lines** — dependency-risk / blast-radius graph | ❌ Killed | Neo4j's own launch blog demo'd exactly this (per-dependency throwaway Relate instances + deps.dev). Copying the sponsor's marketing video |
| 4 | **Circuit** — microservice incident blast-radius mapper | ❌ Killed | AFTERMATH already submitted: "Relate-powered graph reasoning and AI agents to simulate cascading infrastructure failures" — head-to-head with an already-polished entry |
| 5 | Staleness guard / "DecisionTrail" as a name | ⚠️ Reframed | "DecisionTrail" is generic-memory-coded. Pain sharpened from "memory loss" to "silent staleness at a handoff" — a guard, not a store |
| 6 | **Ward** — guard + forensic trace on one graph | ✅ Locked | Supersession-chain pre-action check is structurally unique in the gallery; two-sided product differentiates; graph is the mechanism |
| 7 | Scripted demo vs. live MCP | ✅ Hybrid | Real MCP wiring underneath (earns Relate points, judges run it themselves); deterministic seeded inputs for a reliable 90-second recording |
| 8 | Single-file `.rl` store | ✅ Locked | Clone → run → inspect with zero setup; makes "persist your graph" literal and video-friendly; in-memory would vanish on exit |
| 9 | Three-week timeline | ❌ Killed | Deadline is Dec 11; today is Dec 6 — five days. Re-scoped to a 5-day sprint |
| 10 | Two Cypher operations, no more | ✅ Locked | Scope fence from Define; prevents scope creep in a 5-day sprint |
| 11 | Baseline must fail on the same seeded scenario | ✅ Locked | Lyon's public with-graph-vs-without-graph structure; gives a real measurement instead of a vibe |
| 12 | Fallback if MCP eats time | ✅ Approved | Scripted harness simulating two agent processes — same schema, same queries, only Functionality polish drops |

## Names explicitly considered

Loom · Fault Lines · Circuit · DecisionTrail · Stale · Handoff · Tripwire · **Ward** (final)
