# 2. Define — day 3

## POV statement (final)

> A developer running a multi-session or multi-agent coding workflow needs a way to know, **before an agent acts**, whether anything it's relying on has since been superseded — because today nothing checks, agents silently diverge on stale shared state, and by the time something breaks, nobody can reconstruct what each agent believed at the time.

This reframes the project from "another memory layer" to a **live guard + forensic trace** — closer to a flight recorder with a circuit breaker than to a database. That is the wedge that differentiates from Hermes/Synapse/Cairn/CodeMeridian, and it is mechanically something only a graph does well (supersession chains + provenance traversal), hitting the 30-point Relate criterion directly rather than by narrative.

## Locked scope (non-negotiable)

- **Exactly two Cypher operations**:
  1. pre-action staleness check (`ward check`)
  2. post-hoc provenance trace (`ward trace`)
- **One seeded scenario** that fails without the graph and succeeds with it, on video.
- **A `decisions.md` baseline** shown losing on the same scenario, with a real measurement (tokens or plain pass/fail) — not a vibe.
- **Single-file persisted Relate store**, committed to the repo.
- Name parking: "DecisionTrail" rejected as generic-memory-coded; better directions are "Stale", "Handoff", "Tripwire". Final name chosen in Ideate: **Ward**.

## Success criteria for this stage

- [x] One sentence a judge can repeat back after 20 seconds of demo
- [x] A concrete "fails without, catches with" moment showing visible damage (wrong code shipped against a v2-only endpoint → runtime error)
- [x] Two named Cypher queries committed, no more, no fewer
- [x] A baseline comparison with a real measurement

## Open decision closed

**Scripted vs. live MCP:** the call is **hybrid**. The real system is wired into actual coding-agent sessions via the installed Relate MCP skill (this is what earns Relate points — judges can run it themselves). The demo video uses a seeded, deterministic scenario on top of that *same real system*, so the 90-second recording is reliable and doesn't depend on an LLM improvising correctly on the first take. Same engine, controlled inputs for the recording.

Fallback if live MCP wiring consumes too much time: the same schema and queries called by a small scripted harness simulating two agent processes. Still real Relate, still real graph logic — only "Functionality" polish drops.

## Success sentence for the demo

> "Ward stops an agent from acting on a decision that's been superseded — and if something still breaks, it shows you exactly what every agent believed and why."
