# Ward — Final Idea Document (locked, v2)

> **Source of truth for what Ward is and why it is built this way.** Everything agents build from this document, not from any earlier version. Technical verification details live in `../research/07-api-assumption-checks.md`; the technical spec delta lives in `06-locked-spec.md`.

## One-sentence pitch

Ward is a Relate-backed guard for multi-agent coding workflows that stops agents from acting on superseded decisions, and reconstructs exactly what every agent believed and why when something still slips through.

## The problem

Multi-agent coding teams share decisions through flat files — `decisions.md`, inline comments, shared docs. Those files go stale. A decision gets superseded in one session; the next agent reads the old file, doesn't know, and acts on it anyway. By the time something breaks in production, nobody can reconstruct which agent read what, when, or why.

**The specific failure mode Ward is built around:**

Agent A researches the payments API in November. Writes `dec-1`: *use /api/v1/charge.* In December, Agent B reads `decisions.md`, finds `dec-1` marked `current`, and writes the API call. The endpoint was deprecated December 1st. HTTP 410. Payment fails. The flat file never updated.

## The solution: two Cypher operations, one graph, one schema

### `ward check` — pre-action staleness guard

Before an agent acts on a decision, it checks the graph. If the decision has been superseded — by one hop or several — Ward surfaces the current decision and blocks the action.

**Query (locked, final — no conditional fallback):**

```cypher
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
```

**Outputs (three states, no silent misclassification):**

- `STALE` — superseded, current decision surfaced, action blocked
- `CURRENT` — decision exists and is live, proceed
- `NOT_FOUND` — no such decision in the store (existence check runs first; a missing ID never silently returns CURRENT)

**Existence check (runs before staleness query):**

```cypher
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id
LIMIT 1
```

### `ward trace` — post-hoc forensic provenance

