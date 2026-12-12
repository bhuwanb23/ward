# Devpost Submission — Ward

> **How to use this file:** Paste only the content inside each `~~~` block into the matching Devpost field.
> The notes outside the blocks are submission guidance and should not be pasted.
>
> **Deadline:** December 11, 6:00 PM PST.
> **Repo:** https://github.com/bhuwanb23/ward

---

## 1. Project name

~~~
Ward — the graph knew, the flat file didn't
~~~

*43 characters. Maximum: 60.*

---

## 2. Tagline / elevator pitch

~~~
A Relate-backed guard that stops coding agents acting on superseded decisions — and a forensic trace that shows what they believed, why, and whether they were justified at the time.
~~~

---

## 3. Inspiration

~~~
# The failure was not a bug. It was a missing relationship.

> **A flat decision log records what was decided. It cannot express what replaced it.**

Multi-agent coding workflows fail quietly:

- Session A records a decision.
- Session B later discovers that decision is obsolete and supersedes it.
- Session C still reads the original entry and acts on outdated information.

The code may be perfectly reasonable. The model may be working exactly as instructed. The failure occurs because the relationship between the old and new decisions was never represented as traversable data.

### The Ward scenario

| Session | What happens | What the agent knows |
|---|---|---|
| **A — Research** | `agent-a` reads the API documentation and records `dec-1`: use `/api/v1/charge`. | “v1 is stable.” |
| **B — Implementation** | `agent-b` trusts the shared decision log and writes the payment integration against v1. | “v1 is still current.” |
| **C — Deprecation update** | `agent-a` discovers v2, records `dec-2`, and supersedes `dec-1`. | “v1 returns HTTP 410 after December 1.” |

`agent-b` then calls `/api/v1/charge` and receives **HTTP 410 Gone**.

Nothing about the generated code was inherently wrong. Agent B used the decision it found. The missing piece was the edge:

```text
dec-2 ──SUPERSEDES──▶ dec-1
```

Ward was built around that gap:

> **Relationships should not be comments in a file. They should be graph data that an agent can query before acting.**

Ward makes two moments explicit:

1. **Before action:** *Is this decision still safe to use?*
2. **After failure:** *Which agent acted on what, based on which evidence — and was that belief ever grounded?*
~~~

---

## 4. What it does

~~~
# Two operations. One graph. Guard before. Forensics after.

Ward is a two-operation graph guard over a single persistent Relate store.

| Operation | When it runs | Question it answers | Primary output |
|---|---|---|---|
| **`ward check <decision_id>`** | Before an agent relies on a decision | “Is this decision still current?” | `STALE`, `CURRENT`, or `NOT_FOUND` |
| **`ward trace <step_id>`** | After a step completes or fails | “What did this step believe, and why?” | Decisions, producing steps, agents, evidence, and grounding status |

The same schema supports both operations. One query prevents an outdated action; the other reconstructs provenance when an action has already happened. `ward trace` also accepts `--at YYYY-MM-DD` to evaluate the same chain as of a past date.

Both operations support `--json` for agent harnesses. `ward check --json` includes an explicit `action` field: `proceed`, `redirect`, or `stop`, plus the steps that used the decision. `ward trace --json` includes a citation-ready `path` of graph edges.

Ward also ships a read-only MCP server (`python -m ward.mcp_server`) that exposes `ward_check` and `ward_trace` as tools, plus `ward://decisions` and `ward://schema` resources and two prompts: `check-before-edit` and `handoff-after-step`. The agent calls the tools directly; it does not shell out or parse prose.

## `ward check` — the pre-action guard

Before acting, an agent asks Ward whether a cached decision is still safe to use.

Ward first confirms that the decision exists, then traverses incoming `SUPERSEDES` edges to the current head of the decision graph.

