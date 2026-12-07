# Devpost Submission Draft — Ward

This is a copy-paste-ready draft for the Devpost form. The repository URL and
the video file URL are already filled in; only the **Manual** items at the
bottom (Devpost upload URL, submission, confirmation) need to be done by hand.
The project itself is implemented in this repository.

---

## Project Name

Ward

## Tagline

Relate-backed staleness guard and forensic trace for multi-agent coding workflows

---

## About the Project

Multi-agent coding workflows fail when agents act on decisions that have been
superseded — a later session updated the approach, but the flat file was never
refreshed, and the next agent calls a deprecated endpoint.

Ward is a two-operation guard built on a Relate property graph. Before acting,
an agent calls `ward check <decision_id>`. Ward queries the supersession chain:
if the decision has been superseded, it returns `STALE` and surfaces the current
decision. If nothing has superseded it, it returns `CURRENT`. If the ID doesn't
exist, it returns `NOT_FOUND`.

After something goes wrong, `ward trace <step_id>` reconstructs the full
derivation chain: which decisions the step relied on, who made those decisions,
and what evidence grounded them. Decisions with no evidence chain are flagged as
unverifiable — Ward reports its own coverage gaps rather than asserting completeness.

This repository includes a seeded scenario demonstrating both operations: a stub
payment API where `/api/v1/charge` returns 410 Gone and `/api/v2/charge` returns
200 OK. The baseline demo (reading `decisions.md`, a flat file) calls v1 and
fails. The Ward demo calls `ward check dec-1`, detects it was superseded by
`dec-2`, redirects to v2, and succeeds.

Ward's schema is a domain-specific projection of W3C PROV-DM onto a Relate
property graph — decisions as entities, steps as activities, supersession as
fused derivation and invalidation. The guard and the forensics share one schema.

---

## How We Built It

Ward is built with:

