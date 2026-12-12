# Gallery research: ten features Ward can use

**Date:** 2026-12-12  
**Scope:** Relate by Neo4j Hackathon gallery, adjacent agent-memory hackathons, and read-only graph tools.  
**Rule:** Ward keeps exactly two core operations: `ward check <decision_id>` and `ward trace <step_id>`. Every addition below is a flag, an output field, an MCP resource, or an MCP prompt. None is a third operation.

## What I read

### Relate hackathon gallery

- [Full gallery](https://relate.devpost.com/project-gallery), pages 1–5 (112 projects).
- [TraceWeaver](https://devpost.com/software/traceweaver-graph-verified-ai-incident-investigator)
- [DuolaWork Decision Graph](https://devpost.com/software/duolawork-decision-graph)
- [Agent Trail](https://devpost.com/software/agent-trail)
- [whygraph](https://devpost.com/software/whygraph)
- Project cards and summaries for Supersede, Precedent, Warm Path, Cascade, Data Impact Graph, Patient Zero, Recall, Witness, Crosswalk, and CodeContext Graph.

### Adjacent galleries

- [FalkorDB Graph Hacks: Context for AI Agents](https://www.wemakedevs.org/hackathons/falkordb/projects/all)
- [Build Agents That Remember](https://42entrepreneurs.com/hackathon/projects)
- [DataHub Agent Hackathon winners](https://datahub.com/blog/meet-the-winners-of-build-with-datahub-the-agent-hackathon)
- Archon MemoryAgent and Echo project summaries.

## Patterns that repeated

1. **A guard is stronger when it returns a path, not a score.** TraceWeaver, Witness, Crosswalk, Patient Zero, and Precedent all show the graph path behind a verdict.
2. **Blast radius is the next question after "is it stale?".** Cascade, Data Impact Graph, DuolaWork, whygraph, and Agent Trail all connect a changed fact to the work that depends on it.
3. **The next agent needs a handoff, not a dump.** Agent Trail ships a compact handoff brief; Thread Compass and Warm Path make the same point.
4. **Uncertainty is a first-class result.** TraceWeaver, Blind Flange, and Ward's own `unverifiable` flag all say what the graph cannot prove.
5. **CI needs a policy exit.** Agent Trail ships `--fail-on-unverified`; projects with graph checks make the check block a merge or a release.
6. **Self-audit builds trust.** Archon audits its own memory; Recall detects contradictions; Agent Trail reports coverage. A guard should audit its own graph too.
7. **MCP is the integration layer.** Many projects expose a small read-only tool set. A few also expose resources and prompts; that is where the agent gets context without a custom shell command.
8. **Typo and ID handling matter.** A guard that silently accepts an invented ID is worse than one that stops. Ward already stops; it can also suggest the intended ID.

## The ten features selected

| # | Feature | Where the idea comes from | Ward implementation |
|---|---|---|---|
| 1 | **Blast radius in `check`** | Cascade, Data Impact Graph, DuolaWork, whygraph, Agent Trail | `affected_steps` and `affected_steps_count` on every check result; human `Used by:` line |
| 2 | **Typo suggestions on `NOT_FOUND`** | Agent Trail's evidence-backed answers and the gallery's emphasis on explicit failure | `suggestions` from close decision IDs; CLI prints `Did you mean:` |
| 3 | **Coverage audit** | Archon self-audit, Agent Trail verification coverage, Recall gap reporting | `ward check --coverage`; stale count plus decisions with no evidence link |
| 4 | **Manifest audit** | Agent Trail handoff brief, Warm Path pre-send check, session-level agent workflows | `ward check --manifest FILE`; text or JSON list of decision IDs |
| 5 | **Fail on stale** | Agent Trail `--fail-on-unverified`; CI guardrails in CodeContext Graph and Data Impact Graph | `--fail-on-stale`; exit code 3 |
| 6 | **Trace handoff** | Agent Trail handoff brief, Thread Compass, Warm Path | `ward trace --handoff`; compact next-agent brief with stale and gap counts |
| 7 | **Citation path in trace JSON** | TraceWeaver, Witness, Crosswalk, Precedent | `path` array of `source`, `type`, `target` edges in trace JSON and MCP |
| 8 | **Fail on unverifiable** | Agent Trail `--fail-on-unverified`; TraceWeaver uncertainty | `--fail-on-unverifiable`; exit code 3 when a trace has an evidence gap |
| 9 | **MCP resources** | MCP-heavy gallery projects; Company Brain and ContextMesh | Read-only `ward://decisions` and `ward://schema` resources |
| 10 | **MCP prompts** | whygraph's startup rule and skill; Thread Compass handoff | `check-before-edit` and `handoff-after-step` prompts |

## What was rejected

- **A third core command for impact.** The blast-radius answer belongs in `check`, where the agent already is. A new command would weaken the locked two-operation story.
- **A hosted UI or React Flow clone.** TraceWeaver and DuolaWork have strong viewers, but Ward's judge path is the committed `.rl` file, the CLI, and MCP. The optional full-graph HTML view is enough.
- **Semantic contradiction detection.** Archon and Recall earn it with embeddings and human review. Ward's graph has no text corpus or trust ladder, and adding one would be a different project.
- **Write-time ingestion.** Supersede and Company Brain handle ingestion. Ward is deliberately read-only; the store is the artifact, not a service.
- **Automatic harness enforcement.** Warm Path and CodeContext Graph can block a send or a PR. Ward exposes the action and the CI exit code; enforcement inside a third-party harness remains future work.

## What the additions preserve

- `SUPERSEDES` still points newer → older.
- IDs are still fixed strings; no `uuid4()`.
- `ward check` and `ward trace` are still the only two operations.
- Every new result is derived from the same 15-node, 20-relationship graph.
- The store is still opened read-only by the CLI and MCP server.
- The `.rl` file is still the only persistence layer.

## Verification target

- All previous tests continue to pass.
- New tests cover each feature, including exit codes 2 and 3.
- A fresh clone runs the full suite, the 410 → 200 demo, `check --stale`, and `trace --handoff`.
- The committed `ward_graph.html` still contains all 15 nodes and 8 relationship types.