| Result | Meaning | Required agent behavior |
|---|---|---|
| **`STALE`** | A newer decision supersedes the supplied decision. | Stop and act on the current decision returned by Ward. |
| **`CURRENT`** | No newer decision supersedes it. | Proceed. |
| **`NOT_FOUND`** | The supplied ID does not exist in the store. | Stop; do not treat the unknown ID as current. |

A stale result also reports `hops_behind`, so the agent knows how far its cached decision is from the current head.

```text
$ python -m ward check dec-1

⚠  STALE  dec-1  →  dec-2  (1 hop behind)

Outdated:  Use /api/v1/charge for payment calls
Current:   Use /api/v2/charge — v1 deprecated and returns 410 after Dec 1

Act on dec-2, not dec-1.
```

`NOT_FOUND` is a first-class result with its own exit code. A mistyped or invented ID can never accidentally fall through to `CURRENT`.

## `ward check --stale` — batch audit

A session may hold many cached decisions. The batch audit checks all of them in one pass and returns only the stale ones:

```text
$ python -m ward check --stale
STALE decisions: 1
  dec-1  →  dec-2  (1 hop behind)
```

`--json` returns the same list for an agent harness. Add `--fail-on-stale` to make CI exit 3 when the audit finds a stale decision.

## Ten gallery-inspired additions

