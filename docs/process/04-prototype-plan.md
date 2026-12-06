# 4. Prototype — days 5–17 (compressed to days 1–4 in the 5-day sprint)

## Architecture at a glance

One embedded Relate store. A thin Python write layer, two read-only Cypher queries, two CLI entry points, a deterministic seed scenario, and a flat-file control. See `../architecture/01-system-design.md`.

## Graph schema (unchanged from the brief)

```cypher
(:Task)-[:HAS_RUN]->(:Run)-[:HAS_STEP]->(:Step)
(:Step)-[:READ]->(:Evidence)
(:Step)-[:PRODUCED]->(:Decision)
(:Decision)-[:SUPERSEDES]->(:Decision)
(:Step)-[:USED_DECISION]->(:Decision)
(:Agent)-[:PERFORMED]->(:Step)
```

Full property definitions in `../architecture/02-graph-schema.md` and `../../neo_db/schema.cypher`.

## The two commands

### `ward check <decision_id>`

Walks the `SUPERSEDES` chain forward; returns current-or-stale, with the superseding node if stale. This is what an agent calls via the MCP skill before relying on a cached fact. Verified query: `../../neo_db/queries/check_stale.cypher`.

### `ward trace <step_id>`

Walks backward through `USED_DECISION → PRODUCED → READ → Evidence/Agent`, reconstructing what was known, by whom, at the time. Flags decisions with no evidence node as unverifiable. Verified query: `../../neo_db/queries/trace_provenance.cypher`.

## Demo scenario (90 seconds, visible damage)

1. Agent session A decides "use API v1, client B doesn't support v2", backed by an evidence node.
2. A later run supersedes that decision: "client B now supports v2."
3. Agent session B, unaware, is about to write code against v1 — calls `ward check d1` first, gets **blocked** with the superseding decision shown, and switches to v2-compatible code.
4. Cut to the baseline: same scenario, agent reading only `decisions.md`, ships the v1 call against a v2-only endpoint → visible runtime error.
5. One decision slips through on purpose (no evidence node) → `ward trace` reconstructs the gap and flags it **unverifiable**, matching ABK's "make exceptions visible".

## Delivery model

Hybrid (closed in Define): real MCP/skill wiring underneath, seeded deterministic inputs for the recording. Fallback: scripted harness simulating two agent processes.

## Repo layout decisions

- `neo_db/` — the "Neo DB" folder: single-file store, schema, and standalone Cypher files. This is the inspectable artifact judges open.
- `ward/` — Python package: write layer, query wrappers, CLI.
- `demo/` — seed script, demo runner, baseline.
- `docs/` — process, research, architecture, ops.
- `tests/` — query and scenario tests.

## Streams

See `../ops/02-work-breakdown.md`. Copy-paste agent prompts in `../ops/03-agent-task-prompts.md`.
