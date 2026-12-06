# 1. Empathize — days 1–2

Goal: find who actually hurts from disconnected context today, and how they currently cope. This stage produced the raw signal that later killed the obvious ideas.

## Research tasks dispatched to agents

| Task | Assignment | What was asked |
|---|---|---|
| 1 — Mine the pain, not the hype | Agents | Search r/LocalLLaMA, r/AI_Agents, Hacker News threads, and Relate GitHub Issues/Discussions for recurring complaints about: memory loss between sessions, context-window limits, multi-agent coordination failures, "why did the agent do X" debugging pain. Bring back **direct quotes**, not summaries. |
| 2 — Study the competition | Agents | Pull the last 2–3 winning/finalist projects from similar Neo4j/Devpost database hackathons. What did winners actually build? What got low scores in post-mortems/comments? |
| 3 — Study the judges | Agents | Pull 2–3 recent posts or talks by Michael Hunger, ABK, William Lyon (GraphAcademy, Neo4j blog, NODES) to learn what they personally get excited about. |
| 4 — Try it broken | Agent | Install Relate, then attempt 2–3 naive things: a bad schema, a big query, a multi-agent write collision. Report where it breaks or surprises. First-hand friction is gold. |

Desk research (competitor landscape and judge backgrounds) was owned by the team lead while agents ran Tasks 1 and 4.

## What came back — the decisive signals

### Signal A: the pain is silent staleness at a handoff

The specific failure is **not** "the agent forgot". It is: **the agent didn't know something changed, and nothing told it.** Agents work from a cached decision, a newer run supersedes it, and the next session has no way to detect the change. By the time something breaks, nobody can reconstruct what each agent believed at the time.

This points past generic memory toward a **guard**, not a store. A flight recorder with a circuit breaker.

### Signal B: the rubric's real question

From Neo4j's own write-up of their previous hackathon (same judging culture, often the same people):

> "Graph Matters: does the graph drive the intelligence, or is it just storing data?"

That question separated 1st place from the rest of a 40-project field.

| Place | Project | Why it won |
|---|---|---|
| 🥇 | ConspiracyGraph | Modeled how claims propagate through narrative frames/entities — the graph traversal *is* the insight |
| 🥈 | RegulatoryRisk GraphAgent | One query → 3-hop contagion path → billions in exposure surfaced instantly |
| 🥉 | Korca Triage Agent | Routed tickets using skill/workload/history graph — 72% → 93.4% accuracy |

Pattern: winners picked domains where **relationships are the mechanism of the problem** (contagion, propagation, routing), not domains where a graph was bolted onto something that didn't need one.

### Signal C: generic agent memory is saturated

Found already building "give your coding agent persistent graph memory" on Neo4j, right now: **Synapse, Agent Cairn, RewindAI, CodeMeridian, CodeGraphContext**, and **Blitzy** (reported $1.4B valuation). Neo4j has an official product page called "Agent memory". Hermes-on-Relate already does temporal facts + supersession + provenance.

Implication: "Loom" (the first idea) would have looked like a copy of the sponsor's own marketing and would have been the sixth entrant in that category that month.

### Signal D: the sponsor's own demo defines the "obvious" ideas

Neo4j's launch blog post showed an agent using Relate for dependency auditing — "Instead of one big database, the agent gives each dependency its own throwaway Relate instance" to audit transitive security advisories and unmaintained packages using deps.dev. That kills the "Fault Lines" dependency-risk concept: it would look like the sponsor's marketing video.

## Empathize output

- **Persona**: a developer running multi-session or multi-agent coding workflows (the judges are this person).
- **Pain**: silent divergence on stale shared state; no pre-action check; no post-hoc reconstruction.
- **Current coping**: flat notes/files (`decisions.md`), conversation scrollback, guesswork.
- **Wedge**: a guard that checks supersession before action, plus a forensic trace afterwards — mechanically graph-shaped, not a memory dump.

Full detail in `../research/01-pain-points.md`, `../research/02-competition-and-gallery.md`, and `../research/03-judges.md`.