I reviewed the [Relate hackathon gallery](https://relate.devpost.com/project-gallery), [Graph Hacks](https://www.wemakedevs.org/hackathons/falkordb/projects/all), and other agent-memory hackathons. The repeated patterns were: show the path, show the blast radius, hand off to the next agent, admit uncertainty, fail in CI, and give agents read-only context over MCP.

| # | Addition | How it fits |
|---|---|---|
| 1 | **Blast radius** | `check` returns `affected_steps`; the agent sees which steps used the decision. |
| 2 | **Typo suggestions** | `NOT_FOUND` returns close decision IDs; an invented ID still stops. |
| 3 | **Coverage audit** | `check --coverage` reports stale and unverified decisions. |
| 4 | **Manifest audit** | `check --manifest FILE` audits a whole session list. |
| 5 | **CI stale gate** | `--fail-on-stale` exits 3. |
| 6 | **Next-agent handoff** | `trace --handoff` prints a compact brief. |
| 7 | **Citation path** | `trace --json` returns `source` / `type` / `target` edges. |
| 8 | **CI evidence gate** | `--fail-on-unverifiable` exits 3 on a gap. |
| 9 | **MCP resources** | `ward://decisions` and `ward://schema`. |
| 10 | **MCP prompts** | `check-before-edit` and `handoff-after-step`. |

Research notes and rejected ideas: `docs/research/09-hackathon-gallery-features.md`.

## `ward trace` — the forensic reconstruction

After something goes wrong, Ward walks backward from a step through:

```text
Step
  → decisions used
  → producing step
  → agent that performed it
  → evidence read or directly attached
```

Ward reports whether each decision is grounded in evidence. If no evidence path exists, the decision is explicitly marked **`UNVERIFIABLE`** rather than being silently treated as trustworthy.

```text
$ python -m ward trace step-4

[1] Decision   dec-3 — Set request timeout to 30 seconds
    Made by    — (no producing step recorded)
    Evidence   — (none)
    Grounding  ⚠ UNVERIFIABLE — no evidence recorded for this decision
```

Most provenance views show what a system knows. Ward also exposes what it cannot verify.

## `ward trace --at` — time-travel provenance

The same trace can be evaluated **as of a date**, not just as of today. This answers the question incident reviews actually need: *was the agent wrong, or did the world change after it acted?*

```text
$ python -m ward trace step-3 --at 2026-11-20
      At 2026-11-20  CURRENT_AT_TIME — dec-1 was the head; no newer decision existed yet.

$ python -m ward trace step-3 --at 2026-12-03
      At 2026-12-03  STALE_AT_TIME — superseded by dec-2 on 2026-12-02.
```

On Nov 20, the agent was justified: `dec-1` was the current head. By Dec 3, `dec-2` had superseded it, so the same action was stale. Ward also reports `NOT_YET_MADE` when the decision did not exist on the requested date. This is a flag on the existing `trace` operation, not a third command, and it is possible because the store is append-only.

## The live demonstration

The demo uses the same seeded scenario for both runs. Only the source of decision freshness changes.

| Stage | Baseline: flat `decisions.md` | Ward-guarded run |
|---|---|---|
| Decision source | Text entry claiming v1 is current | Relate graph query |
| Pre-action check | None | `ward check dec-1` |
| Result | Trusted stale `dec-1` | `STALE → dec-2` |
| Endpoint called | `/api/v1/charge` | `/api/v2/charge` |
| API response | **HTTP 410 Gone** | **HTTP 200 OK** |

The 90-second demo then shows both forensic paths:

- `ward trace step-3` reconstructs verified provenance and notes that `dec-1` has since been superseded.
- `ward trace step-4` flags `dec-3` as `UNVERIFIABLE` because no evidence was recorded.

> **The graph knew. The flat file didn't.**
~~~

---

## 5. How we built it

~~~
# Built on Relate. Designed around relationships.

Ward is a Python CLI over an embedded Relate property graph.

| Layer | Implementation | Purpose |
|---|---|---|
| **Interface** | Python CLI | `ward check`, `ward trace`, and optional `ward viz` |
| **Agent interface** | `ward/mcp_server.py` | Read-only MCP tools for `ward_check` and `ward_trace`, plus resources and prompts; stdlib stdio, no listener |
| **Core logic** | `ward/check.py`, `ward/trace.py`, `ward/cli.py` | State classification, provenance traversal, exit codes, and reporting |
| **Query engine** | RelateDB 1.5.0 | In-process Cypher execution through Python DB-API 2.0 |
| **Persistence** | `ward.rl` | A committed, single-file Relate store |
| **Demo environment** | Python stub API | `/api/v1/charge` returns 410; `/api/v2/charge` returns 200 |

There is no database server to provision, no network hop between Ward and the graph, and no daemon to operate. Relate executes the work in-process. The only optional process is the local payment stub used to produce the 410/200 demo; it is a demo fixture, not part of the graph path.

AI coding tools (Codebuff) assisted with implementation, documentation, and video production. The shipped runtime has no LLM and no API-key dependency: both operations are deterministic Cypher traversals.

## Graph schema

The seeded scenario contains **15 nodes** and **20 relationships**.

| Node label | Role in Ward | W3C PROV-DM interpretation |
|---|---|---|
| `Task` | Top-level unit of work | `prov:Entity` |
| `Run` | One agent session or execution attempt | `prov:Activity` |
| `Step` | An action performed inside a run | `prov:Activity` |
| `Agent` | The actor that performed a step | `prov:Agent` |
| `Evidence` | Documentation or another grounding source | `prov:Entity` |
| `Decision` | A reusable choice that may later be superseded | `prov:Entity` |

| Relationship | Direction | Meaning |
|---|---|---|
| `HAS_RUN` | `Task → Run` | The task contains this run. |
| `HAS_STEP` | `Run → Step` | The run contains this step. |
| `PERFORMED` | `Agent → Step` | The agent performed the step. |
| `READ` | `Step → Evidence` | The step consulted this evidence. |
| `PRODUCED` | `Step → Decision` | The step produced this decision. |
| `USED_DECISION` | `Step → Decision` | The step relied on this decision. |
| `BASED_ON` | `Decision → Evidence` | This evidence directly grounds the decision. |
| `SUPERSEDES` | `newer Decision → older Decision` | The newer decision replaces the older one. |

Direction matters. Because `SUPERSEDES` points from newer to older, `ward check` starts at the queried decision and walks **incoming** edges to find its current replacement.

## Core formula 1 — staleness as DAG leaf reachability

Let:

```text
exists(d)        = decision d exists in the store
incoming(d)      = decisions that directly supersede d
path(d → head)   = a SUPERSEDES path from d to a decision with no incoming
                   SUPERSEDES edge
```

Then:

```text
NOT_FOUND(d)  ⇔  ¬exists(d)

CURRENT(d)    ⇔  exists(d) ∧ incoming(d) = ∅

STALE(d)      ⇔  exists(d) ∧ ∃ path(d → head)
                 where incoming(head) = ∅

hops_behind(d) = length(path(d → head))
```

In words: **the current decision is the reachable leaf of the supersession DAG.**

The Cypher implementation uses a named variable-length path:

```cypher
MATCH path = (d:Decision {id: $decision_id})
             <-[:SUPERSEDES*1..]-
             (current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN
  current.id AS current_decision,
  current.summary AS current_summary,
  current.made_at AS current_made_at,
  length(path) AS hops_behind
```

The zero-in-degree filter,

```cypher
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
```

selects the current head rather than an intermediate decision. This is the same conceptual operation as resolving `HEAD` in a version graph — except the graph contains decisions rather than commits.

An existence query always runs first. Without it, an unknown ID would produce no staleness rows and could be misclassified as `CURRENT`.

## Core formula 2 — provenance with explicit grounding

For every decision used by a step, Ward resolves:

```text
Step ──USED_DECISION──▶ Decision
  ▲                         │
  │ PRODUCED                ├─BASED_ON─▶ Evidence
  │                         ▼
Agent ──PERFORMED──▶ Origin Step ──READ──▶ Evidence
```

Where evidence can come from either path, Ward uses:

```text
evidence(decision) =
    direct BASED_ON evidence
    OR evidence READ by the producing step
    OR none
```

Its grounding classification is therefore:

```text
VERIFIED(decision)    ⇔  evidence(decision) ≠ none

UNVERIFIABLE(decision) ⇔ evidence(decision) = none
```

The trace query uses `OPTIONAL MATCH` and `coalesce()` deliberately. A normal `MATCH` would remove a decision from the report when its producing step or evidence was missing. Ward instead preserves the row and renders the gap as `UNVERIFIABLE`.

## Design commitments

| Commitment | Implementation | Why it matters |
|---|---|---|
| **Append-only history** | Decisions are superseded, never edited or deleted. | The full belief history remains available for forensic analysis. |
| **Deterministic build** | Fixed string IDs and `MERGE` writes; no `uuid4()`. | Rebuilding produces the same seeded graph instead of duplicates. |
| **Fail closed on unknown IDs** | Existence check before staleness traversal. | A typo cannot masquerade as a current decision. |
| **Honest missing provenance** | `OPTIONAL MATCH` plus `coalesce()` in trace queries. | Missing evidence remains visible instead of disappearing. |
| **PROV-DM alignment** | Ward labels and relationships map to W3C PROV-DM concepts. | Provenance uses an established interoperability model, not ad-hoc terminology. |
| **Single-writer sessions** | One writable process; concurrent read-only access. | Matches the realistic failure pattern: stale state inherited between sessions. |
| **Named constraints** | Best-effort uniqueness constraints such as `ward_decision_id`. | Adds schema safety without pretending Relate is schema-first. |

One deliberate modeling choice is that `SUPERSEDES` fuses two PROV-DM ideas:

```text
SUPERSEDES ≈ prov:wasDerivedFrom + prov:wasInvalidatedBy
```

In a decision graph, a newer decision both derives from the context that replaced the older one and invalidates further reliance on it.

## Why a single-file Relate store?

Ward declares Relate mode as **Single file**.

| Criterion | Ward's choice |
|---|---|
| Persistent store | `ward.rl` at the repository root |
| Deployment | Embedded, in-process RelateDB |
| Judge setup | Clone the repository and query the committed store |
| Database server required | No |
| Account required | No |
| Graph inspectable without Ward | Yes — through Relate CLI, Python, or MCP |

This makes persistence literal and reproducible: the exact graph shown in the demo is committed with the project.
~~~

---

## 6. Challenges we ran into

~~~
# Hardening the graph against false confidence

The central engineering challenge was not traversing the graph. It was ensuring that every result was trustworthy.

| Challenge | Failure mode it prevented | Solution | Verified behavior |
|---|---|---|---|
| Unknown decision IDs | A missing ID could silently read as `CURRENT` | Mandatory existence check before traversal | `dec-999` returns `NOT_FOUND` with exit code 2 |
| Selecting the correct traversal | Intermediate decisions could be mistaken for the current head | Named variable-length path plus zero-in-degree filter | `dec-1` resolves to `dec-2` at 1 hop |
| Deep supersession chains | Shortest-path-only logic could miss the true head | Variable-length `SUPERSEDES*1..` traversal | A probe chain `d1 ← d2 ← d3` verified 2-hop resolution |
| Missing provenance | Plain `MATCH` would drop decisions lacking evidence | `OPTIONAL MATCH` with `coalesce()` | `dec-3` remains visible and is marked `UNVERIFIABLE` |
| Rebuild duplication | Running the seed twice could double the graph | Fixed IDs, `MERGE`, and idempotent constraints | Rebuild preserves 15 nodes and 20 relationships |
| Concurrent writers | Simultaneous writable connections could conflict | Sequential-session design with read-only readers | Matches Relate's one-writer store model |

### 1. `NOT_FOUND` needed to be a real state

The first classification problem was subtle: if a decision ID does not exist, the staleness query returns no rows. Treating “no superseding row” as `CURRENT` would be dangerous.

Ward therefore performs an existence check first:

```text
¬exists(d) ⇒ NOT_FOUND(d)
```

For example:

```bash
python -m ward check dec-999
# ERROR: Decision 'dec-999' not found in store.
# exit code: 2
```

The CLI directs the user to `ward check --list`, providing a recovery path instead of a reassuring false positive.

### 2. The correct head is a DAG leaf, not merely the next decision

A one-step lookup would answer “What replaced this?” but not “What is current now?”

Ward searches for a reachable decision with no incoming `SUPERSEDES` edge:

```text
head(d) = the reachable Decision h such that incoming(h) = ∅
```

`length(path)` then gives an exact staleness distance:

```text
hops_behind = length(path(d → head))
```

This keeps the algorithm correct as supersession chains grow.

### 3. Missing evidence had to remain visible

A forensic tool that silently omits ungrounded decisions creates a false sense of completeness.

Ward's trace therefore uses optional provenance paths:

```cypher
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)
OPTIONAL MATCH (origin_step)-[:READ]->(evidence:Evidence)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_evidence:Evidence)

RETURN coalesce(direct_evidence.id, evidence.id) AS evidence_id
```

If both evidence paths are absent, Ward reports the decision and labels its grounding `UNVERIFIABLE`.

### 4. Determinism had to survive rebuilds

Relate is schema-optional, so Ward combines named constraints with deterministic application-level IDs:

- Fixed IDs such as `dec-1`, `ev-2`, and `step-3`
- `MERGE` instead of unconditional `CREATE`
- Named constraints using `IF NOT EXISTS`
- No generated UUIDs

A second build therefore leaves the seeded graph unchanged.

### 5. Single-writer operation was treated as a design constraint

Relate permits one writable process per store. Ward is consequently designed around sequential agent sessions — the realistic setting in which stale decisions are inherited — while read-only connections allow concurrent inspection.
~~~

---

## 7. Accomplishments we're proud of

~~~
# One schema that both prevents and explains failure

| Accomplishment | Evidence |
|---|---|
| **Guard and forensics share one graph schema** | `ward check` and `ward trace` operate on the same nodes and relationships rather than two disconnected tools. |
| **A real 410 → 200 outcome flip** | The flat-file baseline receives HTTP 410; the Ward-guarded run receives HTTP 200 from the same stub API. |
| **Exact staleness distance** | Ward returns not only the current decision, but also `hops_behind`. |
| **Explicit unknown-state handling** | `NOT_FOUND` has a distinct result, stream, and exit code — it cannot be confused with `CURRENT`. |
| **Visible provenance gaps** | `dec-3` is reported as `UNVERIFIABLE` instead of disappearing or being assumed grounded. |
| **Supersession awareness during tracing** | `ward trace step-3` notes that the decision originally used has since been superseded. |
| **Time-travel provenance** | `ward trace step-3 --at 2026-11-20` reports `CURRENT_AT_TIME`; `--at 2026-12-03` reports `STALE_AT_TIME`. This separates agent error from world change. |
| **Machine-readable agent contract** | `ward check dec-1 --json` returns `status`, `current_decision`, `hops_behind`, and `action: redirect`; no prose parsing required. |
| **Batch stale audit** | `ward check --stale` checks every decision in one pass and returns only the stale ones, with their current heads. |
| **Blast radius** | Every check returns `affected_steps`, so the caller sees the work that depended on the decision. |
| **Coverage self-audit** | `check --coverage` reports stale and unverified decisions; `--manifest FILE` audits a session list. |
| **Handoff and citation path** | `trace --handoff` gives the next agent a compact brief; `trace --json` gives a `path` list of graph edges. |
| **CI policy exits** | `--fail-on-stale` and `--fail-on-unverifiable` exit 3, so a pipeline can block stale work or an evidence gap. |
| **MCP resources and prompts** | Read-only `ward://decisions` and `ward://schema`; `check-before-edit` and `handoff-after-step` prompts. |
| **Full provenance view** | `ward viz` renders all 15 nodes, all 20 relationships, and all 8 relationship types as an interactive HTML graph. |
| **MCP agent interface** | `python -m ward.mcp_server` exposes the same two operations as read-only MCP tools, plus resources and prompts; no new dependency and no network listener. |
| **Deterministic, reproducible store** | Fixed IDs and `MERGE` writes preserve the seeded graph across rebuilds. |
| **Zero-database-server inspection** | Judges can clone `ward.rl` and query it with the Relate CLI, Python client, or MCP. |

The strongest result is the pairing:

```text
Before action:   ward check  →  prevent stale work
After failure:   ward trace  →  reconstruct belief and evidence
```

`ward check` and `ward trace` are not two tools bolted together. The relationships that expose staleness are the same relationships that preserve provenance.

The CLI is also designed for skeptical verification:

- Distinct `STALE`, `CURRENT`, and `NOT_FOUND` states
- Distinct exit behavior for unknown entities
- `--verbose` traversal and provenance detail
- `--list` recovery after an invalid decision ID
- Actionable errors for missing, empty, or corrupt stores instead of raw tracebacks

Most importantly, the demo result is reproducible from a fresh clone. The terminal output — not narration — demonstrates the mechanism.
~~~

---

## 8. What we learned

~~~
# Relationships are the feature.

| Lesson | What Ward demonstrated |
|---|---|
| **Facts are not enough** | A decision log can state a fact without expressing that the fact was replaced. |
| **Supersession should be queryable** | Once “replaced by” is an edge, staleness becomes a graph traversal rather than a manual file edit. |
| **Append-only history enables forensics** | Superseding instead of mutating preserves the evidence needed to reconstruct past beliefs. |
| **Time is part of provenance** | `--at` shows whether a decision was current when the step acted. The same evidence can be justified at one date and stale at another. |
| **Missing data should be represented explicitly** | `UNVERIFIABLE` is more useful and honest than silently omitting an ungrounded decision. |
| **Determinism builds trust** | Fixed IDs and idempotent writes let judges rebuild and verify the same graph. |
| **Embedded storage changes reproducibility** | A committed `.rl` file can be cloned, inspected, and queried without hosting or accounts. |

### A flat file stores statements. A graph stores consequences.

The baseline failure did not occur because `decisions.md` was poorly written. It occurred because the file had no native way to say:

```text
dec-2 replaces dec-1
therefore do not rely on dec-1
and any step that used dec-1 needs review
```

Once those consequences are edges, Ward can compute them:

```text
current(dec-1)      = dec-2
hops_behind(dec-1)  = 1
grounded(dec-3)     = false
```

### The same action can be right, then wrong

A trace without time can accidentally blame the agent for a decision that was correct when it acted. Ward's `--at` view makes the distinction explicit:

```text
At 2026-11-20:  dec-1 was current. The agent was justified.
At 2026-12-03:  dec-2 had superseded dec-1. The same action was stale.
```

That is the difference between an agent error and a world change. It is also why the store is append-only: the history is not a log bolted onto the graph; it is the graph.

### Provenance is strongest when it admits uncertainty

Ward's `UNVERIFIABLE` state was initially a missing-evidence case in the seeded data. It became one of the project's most valuable outputs: a system that can identify the limits of its own knowledge is more trustworthy than one that always produces a complete-looking answer.

### Embedded graphs simplify the judge experience

Relate's single-file, in-process model meant Ward could ship the actual demo graph in the repository. No hosted database, seeded remote workspace, signup flow, or external service is required to inspect it.

> **Clone. Install. Query. Verify.**
~~~

---

## 9. What's next for Ward

~~~
# From explicit checks to automatic guardrails

Ward's current scope is deliberately focused: a CLI/library staleness guard and forensic trace over a seeded Relate graph. The next steps extend the same schema into live agent workflows.

| Priority | Next step | Intended outcome |
|---|---|---|
| **1. Guard-in-the-loop policy** | The MCP server is shipped; next, add per-harness policy that automatically blocks or redirects on `STALE`. | Make the check mandatory, not just available. |
| **2. Interactive graph filtering** | The full provenance view now includes Steps, Agents, Evidence, and all relationship types; next, add search and filters for larger graphs. | Keep the view usable as the graph grows. |
| **3. Multi-hop demo scenario** | Seed a three-decision supersession chain. | Demonstrate `hops_behind > 1` and automatic resolution to the current head. |
| **4. Workflow ingestion** | Record decisions, evidence, and supersessions from issue trackers, chat discussions, CI annotations, and agent sessions. | Replace hand-seeded scenarios with continuously captured provenance. |
| **5. Policy-aware actions** | Map Ward states to harness policies. | `CURRENT` proceeds, `STALE` redirects, and `NOT_FOUND` stops for correction. |

The planned policy is intentionally simple:

```text
CURRENT    → proceed
STALE      → redirect to current head
NOT_FOUND  → stop and request a valid decision ID
UNVERIFIABLE → warn and require evidence review
```

Ward does not claim to solve multi-agent coordination in general. Its contribution is narrower and demonstrable: **one append-only Relate graph can both stop an agent from acting on a superseded decision and reconstruct why it acted when prevention was not in place.**

That guard-plus-forensics pairing is the foundation for the next version.
~~~

---

## 10. Built with

~~~
relate-db, python, cypher, graph-database, w3c-prov-dm, neo4j-viz, cli, requests, agent-memory, provenance, multi-agent-systems, event-sourcing
~~~

*12 tags. “relate-db” is included.*

---

## 11. Relate mode questions

### Which Relate mode does your project use?

~~~
Single file
~~~

### Path to the persistent store in your repository

~~~
ward.rl
~~~

### Why did you choose this mode?

~~~
Single file, so judges can clone the repository, open ward.rl with the Relate CLI, Python client or MCP, and run both Ward operations with zero setup — no signup, no database server, and no hosted workspace.

It makes “persist your graph” literal and inspectable: the exact graph used in the demo is committed to the repository. This mode also fits Relate's embedded, in-process design, while avoiding the main limitation of in-memory mode: the graph would disappear when the process exits.
~~~

---

## 12. Try it out / How to run

~~~
git clone https://github.com/bhuwanb23/ward.git
cd ward

python -m pip install -r requirements.txt

# One-command 410 -> 200 demo (starts and stops the local stub)
python demo/run_all.py

# Pre-action guard
python -m ward check dec-1
# STALE dec-1 → dec-2 (1 hop behind)

python -m ward check dec-1 --json
# {"status": "STALE", ..., "action": "redirect"}

python -m ward check dec-2
# CURRENT dec-2

python -m ward check --stale
# STALE decisions: 1 — dec-1 → dec-2

python -m ward check --coverage
# stale and unverified decisions

python -m ward check --manifest session.txt
# audit a session list

python -m ward trace step-3 --handoff
# compact next-agent brief

# Forensic trace
python -m ward trace step-3
# Verified provenance, with a superseded-by note

python -m ward trace step-4
# UNVERIFIABLE — no evidence recorded for dec-3

# Time-travel view: was the agent justified when it acted?
python -m ward trace step-3 --at 2026-11-20
# CURRENT_AT_TIME — dec-1 was the head on that date

python -m ward trace step-3 --at 2026-12-03
# STALE_AT_TIME — dec-2 had superseded it on 2026-12-02

# Optional full provenance view
python -m ward viz
# writes ward_graph.html — 15 nodes, 20 relationships

# Inspect the committed Relate store directly
relate --database ward.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label"

# No Relate CLI? Use the Python client that requirements.txt installs
python -c "import relate; c=relate.connect('ward.rl', read_only=True); [print(r['label'], r['n']) for r in c.execute('MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label')]; c.close()"
~~~

---

## 13. AI tools and paid services

~~~
AI coding tools: Codebuff was used for implementation, documentation, and video production.

Runtime AI: none. Ward has no LLM, no model API, and no API key. `ward check` and `ward trace` are deterministic Cypher traversals over the committed `ward.rl` store, so the same input produces the same output.

Paid services: none. The payment API in the demo is a local Python stub; Relate is embedded and runs in-process. No hosted database, cloud account, or paid API is required to run or inspect Ward.

The 90-second video is a produced motion-graphics edit built from real terminal output, not a single-take screen recording. The commands and values shown are reproducible from the repository.
~~~

---

## Submission checklist — do not paste

- [ ] Paste each fenced block into its matching Devpost field.
- [ ] Upload `brag-output/brag.mp4` as the project video. If Devpost requires a hosted URL, upload the same file to YouTube or Vimeo as unlisted and use that link; the GitHub MP4 is the fallback.
- [ ] Set a cover image, such as `brag-output/brag.jpg` or `assets/brand/og-card.png`.
- [ ] Paste the public repository URL: https://github.com/bhuwanb23/ward
- [ ] Confirm the GitHub topics include `relate` and `relate-neo4j-hackathon`.
- [ ] Confirm Relate mode is **Single file** and the store path is **`ward.rl`**.
- [ ] Paste the AI tools / paid services disclosure from section 13.
- [ ] Submit before **December 11, 6:00 PM PST**.
- [ ] Save the Devpost confirmation.

### Accuracy guardrails

- The read-only MCP server is shipped; automatic policy enforcement inside third-party harnesses is future work.
- `--at`, `--json`, `--stale`, `--coverage`, `--manifest`, `--handoff`, `--fail-on-stale`, and `--fail-on-unverifiable` are shipped flags on `check` / `trace`, not new commands.
- `ward viz` is optional and renders the full 15-node, 20-relationship graph.
- Ward demonstrates the mechanism on a seeded scenario; it does not claim to solve all multi-agent coordination problems.
- The seeded demo shows one supersession hop; variable-length traversal was separately probe-verified at two hops.
