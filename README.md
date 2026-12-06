# Ward

A Relate-backed guard for multi-agent coding workflows: it stops an agent from acting on a decision that has been superseded, and when something still breaks it traces exactly what every agent believed and why.

## Use case

Developers running multi-session or multi-agent coding workflows silently diverge on stale shared state. Today nothing checks whether a cached decision is still current before an agent acts on it, and after a failure nobody can reconstruct what each agent knew at the time. The relationships are the mechanism of the problem: a decision *supersedes* another decision, a step *used* a decision, an agent *performed* the step, and an evidence node *supports* (or fails to support) the decision. Those chains — not text similarity — are what answer "is this still true?" and "who believed what, when?"

Ward exposes two operations over one graph:

- `ward check <decision_id>` — walks the `SUPERSEDES` chain forward and returns current-or-stale, with the superseding decision. An agent calls this before relying on a cached fact.
- `ward trace <step_id>` — walks backward through `USED_DECISION → PRODUCED → READ → Evidence/Agent` and reconstructs what was known, by whom, and which decisions were unverifiable. A human calls this after something breaks.

## How it uses Relate

- Mode: **single file** (`neo_db/ward.rl`)
- Why this mode: judges can clone the repo, open the `.rl` file with the Relate CLI or Python client, and run both queries with zero setup and no server or signup. It makes "persist your graph" literal and inspectable, and it matches Relate's embedded, one-file design. In-memory mode would vanish on process exit; a directory is fine but the single file is the clearest artifact in a video and in a repo.
- What the graph models: `Agent`, `Task`, `Run`, `Step`, `Evidence`, `Decision` nodes connected by `HAS_RUN`, `HAS_STEP`, `PERFORMED`, `READ`, `PRODUCED`, `SUPERSEDES`, and `USED_DECISION` relationships. Supersession chains and provenance paths are traversed in Cypher; the same store can be queried through the Python library, the CLI, or MCP.

## Setup and run

Prerequisites: Python 3.9+, Relate 1.5.0 (`pip install relate-db` or the CLI installers below).

```bash
# Python library (this repo's path)
python -m pip install -r requirements.txt

# Optional: Relate CLI, for inspecting the store directly
# macOS / Linux: curl -sSfL https://relatedb.ai/install.sh | bash
# Windows:       powershell -ExecutionPolicy ByPass -c "irm https://relatedb.ai/install.ps1 | iex"

# Rebuild the persisted store from the deterministic seed scenario
python demo/seed_scenario.py

# The two operations
python -m ward.cli check d1
python -m ward.cli check d2
python -m ward.cli trace s2

# Full scripted 90-second scenario (seed -> caught stale -> baseline fails -> trace)
python demo/demo.py
```

Inspect the graph directly with the CLI:

```bash
relate -d neo_db/ward.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label"
```

## Where the data lives

`neo_db/ward.rl` — a single-file persistent Relate store, committed to this repo. `neo_db/queries/` holds the two Cypher statements as standalone `.cypher` files. `docs/` holds the design-research and build documentation.

## The two Cypher operations

Both are kept verbatim in `neo_db/queries/` and exercised by `tests/`.

**1. Pre-action staleness check** (`neo_db/queries/check_stale.cypher`):

```cypher
MATCH (d:Decision {id: $id})
OPTIONAL MATCH (d)-[:SUPERSEDES*1..10]->(newer:Decision)
WITH d, [n IN collect(DISTINCT newer) WHERE n IS NOT NULL] AS chain
RETURN d.id AS checked_id, d.statement AS original, size(chain) AS hops,
       CASE WHEN size(chain) = 0 THEN [d.id]
            ELSE [n IN chain WHERE NOT (n)-[:SUPERSEDES]->(:Decision) | n.id] END AS current_ids,
       CASE WHEN size(chain) = 0 THEN [d.statement]
            ELSE [n IN chain WHERE NOT (n)-[:SUPERSEDES]->(:Decision) | n.statement] END AS current_statements,
       size(chain) > 0 AS stale
```

**2. Post-hoc provenance trace** (`neo_db/queries/trace_provenance.cypher`):

```cypher
MATCH (s:Step {id: $id})
OPTIONAL MATCH (s)-[:USED_DECISION]->(used:Decision)
OPTIONAL MATCH (s)-[:READ]->(ev:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(s)
OPTIONAL MATCH (r:Run)-[:HAS_STEP]->(s)
OPTIONAL MATCH (t:Task)-[:HAS_RUN]->(r)
WITH s, a, r, t,
     [u IN collect(DISTINCT used) WHERE u IS NOT NULL] AS decisions,
     [e IN collect(DISTINCT ev) WHERE e IS NOT NULL] AS evidence
RETURN s.id AS step_id, s.action AS action, a.name AS agent, t.title AS task, r.id AS run_id,
       [u IN decisions | {id: u.id, statement: u.statement, status: u.status, evidence_id: u.evidence_id}] AS decisions_used,
       [e IN evidence | {id: e.id, content: e.content, source: e.source}] AS evidence_read,
       [u IN decisions WHERE u.evidence_id IS NULL | u.id] AS unverifiable_decision_ids
```

## Demo

`demo/demo.py` runs the seeded API-v1-vs-v2 scenario end to end. `demo/baseline/decisions.md` is the flat-file baseline that loses on the same scenario. The 90-second storyboard is in `docs/architecture/04-demo-storyboard.md`.

## Prompts used with Relate

The agent-setup prompt and the `AGENTS.md` block recommended by the Relate docs are in `docs/ops/03-agent-task-prompts.md`. The skill is installed with `relate skill install --agent opencode` (or the agent's name). MCP read-only access: `relate serve --mcp stdio --database ./neo_db/ward.rl --read-only`.

## Documentation

Start at `docs/README.md`. The full design process — Empathize, Define, Ideate, Prototype, Test, Ship — and the research behind the decisions are in `docs/process/` and `docs/research/`.
