# Ward — executive summary (team lead)

> **Historical planning snapshot (December 6, 2026).** Prototype and Phase 2 are now implemented. See the root [`README.md`](../README.md) for the current judge-facing status and verified commands.

**Date:** December 6, 2026. **Phase:** Research / Define / Ideate–Decide **complete. Prototype not started.** **Deadline:** December 11, 6:00pm PST. **Internal target:** submit December 10.

> **No code is being written in this phase.** Everything currently in the folder tree is documentation. An earlier provisional code scaffold exists and is explicitly superseded by the locked spec — see the warning in `ops/04-prototype-handoff.md`.

## The locked decision

Build **Ward**: a Relate-backed guard for multi-agent and multi-session coding workflows. Two operations over one persisted graph:

1. `ward check <decision_id>` — an agent calls this **before acting** on a cached decision. It walks the `SUPERSEDES` chain to the current head and surfaces the truth if the decision is stale.
2. `ward trace <step_id>` — a developer calls this **after something breaks**. It walks backward through decisions to the evidence and agent that produced them, and flags decisions with no evidence as unverifiable.

The narrative source of truth is **`process/07-final-idea-document.md`** — agents build from it, not earlier versions. The technical spec is `process/06-locked-spec.md`, and verified API assumptions are in `research/07-api-assumption-checks.md`.

## Why this idea survived

- **The rubric is 55/100 about the graph and reproducibility** (30 Relate + 25 functionality) plus 15 docs. Both Ward operations are pure relationship traversals — not lookups, not "store it in a graph because the sponsor asked".
- **Past winners prove the pattern**: ConspiracyGraph, RegulatoryRisk GraphAgent, Korca Triage — relationships were the mechanism of the problem.
- **Named nearest competitors were checked and answered**: Memory Dial (toggle), Memory PR (merge guard), Agent Trail (provenance only), Contract Drift (code-level drift). None does guard **and** forensic trace on one schema. See `research/06-competitive-scan-v2.md`.
- **Saturated ideas were killed**: generic agent memory (Loom, Synapse, Cairn, Blitzy, Neo4j's own "Agent memory" page), dependency risk (the sponsor's own demo), incident blast radius (AFTERMATH already submitted).
- **Single-file `.rl` store** is a free reproducibility win: clone → run → inspect, no server or signup.

## The differentiation line for the README

> Memory Dial lets you toggle which memories an agent sees. Memory PR catches memory loss at a git merge. Agent Trail shows who changed what. Ward is the only one where the same graph both stops an agent from acting on stale information and reconstructs why it failed when something still slips through — a guard and a forensic trace, sharing one schema.

## Locked adjustments from the latest research

- **`(:Decision)-[:BASED_ON]->(:Evidence)` added** — closes the provenance loop in one hop; judges can see the chain when they open the `.rl` file.
- **`SUPERSEDES` direction:** newer → older (`dec-2 → dec-1`). `ward check` walks incoming edges. This reverses the earlier provisional scaffold.
- **Demo shows real damage:** stub server returns **HTTP 410 Gone** for `/api/v1/charge` and **200** for `/api/v2/charge`. Real stack trace on camera, not a narrated wrong decision.
- **Single-writer framing:** sessions are sequential, not concurrent — an honest design choice ("Session A finishes, Session B starts later and inherits stale state"), not a workaround.
- **MCP is a stretch goal; embedded Python is the committed baseline.** Build order: schema → queries → scripted demo → MCP only if solid.

## Master plan — execution source of truth

`docs/ops/00-master-plan.md` is the final planning document: Phases 0–6 (Foundation ✅, Core Build, Polish, Docs, Video, QA, Submit), Dec 6–10 timeline, Day 1 integration test, and judge-style checklists. The controlling idea: **55/100 rubric points are "does the graph matter + does it run"; the 410 vs 200 split is the entire argument.** Phase 1 (Core Build) is the first phase to execute when the build is called. This is the last documentation pass — implementation begins in the next part on the user's call.

## Canonical architecture reference

`docs/architecture/00-canonical-architecture.md` is now the **single unambiguous agent reference**: system overview, locked tech stack, component map, PROV-DM-aligned schema, both operation algorithms, seed scenario, store architecture, demo shots, stretch architecture, exclusions, and the no-redesign rationale. Every agent reads sections 3–6 before writing anything. No code has been written and no agents have been dispatched from this workspace — we remain in the drafting phase.

## Architectural grounding (documentation only)

Ward's schema is a domain-specific projection of **W3C PROV-DM** onto a Relate property graph: Decision/Evidence = `prov:Entity`, Step = `prov:Activity`, Agent = `prov:Agent`, `SUPERSEDES` = fused `wasDerivedFrom` + `wasInvalidatedBy`. `ward check` is **DAG leaf reachability** (in-degree-zero topological filter, the Git HEAD analogue); `ward trace` is **backward derivation-path traversal** (PROV-DM §3.3.1). The store is an **append-only decision event graph** — event sourcing on a property graph. Decisions without evidence are flagged unverifiable: Ward reports its own coverage gaps. Zero code/schema/query changes. Full research in `research/08-prov-and-graph-foundations.md`; quick reference in `architecture/05-formal-foundations.md`; `## Architecture` section added to root README.

## Final locks added after verification

- `read_only=True` **confirmed** — use as written.
- Constraints must use the **named** GQL form (`CREATE CONSTRAINT ward_decision_id IF NOT EXISTS ...`); best-effort, drop all on error.
- `ward check` uses the **named-path query** (`MATCH path ... WHERE NOT (pattern) ... length(path)`) with no conditional fallback; `NOT EXISTS {}` + `shortestPath()` had an untested composition.
- Existence check added: missing id → `NOT_FOUND`, never CURRENT. Three states: STALE / CURRENT / NOT_FOUND.
- Tone discipline: mechanism-focused, never "solves multi-agent coordination".
- Stretch tiers: **tier 1** `ward viz` HTML graph (optional, adds `neo4j-viz`); **tier 2** read-only MCP server shipped in `ward/mcp_server.py` (exposes the same two operations). Core remains exactly two operations.

## Rubric projection

Creativity 7–8/10 · Relate 25–28/30 · Functionality 20–23/25 · Usefulness 16–18/20 · Docs 12–14/15 → **80–91/100**, competitive for top 3.

## Next actions (when the user calls Prototype)

| # | Action | Owner |
|---|---|---|
| 1 | Resolve the open path question: root `ward.rl` vs `neo_db/ward.rl` | Team lead + user |
| 2 | Remove or replace the superseded provisional scaffold | Agents at kickoff |
| 3 | Assign Agents 1–3 from `ops/04-prototype-handoff.md` in parallel | Team lead |
| 4 | Record the 90-second video from `architecture/04-demo-storyboard.md` | You |
| 5 | Fresh-clone QA, topic tags, submit Dec 10 | You |

## What is done in this phase

Full documentation set: locked spec, competitive scan v2, design-process trail, research findings, rubric/rules, architecture docs updated to the locked schema and queries, sprint/work notes, and a complete Prototype handoff with exact ids, relationships, stub-server contract, and agent assignments. Root `README.md` is a draft matching the required Devpost template.
