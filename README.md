<div align="center">

<img src="assets/brand/ward-logo-primary.png" alt="Ward" width="640">

**A Relate-backed staleness guard and time-travel forensic trace for multi-agent coding workflows**

`relate-db 1.5.0` &nbsp;·&nbsp; `W3C PROV-DM` &nbsp;·&nbsp; `Python 3.10+` &nbsp;·&nbsp; `MIT`

</div>

<br>

## The demo — 90 seconds

<video src="brag-output/brag.mp4" poster="brag-output/brag.jpg" controls playsinline width="100%">
  <source src="https://raw.githubusercontent.com/bhuwanb23/ward/main/brag-output/brag.mp4" type="video/mp4">
</video>

[**Download / open the video directly**](brag-output/brag.mp4) · [launch-video shot list and dry-run checklist](demo/video_script.md)

The cut is 90.0 seconds at 1920×1080: a produced motion-graphics edit built from the real terminal output, not a staged screen recording. `decisions.md` claims `dec-1` is current, the baseline call returns **410 Gone**, `ward check` catches the supersession and the guarded run returns **200 OK**, `ward trace step-3` reconstructs `dec-1 → agent-a → ev-1` as verified, `ward trace step-4` is honestly flagged **unverifiable**, and a direct Cypher query shows `dec-1` is `superseded` in the store. No narration — the output is the proof. A 20-second social cutdown is also in [`brag-output/brag-20s.mp4`](brag-output/brag-20s.mp4).

> **The graph knew. The flat file didn't.**

## Judge it in 60 seconds

No database server, no account, no API key, and no build step. The persistent store is committed.

```bash
git clone https://github.com/bhuwanb23/ward.git && cd ward
python -m pip install -r requirements.txt
python -m ward check dec-1          # STALE → dec-2 (1 hop behind)
python -m ward check --stale        # audit every decision at once
python -m ward check --coverage     # stale and unverified decisions
python -m ward trace step-4         # UNVERIFIABLE — no evidence recorded
python -m ward trace step-3 --handoff  # next-agent brief
python -m ward trace step-3 --at 2026-11-20   # CURRENT_AT_TIME — justified then
python -m ward dashboard --open       # read-only dashboard at http://127.0.0.1:8500/
python -m ward trace step-3 --report trace-step-3.html  # shareable HTML report
python demo/scale_probe.py            # 500-decision chain resolves to the head
```

Inspect the graph directly with Relate:

```bash
relate --database ward.rl --read-only --mode table \
  "MATCH (d:Decision) RETURN d.id AS id, d.status AS status ORDER BY id"
```

`pip install -r requirements.txt` installs the Python client, not the `relate` CLI. If the CLI is not on your PATH, use the client:

```bash
python -c "import relate; c=relate.connect('ward.rl', read_only=True); [print(r['id'], r['status']) for r in c.execute('MATCH (d:Decision) RETURN d.id AS id, d.status AS status ORDER BY id')]; c.close()"
```

That is the core. The **410 → 200** demo is one command: `python demo/run_all.py`. It starts the local payment stub, runs the flat-file baseline (410), then the Ward-guarded run (200), and stops the stub. The stub is the only optional process; Relate itself never needs a server.

Ward is a two-operation graph guard. Before an agent acts on a shared decision, `ward check` walks the supersession chain and tells it whether that decision is still current. After something breaks, `ward trace` walks backward through the graph and reconstructs what every agent believed, on what evidence, and which beliefs were never grounded at all. Same graph, same schema, same engine — guard before, forensics after.

---

## The problem

A coding agent reads a shared decision log and finds: **"Use `/api/v1/charge` — stable as of Nov 1."** It writes the payment integration. The call returns **HTTP 410 Gone**.

What happened: a later session discovered the endpoint was deprecated, recorded a new decision ("use `/api/v2/charge`"), and superseded the old one — but nobody updated the flat file. The next agent had no way to know. The failure was not a bug in the code. It was a missing **relationship** in the memory.

<p align="center">
  <img src="assets/diagrams/supersession-chain.png" alt="A superseded decision travels silently between sessions" width="100%">
</p>

