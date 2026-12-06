# Demo storyboard — 90 seconds, real damage

Canonical design: `../process/06-locked-spec.md`. The demo must show an **actual HTTP failure in an actual terminal**, not a narrated "wrong decision". Stub server contract is in `../ops/04-prototype-handoff.md`.

## Scenario, fully specified

1. `ev-1`: "Client B integration docs, v1.2, fetched 2026-11-01" → `dec-1`: "Use `/api/v1/charge` endpoint — client B has no v2 support".
2. `ev-2`: "Client B changelog, v2.0, fetched 2026-11-15 — v2 charge endpoint now live, v1 deprecated, returns 410 after 2026-12-01" → superseding `dec-2`.
3. Session B (post Dec 1, in-fiction) writes a function calling `/api/v1/charge`.
   - **Baseline run:** execute against the stub → **HTTP 410 Gone** → real stack trace on camera.
   - **Ward run:** `ward check dec-1` first → STALE, current `dec-2` surfaced with the v2 endpoint and changelog evidence → call `/api/v2/charge` → **200**.
4. `dec-3` deliberately has no evidence; `ward trace step-4` flags it unverifiable.

## Shot list

| Time | Shot | On-screen action | Narration |
|---|---|---|---|
| 0:00–0:10 | Cold open | Show the repo, the committed `.rl` file, and `MATCH (n) RETURN labels(n)[0], count(*)` against it | "One file, no server — the whole memory graph is in the repo." |
| 0:10–0:25 | Seed / history | Show `dec-1` backed by `ev-1`, then `dec-2` superseding it with `ev-2` | "Session A picked v1. Two weeks later the client shipped v2 and superseded that decision." |
| 0:25–0:45 | **Baseline fails** | `python demo/run_baseline.py` — agent consults `decisions.md`, finds the v1 entry, calls `/api/v1/charge`, gets **410 Gone** with a real error/stack trace | "This is how it works today: a flat decisions file, no structural link to the update. It ships the stale call and the endpoint is gone." |
| 0:45–1:10 | **Ward catches** | `python demo/run_ward.py` — `ward check dec-1` returns STALE/current `dec-2`, agent calls `/api/v2/charge`, gets **200** | "Same session, same starting state. Ward walks the supersession chain first and hands it the current truth before the call is made." |
| 1:10–1:25 | **Trace the gap** | `python -m ward trace step-4` → `dec-3` with null evidence, `verifiable: false` | "One decision had no evidence. When it broke, Ward traced it back and flagged the gap instead of hiding it." |
| 1:25–1:30 | Reproduce | Show the two locked Cypher queries and the README Setup section | "Both queries are in the repo. Clone it, run the seed, see the graph — no signup, no questions." |

## Framing notes

- Mirror Lyon's public **with-graph vs without-graph** structure — this is the rhetorical shape judges have publicly responded to.
- Lead with the graph as mechanism, not "AI-powered" language.
- The baseline must feel like a **fair fight**: show `decisions.md` being read, not absent.
- The damage must be **visceral**: a real 410, a real stack trace, not a red "wrong" label.
- ≤ 2 minutes total; 90 seconds target.
- Differentiate in one breath near the top — use the locked line from `research/06-competitive-scan-v2.md`.

## Required artifacts visible in the video

- Committed `.rl` file; both queries shown.
- Baseline 410 and Ward 200 in the same terminal session.
- `ward trace` flagging `dec-3` as unverifiable.
- README "Mode: single file / Why this mode" section.
