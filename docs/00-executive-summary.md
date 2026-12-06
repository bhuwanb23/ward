# Ward — executive summary (team lead)

**Date:** December 6, 2026. **Deadline:** December 11, 6:00pm PST. **Internal target:** submit December 10.

## The locked decision

Build **Ward**: a Relate-backed guard for multi-agent coding workflows. It does two things over one persisted graph:

1. `ward check <decision_id>` — before an agent acts on a cached decision, walk the `SUPERSEDES` chain forward and tell it whether the decision is still current, with the superseding decision if not.
2. `ward trace <step_id>` — after something breaks, walk backward through `USED_DECISION → PRODUCED → READ → Evidence/Agent` and reconstruct what was known, by whom, and which decisions had no evidence.

Single-file persistent store: `neo_db/ward.rl`, committed. Demo: a deterministic API-v1-vs-v2 handoff scenario in which the guard catches a stale decision and a flat `decisions.md` baseline does not.

## Why this idea survived

- **The rubric is 55/100 about the graph and reproducibility** (30 Relate + 25 functionality) plus 15 docs. A narrow tool with a real multi-hop query beats a broad clever app.
- **Past winners prove the pattern**: ConspiracyGraph, RegulatoryRisk GraphAgent, and Korca Triage won because relationships *were* the mechanism (propagation, contagion, routing) — not because they stored data for an LLM.
- **The judges' own words point here**: "does the graph drive the intelligence, or is it just storing data?"; "make exceptions visible"; the with-graph-vs-without-graph comparison structure.
- **The saturated ideas were killed by research**: generic agent memory (Loom, Synapse, Cairn, CodeMeridian, Blitzy, Neo4j's own "Agent memory" page), dependency risk (Neo4j's own launch demo), and incident blast radius (AFTERMATH already in the gallery). Ward's supersession-chain pre-action guard is not in the gallery.
- **Single-file mode is a free reproducibility win**: clone, run, inspect — no account, no server.

## Scope fence (do not cross)

- Exactly two Cypher operations. No third command.
- One seeded scenario. One baseline. One store.
- Hybrid delivery: real Relate/MCP wiring underneath, deterministic scripted inputs for the recording.
- Fallback if MCP eats time: a scripted harness simulating two agent processes. Same graph, same queries — only "Functionality" polish drops.

## Verified technical footing

`relate-db` 1.5.0 installed and tested in this environment. `import relate`, `relate.connect(":memory:")`, `db.execute(cypher, params)` returning row dicts. Both production queries were executed successfully against a seeded graph before any code was written — see `research/04-relate-hands-on.md`.

## Immediate next actions

| # | Action | Owner |
|---|---|---|
| 1 | Confirm repo is public and add topics `relate` + `relate-neo4j-hackathon` | You |
| 2 | Start Streams A (schema/core) and B (seed scenario) in parallel — prompts in `ops/03-agent-task-prompts.md` | Agents 1, 2 |
| 3 | Record the 90-second demo from `demo/demo.py` once Streams A+B land | You |
| 4 | Paste the exact Devpost README template answers into root `README.md` (already drafted) | You / Agent 4 |
| 5 | Fresh-clone QA on Dec 10, submit early | You |

## What is already done

The repo is scaffolded: root README matching the required template, `AGENTS.md` with Relate defaults, `neo_db/` with the schema and both verified queries, a working Python package (`ward/`), the seed scenario, the baseline, tests, and this full documentation set. Agents can start implementing against concrete interfaces today.