| Question a developer asks after the failure | Flat decision log | Ward graph |
|---|:---:|:---:|
| Is `dec-1` still current? | Only if someone edited the file | `SUPERSEDES` edge answers directly |
| What superseded it? | — | traverse to `dec-2` |
| How far behind was the agent? | — | `hops_behind = 1` |
| Who made the decision, and on what evidence? | — | `PERFORMED` + `PRODUCED` + `BASED_ON` |
| Was the decision grounded at all? | — | unverifiable decisions are flagged |

The flat file did not fail because it was badly written. It failed because relationships were never first-class data.

---

## The solution — two operations, one graph

<table>
  <tr>
    <td width="50%" valign="top"><img src="assets/diagrams/check-flow.png" alt="ward check flow" width="100%"></td>
    <td width="50%" valign="top"><img src="assets/diagrams/trace-flow.png" alt="ward trace flow" width="100%"></td>
  </tr>
</table>

**`ward check &lt;decision_id&gt;` — the guard.** Two queries over `ward.rl`: an existence check, then a named-path traversal of `SUPERSEDES` to the current DAG leaf. Three exhaustive states — `STALE` (with the current decision and hop count), `CURRENT`, and `NOT_FOUND`. An agent calls it before acting; if the answer is stale, it redirects to the current decision before the call is made.

```text
$ python -m ward check dec-1
⚠  STALE  dec-1  →  dec-2  (1 hop behind)
Outdated:  Use /api/v1/charge for payment calls
Current:   Use /api/v2/charge — v1 deprecated and returns 410 after Dec 1
Act on dec-2, not dec-1.
```

**`ward trace &lt;step_id&gt;` — the forensics.** A backward derivation-path traversal from the failing step through the decisions it used, the steps that produced them, the agents that performed them, and the evidence behind them. A decision with no evidence is reported as `UNVERIFIABLE`, not silently treated as grounded.

```text
$ python -m ward trace step-4
  [1] Decision   dec-3 — Set request timeout to 30 seconds
      Made by    — (no producing step recorded)
      Evidence   — (none)
      Grounding  ⚠ UNVERIFIABLE — no evidence recorded for this decision
```

### Time-travel trace — was the agent wrong, or did the world change?

A normal trace tells you what an agent believed. A **time-travel trace** tells you whether that belief was justified *when the agent acted*. The same `trace` operation takes an optional `--at YYYY-MM-DD`:

```text
$ python -m ward trace step-3 --at 2026-11-20
      At 2026-11-20  CURRENT_AT_TIME — dec-1 was the head; no newer decision existed yet.

$ python -m ward trace step-3 --at 2026-12-03
      At 2026-12-03  STALE_AT_TIME — superseded by dec-2 on 2026-12-02.
```

This is the difference between **agent error** and **world change**. On Nov 20, `dec-1` was the correct head; the agent was justified. By Dec 3, `dec-2` had superseded it; the same action was stale. Ward also reports `NOT_YET_MADE` when the decision did not exist on the requested date. The append-only graph makes this possible without a second schema or a history table.

<p align="center">
  <img src="assets/diagrams/temporal-trace.png" alt="Time-travel trace: justified at one date, stale at another" width="100%">
</p>

### Batch stale audit

A session may hold many cached decisions. `check --stale` audits all of them in one pass and returns only the ones that need action:

```text
$ python -m ward check --stale
STALE decisions: 1
  dec-1  →  dec-2  (1 hop behind)
```

`--json` returns the same results as a machine-readable list. The command exits 0 when it succeeds; the returned `action` field tells the agent what to do. Add `--fail-on-stale` to make a stale result exit 3 for CI.

### Twelve gallery-inspired additions

