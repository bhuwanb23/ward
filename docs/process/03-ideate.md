# 3. Ideate — days 3–4

Scope from Define was locked first; Ideate diverged only on form factor and narrative, not on what the graph does.

## Concept variants

| # | Concept | Form factor | Narrative hook |
|---|---|---|---|
| A | **Tripwire** | Live MCP guard — agent calls `check_stale()` before using a cached decision; blocks/warns inline | "The agent almost shipped v1 against a client that moved to v2 — Tripwire caught it mid-session" |
| B | **Blame Graph** | Passive forensic CLI/web tool run after a bug ships | "Something broke — trace back through every decision and agent that touched it" |
| C | **Handoff Packet** | Generates a scoped context briefing for a fresh session, auto-excluding superseded facts | "New session starts with a clean, current briefing instead of a stale file dump" |
| D | **Tripwire + Blame, one tool** | Both entry points (`check`, `trace`) on the same schema | Guard and forensic trace — exactly the two committed queries as two commands |

## Scoring against the actual rubric (not vibes)

| Concept | Relate/graph essential (30) | Functionality (25) | Usefulness (20) | Docs/repro (15) | Creativity (10) |
|---|---|---|---|---|---|
| A — Tripwire alone | High — live traversal gates a real action | Medium — needs real agent hook, riskier | High | Medium | Medium |
| B — Blame Graph alone | Medium — just a query tool, feels like "storing data" | High — easy, safe to demo | Medium — nice-to-have, not urgent | High | Low — closest to existing memory tools |
| C — Handoff Packet | Medium | High | Medium | High | Medium |
| **D — Combined** | **High — same graph, two distinct live uses** | **Medium-high — more surface, but both pieces are small** | **High — covers prevention and debugging** | **High** | **High — two-sided product is the differentiator** |

## Decision: D → **Ward**

"A ward both guards and is a thing kept in care." It avoids memory-coded naming.

D is not more scope than A: it is A and B sharing one schema and one store — precisely the two queries Define already locked in, so there is no extra build cost, just two thin entry points on the same core. It directly answers Hunger's and ABK's public emphasis (decision paths to outcomes, exceptions made visible) and Lyon's with-graph-vs-without-graph demo structure, without reading as a copy of any single thing we found.

## One-liner

> Ward is a Relate-backed guard for multi-agent coding workflows — it stops an agent from acting on a decision that's been superseded, and when something still goes wrong, it traces exactly what every agent believed and why.

## Fallback

Same schema and queries, but `check`/`trace` are called by a small scripted harness simulating two agent processes instead of live LLM sessions. Still real Relate, still real graph logic.