- `relate-db==1.5.0` as the graph store (single-file `ward.rl`, Cypher queries
  through Relate's Python API)
- Python 3.10+ for all logic (`schema.py`, `seed.py`, `check.py`, `trace.py`,
  `cli.py`)
- Python's stdlib `http.server` for the payment API stub
- `requests` for demo script HTTP calls
- `neo4j-viz==1.14.0` for the optional `ward viz` HTML view

The schema was designed against W3C PROV-DM — Ward's Decision and Evidence nodes
map to `prov:Entity`, Steps to `prov:Activity`, Agents to `prov:Agent`. The
`SUPERSEDES` relationship fuses `prov:wasDerivedFrom` and
`prov:wasInvalidatedBy` into a single edge.

The staleness check uses DAG leaf reachability: variable-length reverse
traversal of `SUPERSEDES` edges, filtered by zero in-degree (the
`WHERE NOT` clause). This is equivalent to Git's HEAD resolution on a branch.

The store is append-only — decisions are superseded, never deleted or mutated.
This follows the event-sourcing pattern applied to a property graph. The graph
is deterministic: fixed string IDs, `MERGE` writes, and no `uuid4()` in the
store build, so rebuilding it does not duplicate nodes or edges.

---

## Challenges We Ran Into

1. **`NOT_FOUND` vs silent `CURRENT`:** Without an existence check, a missing
   decision ID returns no rows from the staleness query and can fall through to
   `CURRENT`. We made the existence check mandatory before every staleness
   query. `ward check dec-999` now returns `NOT_FOUND` on stderr with exit code
   2 instead of printing `CURRENT dec-999`.

2. **Idempotent schema creation:** Relate is schema-optional, and constraints
   need to survive repeated builds. We use named constraints with
   `IF NOT EXISTS`, check `SHOW CONSTRAINTS` first, and wrap each creation in a
   try/except. Named constraints also give the schema a stable, inspectable
   identity; the unnamed form parses in this Relate build but has no stable
   name to check.

3. **Query composition risk:** We evaluated `shortestPath()` combined with
   `EXISTS{}` but could not confirm that combination in Relate without testing
   it. We locked on the named-path approach
   (`MATCH path = ..., length(path) AS hops_behind`), which is confirmed
   working and gives us `hops_behind` cleanly.

4. **Long output without losing provenance:** `ward trace` needs to show the
   evidence chain even when a producing step or evidence is missing. We used
   `OPTIONAL MATCH` plus `coalesce()` so a missing path keeps the decision row
   instead of dropping it, and the CLI renders missing values as `—`.

---

## Accomplishments We're Proud Of

The guard and the forensics share one schema. `ward check` and `ward trace` are
two Cypher-backed operations on the same property graph — not two tools bolted together.
The schema that makes staleness detection possible is the same schema that makes
provenance reconstruction possible.

Unverifiable decision detection: `dec-3` has no evidence. Ward reports this
honestly. Most provenance tools only show what they know. Ward shows what it
doesn't know too.

The W3C PROV-DM alignment was not post-hoc labeling. The schema was designed
with PROV-DM mappings from the start — `SUPERSEDES` fuses `wasDerivedFrom` and
`wasInvalidatedBy` because that is what supersession means in a decision DAG.

The CLI is hardened for judges: `STALE`, `CURRENT`, and `NOT_FOUND` have
distinct exit codes and stream behavior; `--verbose` exposes the traversal and
provenance detail; missing, empty, and corrupt stores produce a recovery path
instead of a traceback.

---

## What We Learned

Relate's DB-API 2.0 interface (sqlite3-style) makes it easy to integrate into
existing Python tooling without learning a new paradigm. The single-file store
(`ward.rl`) commits cleanly to git, which matters for reproducibility.

Append-only property graphs are a natural fit for decision provenance. The event
sourcing pattern — never mutate, only append — means forensic trace is always
possible at any point in the history. This would not be true of a mutable store.

Deterministic IDs and `MERGE` are not cosmetic. A second `build_store.py` run
must produce the same 15 nodes and 20 relationships, or a judge's second run
would silently corrupt the demo. Verifying idempotency early prevented a
painful debugging session later.

---

## What's Next for Ward

- Longer supersession chains (`dec-1 → dec-2 → dec-3 → ...`) are handled by the
  variable-length traversal already in place. `hops_behind` scales automatically.
- MCP wiring: Relate's read-only MCP server
  (`relate serve --mcp stdio --database ward.rl --read-only`) could expose the
  graph to an agent host; a next step is a thin guard that runs `ward check`
  before tool calls. This is future work, not shipped.
- The shipped optional `ward viz` currently renders Decision nodes and
  `SUPERSEDES` edges. A next step is extending that view to Steps, Evidence,
  Agents, and `USED_DECISION` edges for a full provenance graph.

---

## Built With

`relate-db`, `python`, `cypher`, `w3c-prov-dm`, `neo4j-viz`

---

## Submission Checklist

- [x] Project name: Ward
- [x] Tagline: under 100 characters, includes "Relate"
- [x] About section: PROV-DM sentence present
- [x] About section: 410 and 200 both mentioned
- [x] About section: "demonstrates" not "solves"
- [x] How we built it: `relate-db==1.5.0` named explicitly
- [x] Challenges: `NOT_FOUND` fix mentioned
- [x] Challenges: idempotent constraints mentioned
- [x] What's next: MCP mentioned as future only
- [x] Built with: `relate-db` tag present
- [x] GitHub repo link: public and correct — https://github.com/bhuwanb23/ward
- [x] GitHub repo: tagged with `relate` topic (verified via GitHub API)
- [x] GitHub repo: tagged with `relate-neo4j-hackathon` topic (verified via GitHub API)
- [x] Demo video: 90.0s, 1920×1080, H.264/AAC, playable in README — https://raw.githubusercontent.com/bhuwanb23/ward/main/brag-output/brag.mp4
- [x] Project started after Nov 11, 2026 (repo created 2026-12-06, confirmed by git history)
- [ ] **Manual:** upload the video to Devpost and paste the Devpost video URL here
- [ ] **Manual:** submit on Devpost by Dec 10 (one day early — buffer for Devpost issues)
- [ ] **Manual:** confirm the submission confirmation email and that the repo stays public through winner announcement
