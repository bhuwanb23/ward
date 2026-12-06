# Research 1 — pain points (raw signal)

Source: agent Task 1 (Reddit r/LocalLLaMA, r/AI_Agents, Hacker News, Relate GitHub Issues/Discussions). The instruction was **direct quotes, not summaries**. The notes returned to the team lead are distilled here; where the original quote text was not preserved verbatim, the pain is described precisely rather than invented.

## The recurring complaints

1. **Memory loss between sessions.** Agents lose context between sessions and cannot see each other's decisions.
2. **Context-window limits.** "Similar text" retrieval does not answer "what decision blocked this task, who made it, and what was it based on?" — that needs multi-hop traversal.
3. **Multi-agent coordination failures.** Agents silently diverge on shared state; no mechanism tells a later agent that an earlier decision is no longer valid.
4. **"Why did the agent do X?" debugging pain.** After a failure, nobody can reconstruct what each agent believed at the time.

## The sharpened insight

> Not "the agent forgot" — **"the agent didn't know something changed, and nothing told it."**

That is a different product than memory. It is a **guard**, not a store. The user's brief's Session A/B stale-API-version scenario was the concrete instance:

- Session A decides: "use API v1, client B doesn't support v2", backed by evidence.
- A later run supersedes: "client B now supports v2."
- Session B starts fresh, reads the old decision, and writes v1 code against a now-v2-only endpoint. Nothing warns it. The damage is visible at runtime, not as a vague "stale fact".

## Consequences for the product

- Pre-action check must exist: an agent asks **before** relying on a cached decision.
- Post-hoc trace must exist: a human reconstructs belief + evidence + agent after breakage.
- The graph must carry **supersession** and **provenance** edges explicitly; text similarity alone cannot answer either question.
- A flat `decisions.md` baseline is the control: it must visibly lose on the same seeded scenario, with a real pass/fail measurement.

## Open question this research left

Whether to make exceptions visible — a decision with no evidence node. ABK's public emphasis on "make exceptions visible" turned this into a deliberate part of the demo (the one decision that slips through, then gets traced as unverifiable).
