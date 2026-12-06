# Ward

**A Relate-backed staleness guard and forensic trace for multi-agent coding workflows.**

## What It Is

Ward demonstrates two operations on a Relate property graph:

1. **`ward check`** — before an agent acts on a decision, Ward checks whether
   that decision has been superseded. Returns `STALE`, `CURRENT`, or `NOT_FOUND`.

2. **`ward trace`** — after something breaks, Ward reconstructs what every agent
   believed, what evidence grounded those beliefs, and flags decisions with no
   evidence as unverifiable.

Same graph. Same schema. Same engine. Guard before. Forensics after.

## The Problem

A coding agent reads a shared decision log and finds: "Use /api/v1/charge — stable
as of Nov 1." It writes the payment integration. The call returns HTTP 410 Gone.

What happened: a later session discovered v1 was deprecated, recorded a new decision
("Use /api/v2/charge"), but the flat file was never updated. The agent had no way
to know. It acted on a superseded decision.

Ward's graph encodes the supersession relationship directly:
`(dec-2)-[:SUPERSEDES]->(dec-1)`. Before the agent writes the integration, it calls
`ward check dec-1`. Ward traverses the supersession chain, finds dec-2 at the leaf,
and returns `STALE`. The agent redirects to v2. The call returns HTTP 200.

This repository includes a seeded scenario demonstrating this exact sequence —
baseline fails (410), Ward-guarded run succeeds (200) — using the same stub server
and the same graph. The guard is the `ward check` query described below.

## Quick Start

Requires Python 3.10+ and a terminal.

```bash
python -m pip install -r requirements.txt
python build_store.py
```

In a second terminal, start the stub payment API:

```bash
python stub/server.py
```

In the first terminal, run the three verification commands:

```bash
# 1. Guard: dec-1 is stale, so act on dec-2
python -m ward check dec-1

# 2. Forensics: who decided dec-1, and on what evidence?
python -m ward trace step-3

# 3. Full before/after demo: 410 without Ward, 200 with Ward
python demo/run_baseline.py && python demo/run_ward.py
```

## Expected Output

**`python -m ward check dec-1`**

```text
⚠  STALE  dec-1  →  dec-2  (1 hop behind)

Outdated:  Use /api/v1/charge for payment calls
Current:   Use /api/v2/charge — v1 deprecated and returns 410 after Dec 1

Act on dec-2, not dec-1.
```

**`python -m ward trace step-3`**

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Provenance trace for step-3 (write-payment-call)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  [1] Decision   dec-1
      Summary    Use /api/v1/charge for payment calls
      Made by    agent-a  (via step-1: research-api-version)
      Evidence   ev-1 — Client B API docs v1.2 — /api/v1/charge stable, no v2 support mentioned
      Grounding  VERIFIED ✓
      ⚠ NOTE: dec-1 has since been superseded by dec-2
               This step acted on a decision that is now stale.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1 decision(s) traced. 0 unverifiable.