I reviewed the [Relate hackathon gallery](https://relate.devpost.com/project-gallery) and adjacent agent-memory hackathons. These projects repeat six useful patterns: show the path, show the blast radius, hand off to the next agent, admit uncertainty, fail in CI, and expose read-only context over MCP. Ward now uses ten of those ideas without adding a third operation.

| # | Feature | Command or field |
|---|---|---|
| 1 | Blast radius | `check` returns `affected_steps`; human output shows `Used by:` |
| 2 | Typo suggestions | `NOT_FOUND` returns `suggestions`; CLI prints `Did you mean:` |
| 3 | Coverage audit | `check --coverage` reports stale and unverified decisions |
| 4 | Manifest audit | `check --manifest FILE` audits a session list |
| 5 | CI stale gate | `--fail-on-stale` exits 3 |
| 6 | Next-agent handoff | `trace --handoff` prints a compact brief |
| 7 | Citation path | `trace --json` returns a `path` edge list |
| 8 | CI evidence gate | `--fail-on-unverifiable` exits 3 |
| 9 | MCP resources | `ward://decisions`, `ward://schema` |
| 10 | MCP prompts | `check-before-edit`, `handoff-after-step` |
| 11 | Dashboard | `python -m ward dashboard` — read-only local UI over the same two operations |
| 12 | HTML report | `trace --report FILE` — one self-contained provenance file |

Sources and rejected ideas are in [`docs/research/09-hackathon-gallery-features.md`](docs/research/09-hackathon-gallery-features.md).

The guard and the forensics are not two tools bolted together. They are two Cypher-backed operations on the same graph. The schema that makes staleness detection possible is the same schema that makes provenance reconstruction possible.

## Agent contract

Both operations have a `--json` mode, so an agent harness does not have to parse prose. `check` includes an explicit `action`: `proceed`, `redirect`, or `stop`.

```bash
$ python -m ward check dec-1 --json
```

```json
{
  "status": "STALE",
  "decision_id": "dec-1",
  "current_decision": "dec-2",
  "hops_behind": 1,
  "action": "redirect",
  "affected_steps": [{"id": "step-3", "name": "write-payment-call"}],
  "affected_steps_count": 1
}
```

`trace --json` returns the step, every decision row, a summary, and a `path` list of `source` / `type` / `target` edges. With `--at`, each row carries the same `temporal` classification shown above. `--handoff` returns a compact next-agent brief; `--json --handoff` returns the same brief as JSON. The human-readable output remains the default; JSON is opt-in.

### Use from an agent (MCP)

Ward also ships a small read-only MCP server. It exposes the same two operations as tools, so a coding agent does not need to shell out or parse text.

```json
{
  "mcpServers": {
    "ward": {
      "command": "python",
      "args": ["-m", "ward.mcp_server"],
      "cwd": "/absolute/path/to/ward"
    }
  }
}
```

If your client does not support `cwd`, set `PYTHONPATH` to the repo and pass an absolute `--store`:

```json
{
  "mcpServers": {
    "ward": {
      "command": "python",
      "args": ["-m", "ward.mcp_server", "--store", "/absolute/path/to/ward/ward.rl"],
      "env": {"PYTHONPATH": "/absolute/path/to/ward"}
    }
  }
}
```

The tools are `ward_check` and `ward_trace`. Both open the store with `read_only=True`. The server also exposes read-only resources `ward://decisions` and `ward://schema`, plus prompts `check-before-edit` and `handoff-after-step`. It uses only the Python standard library; there is no new dependency and no network listener.

---

## Why a graph — and why Relate

<p align="center">
  <img src="assets/diagrams/prov-dm-mapping.png" alt="Ward schema mapped to W3C PROV-DM" width="100%">
</p>

The graph is not an ad-hoc schema. It is a domain-specific projection of [W3C PROV-DM](https://www.w3.org/TR/prov-dm/): `Decision` and `Evidence` are `prov:Entity`, `Step` is `prov:Activity`, `Agent` is `prov:Agent`. `SUPERSEDES` deliberately fuses `prov:wasDerivedFrom` and `prov:wasInvalidatedBy` — in a decision DAG, supersession implies invalidation. The staleness check is **DAG leaf reachability** (the zero-in-degree filter is equivalent to how Git resolves `HEAD` on a branch); the trace is a **backward derivation path** (PROV-DM §3.3.1). The store is append-only — decisions are superseded, never mutated — which is event sourcing applied to a property graph, and what makes the `--at` view possible.

<p align="center">
  <img src="assets/diagrams/graph-schema.png" alt="Ward graph schema" width="100%">
</p>

### How It Uses Relate

- **Mode:** single file — `ward.rl`, committed to this repository.
- **Why this mode:** judges can clone the repo, open the graph with the Relate CLI, Python client or MCP, and run both queries with zero setup — no signup, no database server, no configuration. It makes "persist your graph" literal and inspectable, and it plays to exactly what Relate is: an embedded, in-process engine. In-memory mode would disappear when the process exits; a single file is the clearest artifact both in the repo and in the demo video.
- **What the graph models:** `Task`, `Run`, `Step`, `Agent`, `Evidence` and `Decision` nodes, connected by `HAS_RUN`, `HAS_STEP`, `PERFORMED`, `READ`, `PRODUCED`, `SUPERSEDES`, `BASED_ON`, and `USED_DECISION` relationships. Fifteen nodes and twenty typed relationships form the seeded scenario.

Relate executes Cypher in-process through its Rust engine via PyO3. Python is only the caller: there is no network hop, no daemon, no database to operate.

| Relate capability | How Ward uses it |
|---|---|
| Single-file persistent store | `ward.rl` is committed; clone and query with no provisioning |
| Cypher | `SUPERSEDES` named-path traversal for the guard; backward `USED_DECISION` / `BASED_ON` traversal for the trace |
| Python DB-API 2.0 | `relate.connect(...).execute(...)`; no ORM or query builder |
| Read-only connections | every `check` and `trace` opens the store `read_only=True` |
| Constraints / indexes | five named uniqueness constraints created by `build_store.py` |
| CLI, Python client, MCP | the committed `.rl` is inspectable through all three; `ward.mcp_server` exposes the two operations as read-only MCP tools, plus resources and prompts |

---

## Impact — the argument in one image

<p align="center">
  <img src="assets/diagrams/demo-contrast.png" alt="410 without Ward versus 200 with Ward" width="100%">
</p>

Same stub payment API, same seeded scenario, same agent. The flat `decisions.md` baseline reads a stale entry and calls v1 → **410 Gone**. The Ward-guarded run calls `ward check` first, sees `STALE`, redirects to `dec-2` → **200 OK**. The 410-to-200 flip is the entire submission, and it is reproducible from a fresh clone.

<p align="center">
  <img src="assets/diagrams/impact-metrics.png" alt="Ward by the numbers" width="100%">
</p>

<p align="center">
  <img src="assets/diagrams/rubric-impact.png" alt="Official judging weights and the 55-point core" width="100%">
</p>

**Honest scope.** Ward demonstrates a staleness guard and forensic trace on a seeded scenario; the same Cypher operations generalize to longer supersession chains. It does not claim to solve multi-agent coordination broadly or prevent every stale decision in production. Modest about scope, confident about mechanism.

---

## Architecture

<p align="center">
  <img src="assets/diagrams/system-architecture.png" alt="Ward system architecture" width="100%">
</p>

```
CLI  (ward check / ward trace)
  ↓ Python function calls
Core logic  (check.py · trace.py · cli.py)
  ↓ relate DB-API 2.0 · conn.execute()
Relate store  (ward.rl — single-file, append-only, one writer, read-only copies)
```

<p align="center">
  <img src="assets/diagrams/tech-stack.png" alt="Locked technology stack" width="100%">
</p>

- **Staleness check:** DAG leaf reachability. Traverse reverse `SUPERSEDES` edges, then keep nodes with zero in-degree on that subgraph. `WHERE NOT (current)&lt;-[:SUPERSEDES]-(:Decision)` is the topological filter. O(depth), correct at any chain length.
- **Provenance trace:** backward derivation-path traversal with `OPTIONAL MATCH` and `coalesce()` so a missing evidence path keeps the decision row and surfaces the gap.
- **Time-travel trace:** `--at` filters `SUPERSEDES` edges by `made_at`, then classifies each decision as `CURRENT_AT_TIME`, `STALE_AT_TIME`, or `NOT_YET_MADE`. No history table; the append-only graph is the history.
- **Three states:** `NOT_FOUND` is a first-class result with its own exit code — a missing ID never silently reads as `CURRENT`.
- **Single writer, sequential sessions:** a deliberate design choice. Most real staleness bugs happen between sessions, not as a simultaneous-write race. Relate's `read_only=True` connections still allow concurrent readers.
- **Append-only store:** decisions are superseded, never deleted. Full history remains queryable, which is what makes forensic trace possible at any point in time.
- **Optional full-graph view:** `python -m ward viz` writes `ward_graph.html`, an interactive view of all 15 nodes and 20 relationships. Decisions are red when superseded and green when current; every relationship type is labeled. It is a read-only convenience, not a third core operation.
- **Optional dashboard:** `python -m ward dashboard [--port N] [--open]` serves `dashboard/` from `ward/dashboard_server.py` on `127.0.0.1` (default port 8500). It reuses `ward_check`, `ward_trace`, and `coverage_report` verbatim — read-only, no new operation, no CDN. `trace --report FILE` writes a standalone HTML report via `ward/report.py`.
- **Scale probe:** `python demo/scale_probe.py` builds an in-memory 500-decision chain and shows the oldest decision resolving to the head with `hops_behind=499`.

---

## Quick start

Requires Python 3.10+ and a terminal.

```bash
python -m pip install -r requirements.txt
python build_store.py          # deterministic: 15 nodes, 20 relationships
```

In a second terminal, start the stub payment API:

```bash
python stub/server.py          # http://localhost:8410 — v1 → 410, v2 → 200
```

In the first terminal, the three verification commands:

```bash
python -m ward check dec-1                                   # STALE → dec-2
python -m ward trace step-3                                  # provenance chain
python demo/run_baseline.py && python demo/run_ward.py       # 410 vs 200
```

Or run the whole 410 → 200 sequence with one command: `python demo/run_all.py`
(it starts and stops the local stub for you).

The same two operations, as a local read-only dashboard (stdlib server in
`ward/dashboard_server.py`, frontend in `dashboard/` — bind `127.0.0.1`,
store opened read-only per request):

```bash
python -m ward dashboard              # http://127.0.0.1:8500/
python -m ward dashboard --port 9000 --open
python -m ward trace step-3 --report trace-step-3.html   # standalone HTML report
python demo/scale_probe.py            # 500-hop chain, in-memory probe
```

Direct inspection — no setup, no database server:

```bash
relate --database ward.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label"
```

No `relate` CLI? Use the Python client:

```bash
python -c "import relate; c=relate.connect('ward.rl', read_only=True); [print(r['label'], r['n']) for r in c.execute('MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label')]; c.close()"
```

---

## How Ward differs from similar projects

> Memory Dial lets you toggle which memories an agent sees. Memory PR catches memory loss at a git merge. Agent Trail shows who changed what. **Ward's bet is narrower and sharper: the same graph should both stop an agent from acting on stale information and reconstruct why it failed when something still slips through — a guard and a forensic trace, one schema.**

That pairing is the project. The closest adjacent entry, Supersede, is revision-aware memory; Ward adds an action-time guard, a post-failure derivation trace, and a time-travel view over the same typed relationships. The question it answers — *was the agent wrong, or did the world change after it acted?* — is the one incident reviews actually need.

---

## Repository at a glance

`ward/` — core logic, CLI, read-only MCP server, dashboard server, and HTML report &nbsp;·&nbsp; `dashboard/` — dashboard frontend (HTML/CSS/JS, no CDN) &nbsp;·&nbsp; `stub/` — payment API stub &nbsp;·&nbsp; `demo/` — baseline, guarded run, video script &nbsp;·&nbsp; `neo_db/` — schema and canonical Cypher &nbsp;·&nbsp; `prompts/` — prompts used with Relate &nbsp;·&nbsp; `assets/` — brand and diagram source SVGs with 2× PNGs &nbsp;·&nbsp; `docs/` — research and design trail.

## Where the data lives

`ward.rl` at the repository root — the committed, single-file persistent Relate store. `ward_graph.html` is the optional generated visualization. Neither is gitignored.

## Documentation

[Canonical architecture](docs/architecture/00-canonical-architecture.md) &nbsp;·&nbsp; [Master plan](docs/ops/00-master-plan.md) &nbsp;·&nbsp; [Final idea document](docs/process/07-final-idea-document.md) &nbsp;·&nbsp; [PROV-DM foundations](docs/research/08-prov-and-graph-foundations.md) &nbsp;·&nbsp; [Devpost draft](docs/devpost.md) &nbsp;·&nbsp; [Prompts used with Relate](prompts/prompts_used.md) &nbsp;·&nbsp; [Full docs index](docs/README.md)

## AI assistance

AI coding tools (Codebuff) were used to help implement the code, write the documentation, and produce the launch video. The shipped runtime has **no LLM and no API-key dependency**: `check` and `trace` are deterministic Cypher traversals over `ward.rl`, so the same input produces the same output on every run. The demo's terminal output is real output from these commands.

## License

MIT — see [LICENSE](LICENSE).