When something breaks, Ward reconstructs the full decision chain: which step used which decision, who made it, what evidence they read, and — critically — flags any decision that has no linked evidence (meaning it's unverifiable).

**Query (locked):**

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

## Graph schema (locked)

```
(:Task)-[:HAS_RUN]->(:Run)-[:HAS_STEP]->(:Step)
(:Step)-[:READ]->(:Evidence)
(:Step)-[:PRODUCED]->(:Decision)
(:Decision)-[:SUPERSEDES]->(:Decision)
(:Decision)-[:BASED_ON]->(:Evidence)
(:Step)-[:USED_DECISION]->(:Decision)
(:Agent)-[:PERFORMED]->(:Step)
```

Persisted to a single file: `ward.rl`, committed to the repo.

## What the demo proves

| Without Ward | With Ward |
|---|---|
| Agent reads `decisions.md` | Agent calls `ward check dec-1` |
| Finds `dec-1` marked current | Graph returns STALE, hops_behind=1 |
| Calls `/api/v1/charge` | Redirected to `dec-2` → `/api/v2/charge` |
| **HTTP 410** | **HTTP 200** |

Same scenario, same seeded data, same engine. The graph is the only difference.

Then `ward trace step-3` reconstructs: Agent A made dec-1, read ev-1 (v1 docs), no v2 info existed yet. Dec-3 (timeout config) surfaces with no evidence — flagged as unverifiable. One graph, two distinct capabilities, forensically useful output.

## How Ward is different from every other submission

> *"Memory Dial lets you toggle which memories an agent sees. Memory PR catches memory loss at a git merge. Agent Trail shows who changed what. Ward is the only one where the same graph both stops an agent from acting on stale information and reconstructs why it failed when something still slips through — a guard and a forensic trace, sharing one schema."*

**This paragraph must appear prominently** — in the README (under "Why not just..."), in the Devpost description, and cited verbatim during any judge Q&A. It's not background context; it's the differentiation argument. If a judge only reads one paragraph, this is the one.

## Tone and honesty discipline

The demo is a **seeded demonstration of a mechanism**, not a claim that Ward "solves" multi-agent coordination broadly. The README and Devpost language must stay mechanism-focused:

- ✅ *"Ward demonstrates a staleness guard and forensic trace on a seeded scenario"*
- ✅ *"The same Cypher operations generalize to longer supersession chains"*
- ❌ ~~*"Ward solves the multi-agent coordination problem"*~~
- ❌ ~~*"Ward prevents all stale decisions in production"*~~

This honesty is itself a credibility signal. Judges (especially ABK) reward verified claims over aspirational ones. Modest language about scope, confident language about mechanism.

## Stack and constraints

- **Language:** Python only (`pip install relate-db==1.5.0`, `requests`)
- **Store:** `relate.connect("ward.rl")` — single-file, single-writer, sequential sessions
- **Single-writer framing:** A design choice, not a limitation. Sequential sessions are exactly the failure mode Ward is built for — not a race condition, but an agent in a later session acting on a decision the graph already knows is stale.
- **MCP wiring:** Stretch goal. Core baseline is embedded Python calling Relate directly. Build order: schema → queries → demo → MCP only after demo is solid.
- **Demo mode:** Deterministic seeded scenario for video recording reliability. Same engine, controlled inputs. Not a mock.

## Stretch goal: interactive graph visualization (Day 2–3 only if slack exists)

### Why it matters

Right now the only interface is a terminal printing structured text. The rubric explicitly rewards "how easily judges can use the submission... running and exploring with Relate." A terminal is functional but not inviting to explore. A visual rendering of the supersession chain — with the stale edge highlighted — turns Ward from "read my output" to "see the graph."

### Implementation path (cheapest viable)

Relate's Python API includes `from relate.viz import to_visualization_graph`, which wraps the `neo4j-viz` library. The `render` method returns an HTML object that displays in environments supporting HTML rendering, such as Jupyter notebooks or Streamlit applications.

The `neo4j-viz` package wraps the Neo4j Visualization JavaScript library (NVL). The only mandatory fields for a node are the `id`, and `source` and `target` for a relationship.

**Concrete plan:**

1. Add `neo4j-viz` to `requirements.txt`
2. Add one file: `ward/visualize.py`
3. Query all `Decision` nodes and `SUPERSEDES` relationships from `ward.rl`
4. Build `neo4j_viz.Node` objects — stale decisions in red, current in green
5. Build `neo4j_viz.Relationship` objects with caption `SUPERSEDES`
6. Call `VG.render()` → produces self-contained interactive HTML
7. Save to `ward_graph.html` — a judge can double-click it
8. Add `python -m ward viz` as an optional third CLI command (non-core, clearly labeled as visualization convenience)

**Scope rules (non-negotiable):**

- This does NOT become a core feature. Ward is still exactly two operations: check + trace
- It ships only if `check` and `trace` are fully working and tested first
- If it threatens the Day 3 README/prompts deadline, it gets cut
- It never appears in the video script unless shots 1–6 are already recorded and clean

### What it scores

Directly addresses *"Relate and connected context"* (30pts) — proves the graph isn't just queried but visually explorable. Also addresses *"Functionality and completeness"* (25pts) — a judge can open an HTML file and see the supersession chain without running Python.

## Scope (intentional, locked)

**Core (non-negotiable):** Exactly two features — `ward check` and `ward trace`. Scoped deliberately — finishable and polished in 5 days rather than broad and half-working. Nothing gets added to core.

**Stretch tier 1:** Interactive HTML graph visualization (`ward viz`). Only after core is solid. Day 2–3 only.

**Stretch tier 2:** MCP skill wiring. Only after stretch tier 1 is resolved (shipped or cut). Day 4 only.

## Why it wins on the rubric

| Dimension | Points | Why Ward scores here |
|---|---|---|
| Relate + connected context | 30 | Graph traversal IS the guard. Remove the graph, the product doesn't exist. Stretch viz adds visual exploration. |
| Functionality + completeness | 25 | Two working CLI commands, three output states (STALE/CURRENT/NOT_FOUND), measurable 410→200 flip, fresh-clone tested |
| Usefulness | 20 | Real failure mode every multi-agent team hits. Language stays mechanism-focused, not aspirational. |
| Docs + clarity | 15 | README to template, prompts_used.md, locked video script, differentiation paragraph prominent |
| Creativity | 10 | Guard + forensic trace sharing one schema is a novel framing |

**Projected score: 80–91/100.**

## Repo structure (updated)

```
ward/
├── README.md
├── LICENSE (MIT)
├── requirements.txt (relate-db==1.5.0, requests, neo4j-viz)
├── ward.rl
├── decisions.md
├── build_store.py
├── ward/
│   ├── __init__.py
│   ├── __main__.py
│   ├── schema.py
│   ├── seed.py
│   ├── check.py        ← existence check + staleness query
│   ├── trace.py
│   ├── cli.py
│   └── visualize.py    ← stretch, Day 2–3 only
├── stub/
│   ├── __init__.py
│   └── server.py
├── demo/
│   ├── run_baseline.py
│   ├── run_ward.py
│   └── video_script.md
├── prompts/
│   └── prompts_used.md
└── pyproject.toml
```

This is locked. The idea is defined, differentiated, scoped, honestly framed, and has a concrete stretch path that doesn't threaten the core. Agents build from this document, not from any earlier version.

---

## Addendum — architectural grounding (documentation uplift, no code change)

**One sentence for the Devpost description:**

> Ward's schema is a domain-specific projection of W3C PROV-DM onto a Relate property graph — decisions as entities, steps as activities, supersession as fused derivation + invalidation.

The graph is additionally characterized by: DAG leaf reachability for `ward check` (the same operation as resolving Git HEAD on a branch), backward derivation-path traversal (PROV-DM §3.3.1) for `ward trace`, and an append-only decision event graph — event sourcing applied to a property graph. Decisions with no evidence chain are flagged unverifiable: Ward reports its own coverage gaps rather than asserting completeness.

**Full research:** `../research/08-prov-and-graph-foundations.md`. **Quick reference:** `../architecture/05-formal-foundations.md`. **README text:** the `## Architecture` section at the repo root. **Single agent reference:** `../architecture/00-canonical-architecture.md` (sections 3–6 are mandatory reading before any implementation).

**Agent instructions at Prototype (not executed in this phase):** Agent 3 adds the Architecture section, the Devpost sentence, and a `prompts_used.md` entry recording "Researched W3C PROV-DM alignment to ground Ward's schema in established provenance standards"; Agent 1 adds PROV-DM mapping comments to `schema.py` (e.g. `# Decision = prov:Entity; SUPERSEDES = prov:wasDerivedFrom + prov:wasInvalidatedBy`). No schema, query, or demo changes.