```

**`python demo/run_baseline.py`** → `410 Gone` (the flat file still points at v1)

**`python demo/run_ward.py`** → `⚠ WARD: dec-1 is STALE` → redirect to dec-2 → `200 OK`

## Architecture

Ward's graph schema is a domain-specific projection of
[W3C PROV-DM](https://www.w3.org/TR/prov-dm/), the W3C Recommendation for
provenance modeling. Decisions and Evidence map to `prov:Entity`, Steps map to
`prov:Activity`, Agents map to `prov:Agent`. The `SUPERSEDES` relationship fuses
PROV's `wasDerivedFrom` and `wasInvalidatedBy` into a single edge — a simplification
appropriate for linear decision chains where supersession implies invalidation.

```text
(:Task)-[:HAS_RUN]->(:Run)-[:HAS_STEP]->(:Step)
(:Step)-[:READ]->(:Evidence)
(:Step)-[:PRODUCED]->(:Decision)
(:Decision)-[:SUPERSEDES]->(:Decision)
(:Decision)-[:BASED_ON]->(:Evidence)
(:Step)-[:USED_DECISION]->(:Decision)
(:Agent)-[:PERFORMED]->(:Step)
```

**Staleness check (`ward check`):** DAG leaf reachability. The supersession chain
forms a directed acyclic graph. `ward check` traverses reverse `SUPERSEDES` edges
and finds nodes with zero in-degree on that subgraph — the topological sources.
These are the current decisions. If the queried decision is not itself a source,
it is stale. The `WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)` clause is the
zero in-degree filter. Equivalent to Git's HEAD resolution on a branch.

**Provenance trace (`ward trace`):** Backward derivation-path traversal per
PROV-DM §3.3.1. Walks from a Step through its used Decisions back to producing
Steps, reading Agents and Evidence. Decisions with no evidence chain are flagged
as unverifiable — Ward reports its own coverage gaps rather than asserting
completeness.

**Append-only store:** Decisions are superseded, never mutated or deleted. This
follows the event-sourcing pattern applied to a property graph — full history
remains queryable at any point, which is what makes forensic trace possible.

**Single-writer design:** Ward uses sequential sessions, not concurrent writes.
Most real staleness bugs are exactly this — not a race condition between simultaneous
writers, but a later session that simply never read what an earlier session decided.
Single-writer is a design choice, not a limitation.

## How It Works

**Before acting — `ward check`**

An agent is about to use a decision. It calls `ward check <decision_id>`.
Ward runs two queries against `ward.rl`:

1. Does this decision exist? If not → `NOT_FOUND`. Stop.
2. Does anything supersede it (transitively)? If yes → `STALE` with the current
   decision surfaced. If no → `CURRENT`.

The agent reads the status. If `STALE`, it acts on the current decision instead.
If `CURRENT`, it proceeds. If `NOT_FOUND`, it halts and flags the missing reference.

**After breaking — `ward trace`**

Something went wrong. An agent called the wrong endpoint. `ward trace <step_id>`
walks backward through the graph: which decisions did that step use, who made
those decisions, what evidence grounded them? It returns the full derivation
chain. If a decision has no evidence, it is flagged as unverifiable — Ward shows
you exactly where the knowledge gap is.

## Why a Graph

The seeded `decisions.md` contains this entry:

```text
- id:      dec-1
- summary: Use /api/v1/charge — v1 endpoint stable as of 2026-11-01
- status:  current
```

The file says `status: current`. But dec-1 was superseded by dec-2 on 2026-12-02.
The file was never updated. An agent reading it has no way to know.

A graph encodes what a flat file cannot: **relationships between decisions across time.**
`(dec-2)-[:SUPERSEDES]->(dec-1)` is a first-class fact in the store. Ward queries
it directly. No string parsing. No file diffing. No polling for updates.

What a graph gives Ward that a flat file cannot:

| Capability | Flat file | Ward graph |
|---|---|---|
| Know dec-1 is superseded | ✗ (only if file updated) | ✓ (SUPERSEDES edge) |
| Know what superseded it | ✗ | ✓ (traverse to dec-2) |
| Know how many hops behind | ✗ | ✓ (length of path) |
| Trace who decided what | ✗ | ✓ (PERFORMED + PRODUCED) |
| Flag unverifiable decisions | ✗ | ✓ (missing BASED_ON edge) |

## How Ward Differs From Similar Projects

Memory Dial lets you toggle which memories an agent sees. Memory PR catches
memory loss at a git merge. Agent Trail shows who changed what after the fact.

Ward is the only submission where the same graph both **stops an agent from
acting on stale information** and **reconstructs why it failed** when something
still slips through — a guard and a forensic trace, sharing one schema.

The guard (`ward check`) and the forensics (`ward trace`) are not two separate
tools bolted together. They are two Cypher-backed operations on the same property graph.
The schema that makes staleness detection possible is the same schema that makes
provenance reconstruction possible. That is the architectural claim.

## Design Choices

**Sequential sessions, not concurrent writes.**
Ward uses a single-writer model. This is not a technical limitation of Relate
(which supports `read_only=True` connections for concurrent readers). It is a
deliberate design choice reflecting the target failure mode: most real staleness
bugs occur between sequential sessions, not simultaneous writers. Session A
decides something. Session B never reads it. Session C acts on Session A's
decision without knowing Session B superseded it. Ward is built for exactly this.

**Append-only store.**
Decisions are never deleted or mutated. When a decision is superseded, the old
node stays in the graph with a `SUPERSEDES` edge pointing to the new one. This
means the full decision history is always queryable. `ward trace` can reconstruct
what any agent believed at any point in time — including decisions that are now stale.

**Three states, not two.**
`ward check` returns `NOT_FOUND` as a first-class query state, not a silent
fallthrough. A missing decision ID is a legitimate query result — the agent
referenced something that was never recorded. Silently returning `CURRENT` for a
missing ID would read as a bug. `NOT_FOUND` exits with code 2, distinct from
success (0) and general errors (1).

**Optional visualization, deliberately separate.**
`python -m ward viz` writes `ward_graph.html`, an interactive view of Decision
nodes and `SUPERSEDES` edges. It is a read-only convenience view, not a third
core operation; `check` and `trace` do not depend on it.

## Prompts Used With Relate

See [`prompts/prompts_used.md`](prompts/prompts_used.md) for all prompts used
with Relate during development, including schema design, query construction,
and debugging sessions.

## License

MIT License. See [LICENSE](LICENSE).
