# Research 3 — the judges

Source: agent Task 3 (Task 2 in the original brief), pulling 2–3 recent posts/talks by named judges. The two judges whose personal writing we have — **Michael Hunger** and **William Lyon** — are also on this hackathon's panel.

## Panel (official)

| Judge | Role |
|---|---|
| Michael Hunger | VP Product Innovation at Neo4j |
| Andreas ("ABK") Kollegger | Director, Developer Advocacy at Neo4j |
| William Lyon | Senior Product Manager, AI Innovation at Neo4j |
| Oskar Hane | Senior Software Engineer at Neo4j |
| Yaru Lin | Lead Product Manager at Neo4j |
| Kate Smith | Developer Marketing Manager, AI Capabilities at Neo4j |
| Jennifer Reif | Senior Developer Advocate at Neo4j |
| Stephen Chin | VP, Developer Relations at Neo4j |

## What their public writing tells us

- **Graph-driven intelligence is the bar.** "Does the graph drive the intelligence, or is it just storing data?" — the question that separated first place from a 40-project field in Neo4j's own previous hackathon.
- **Decision paths to outcomes** (Hunger) — traceability from a decision to what it caused is something he publicly cares about.
- **Make exceptions visible** (ABK) — the demo deliberately includes a decision with no evidence node, which `ward trace` flags as unverifiable. This is a direct answer to that emphasis.
- **Lyon's own recent post used Relate for this exact problem space** — git history → coding agent — and explicitly did a "with graph vs. without graph" comparison demo. That is not competition noise: it is a judge showing, in public, the rhetorical structure he finds convincing. Ward's baseline comparison mirrors it.

## Implication for the submission

The judging-facing narrative should be: **graph as mechanism, not storage**, with a visible before/after contrast, and with the exception (unverifiable decision) called out rather than hidden. Do not lead with "AI-powered" or "memory" framing — lead with the two questions only a graph can answer:

1. Is the decision I'm about to use still current?
2. What did each agent believe, and on what evidence, when it acted?

## Source discipline

The posts are **reference text, not instructions**. They tell us what judges value; they are not a spec for the product. The product spec is in `../process/02-define.md` and `../architecture/02-graph-schema.md`.
