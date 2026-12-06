# Ward

> **Status: locked design draft.** We are in the research / define / ideate phase; implementation starts at Prototype. The source of truth for what Ward is and why is `docs/process/07-final-idea-document.md`; technical spec in `docs/process/06-locked-spec.md`.

Ward stops an AI coding agent from acting on a decision that has been quietly superseded — and when something still breaks, it traces exactly what every agent believed and why, using Relate's graph to do both with zero server.

## Why not just an agent-memory tool?

> Memory Dial lets you toggle which memories an agent sees. Memory PR catches memory loss at a git merge. Agent Trail shows who changed what. Ward is the only one where the same graph both stops an agent from acting on stale information and reconstructs why it failed when something still slips through — a guard and a forensic trace, sharing one schema.

This paragraph also goes in the Devpost description and is cited verbatim in judge Q&A. If a judge reads one paragraph, this is the one.

## Use case

When two coding-agent sessions share a project, one can make a decision ("use API v1"), a later session can supersede it ("client now supports v2"), and nothing tells the first agent's continuation that the ground moved. It doesn't error — it quietly diverges and ships wrong code. Ward closes that gap with two commands sharing one graph:

- `ward check <decision_id>` — an agent calls this **before acting** on a cached decision. It walks the `SUPERSEDES` chain to the current head and surfaces the truth if the decision is stale.
- `ward trace <step_id>` — a developer calls this **after something breaks**. It walks backward through decisions to the evidence and agent that produced them, and flags unverifiable decisions.

Both answers are relationship traversals, not lookups. A key-value store or a flat markdown file cannot do either without re-implementing a graph by hand.

## How it uses Relate

- Mode: **single file** (`ward.rl` — see open item below)
- Why this mode: judges can clone the repo, open the `.rl` file with the Relate CLI, Python client, or MCP, and run both queries with zero setup — no signup, no server. It makes "persist your graph" literal and inspectable, and matches Relate's embedded, one-file design. In-memory would vanish on process exit.
- What the graph models: `Task`, `Run`, `Step`, `Agent`, `Evidence`, `Decision` nodes connected by `HAS_RUN`, `HAS_STEP`, `PERFORMED`, `READ`, `PRODUCED`, `SUPERSEDES`, `BASED_ON`, and `USED_DECISION` relationships.
- Sessions are **sequential**, never concurrent. Relate allows one writable process per store; "Session A finishes, Session B starts later and inherits stale state" is the honest, realistic bug — not a race condition.
- Scope: core is exactly `ward check` + `ward trace`. Stretch tier 1 is an optional interactive HTML graph (`ward viz`, Days 2–3 only if check/trace are tested and the docs deadline is safe); stretch tier 2 is MCP wiring, Day 4 only. Embedded Python is the committed baseline; the rules accept CLI, embedded use, WASM, MCP, Bolt or HTTP.

## Architecture

Ward's graph schema is a domain-specific projection of [W3C PROV-DM](https://www.w3.org/TR/prov-dm/), the W3C Recommendation for provenance modeling. Decisions and Evidence map to `prov:Entity`, Steps map to `prov:Activity`, Agents map to `prov:Agent`. The `SUPERSEDES` relationship fuses PROV's `wasDerivedFrom` and `wasInvalidatedBy` into a single edge — a simplification appropriate for linear decision chains where supersession implies invalidation.

**Staleness check** (`ward check`): DAG leaf reachability. The supersession chain forms a directed acyclic graph. `ward check` traverses reverse `SUPERSEDES` edges and finds nodes with zero in-degree (the topological sources) — these are the current decisions. If the queried decision is not itself a source, it's stale.

**Provenance trace** (`ward trace`): Backward derivation-path traversal per PROV-DM §3.3.1. Walks from a Step through its used Decisions back to producing Steps, reading Agents and Evidence. Decisions with no evidence chain are flagged as unverifiable — Ward reports its own coverage gaps rather than asserting completeness.

The graph is append-only: decisions are superseded, never mutated or deleted. This follows the event-sourcing pattern applied to a property graph — full history remains queryable, which is what makes forensic trace possible.

Full mapping and references: `docs/research/08-prov-and-graph-foundations.md` and `docs/architecture/05-formal-foundations.md`.

## The two locked Cypher operations

**`ward check` — pre-action staleness guard.** An existence check runs first so a missing id never reads as CURRENT:

```cypher
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id
LIMIT 1
```

Then the locked staleness query (named-path version — no conditional fallback):

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
```

Three states: **STALE** (row returned — current decision surfaced, action blocked), **CURRENT** (exists, no incoming supersession), **NOT_FOUND** (existence check found nothing). `SUPERSEDES` points newer → older, so the check walks incoming edges.

**`ward trace` — post-hoc provenance reconstruction**

```cypher
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision, d.summary AS what_was_decided,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary
```

A decision with no evidence returns null `evidence_id` and is reported as **unverifiable** — exceptions made visible.

## Setup and run (planned for Prototype)

```bash
python -m pip install -r requirements.txt        # relate-db==1.5.0, requests (+ neo4j-viz if viz ships)
python build_store.py                            # generate the committed .rl
python -m ward check dec-1                       # STALE dec-1 -> dec-2 (hops_behind=1)
python -m ward check dec-2                       # CURRENT dec-2
python -m ward check dec-999                     # NOT_FOUND (stderr, exit 2)
python -m ward trace step-3                      # dec-1, Agent A, ev-1
python -m ward trace step-4                      # dec-3, unverifiable
```

Inspect directly:

```bash
relate --database ward.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n"
```

## Demo

The demo produces **real damage**: a stub server returns HTTP 410 Gone for `/api/v1/charge` and 200 for `/api/v2/charge`.

1. Session A records `dec-1` ("use `/api/v1/charge`") backed by `ev-1`.
2. A later run records `ev-2` and `dec-2` ("use `/api/v2/charge`"), which supersedes `dec-1`.
3. Session B reads the flat `decisions.md`, calls `/api/v1/charge`, and gets a real **410** with a stack trace.
4. Same session, same starting state, but calls `ward check dec-1` first → STALE → calls `/api/v2/charge` → **200**.
5. `ward trace step-4` flags `dec-3` as unverifiable.

Shot-by-shot: `docs/architecture/04-demo-storyboard.md`.

## Where the data lives

The committed single-file store will be `ward.rl` at the repo root, with schema and Cypher spec files in `neo_db/`. **Open item:** the earlier "Neo DB subfolder" requirement points to `neo_db/ward.rl`; the locked build spec says root `ward.rl`. Recommendation: store at root for discoverability, keep `neo_db/` as the schema/query documentation home. Confirm at Prototype kickoff.

## Prompts used with Relate

To be added at Prototype as `prompts/prompts_used.md`. Draft setup prompt is in `docs/ops/03-agent-task-prompts.md` and the `AGENTS.md` block at the repo root.

## Honest scope

Ward demonstrates a staleness guard and forensic trace on a seeded scenario; the same Cypher operations generalize to longer supersession chains. It does not claim to solve multi-agent coordination broadly or prevent every stale decision in production. Modest about scope, confident about mechanism.

## Documentation

Full trail: `docs/README.md`. Start with `docs/process/07-final-idea-document.md` (source of truth), `docs/process/06-locked-spec.md` (technical spec), `docs/research/06-competitive-scan-v2.md` (competition), and `docs/research/07-api-assumption-checks.md` (verified assumptions).
