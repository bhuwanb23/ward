# Research 2 — competition, past winners, and the live gallery

## Past Neo4j hackathon winners (same judging culture)

Source: Neo4j's own write-up of their previous hackathon. The key sentence:

> "Graph Matters: does the graph drive the intelligence, or is it just storing data?"

| Place | Project | Why it won |
|---|---|---|
| 🥇 | ConspiracyGraph | Modeled how claims propagate through narrative frames/entities — the graph traversal is the insight |
| 🥈 | RegulatoryRisk GraphAgent | One query → 3-hop contagion path → billions in exposure surfaced instantly |
| 🥉 | Korca Triage Agent | Routed tickets using skill/workload/history graph — 72% → 93.4% accuracy |

**Pattern:** every winner picked a domain where relationships are the actual mechanism of the problem (contagion, propagation, routing), not a domain where a graph was bolted onto something that didn't need one. Creativity alone is only 10 points; a solid obvious project beats a clever broken one.

## Saturated ecosystem ideas (killed)

Found already building "persistent graph memory for coding agents": **Synapse, Agent Cairn, RewindAI, CodeMeridian, CodeGraphContext**, and **Blitzy** (reported $1.4B valuation). Neo4j has an official product page called "Agent memory". **Hermes-on-Relate** already does temporal facts + supersession + provenance.

→ Killed "Loom". See `../process/decision-log.md`.

## Sponsor's own demos (killed)

Neo4j's launch blog showed an agent giving each dependency its own throwaway Relate instance to audit transitive security advisories and unmaintained packages via deps.dev.

→ Killed "Fault Lines" (dependency-risk graph). Building it would look like copying the sponsor's marketing video.

## Live Devpost gallery scan (Dec 6, 2026)

Field grew from 546 → **1,433 participants**; 48+ projects already submitted. Relevant entries:

| Project | Description (as seen in gallery) | Implications |
|---|---|---|
| Embedded Relate persistent graph memory, MCP server & PR diff guardrail for AI coding agents | Exactly the old "Loom" idea | Loom is taken; do not build it |
| Warm Path | "Shared graph memory for teams of AI outreach agents: before any agent sends a message, it asks one Relate graph and gets send, hold or block, with the reason." | Outreach coordination, not staleness detection. Different domain and mechanism |
| AFTERMATH | "Uses Relate-powered graph reasoning and AI agents to simulate cascading infrastructure failures and discover the best response before it's too late." | Killed "Circuit" — head-to-head with an already-submitted entry |
| Xiaoyuan Memory Graph | "An auditable memory graph for a local 14B agent" | Passive audit log, no guard |
| Witness | "A shared record for a team of AI agents. Agents ask questions. Probes measure, and Cypher rules decide." | Measurement/quality, not staleness |
| Fraud ring detection | Finds rings in insurance claims: shared bank accounts, role-swapping, same witness, similar stories | Contagion pattern still winning — but domain is taken |
| Deadline Trace | "Follow a deadline to the exact lines that support it. A 3D evidence graph and review timeline..." | Evidence-graph idea taken |
| Recall Drill | Bakery recall traceability | Supply-chain traceability pattern taken |

**Conclusion:** nobody has built a **staleness guard with a supersession chain plus two-sided forensic trace**. Ward's core mechanic `(:Decision)-[:SUPERSEDES]->(:Decision)` with a live pre-action check is structurally unique in the gallery.
