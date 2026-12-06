# Demo storyboard — 90 seconds

Rule: show it running. No slide-only entries. `demo/demo.py` produces the exact terminal outputs below from the committed `neo_db/ward.rl`; record the screen while running it.

## Shot list

| Time | Shot | On-screen action | Narration (one line) |
|---|---|---|---|
| 0:00–0:10 | Cold open | Show the repo and `neo_db/ward.rl` in the file tree. Run `relate -d neo_db/ward.rl --read-only --mode table "MATCH (n) RETURN labels(n)[0], count(*)"`. | "This is Ward. One file, no server — the whole memory graph is right here in the repo." |
| 0:10–0:25 | Seed | `python demo/seed_scenario.py`. Brief view of the graph: two sessions, two decisions, a supersession edge. | "Session A decided to use API v1 because client B only supported v1. A later run superseded that: client B now supports v2." |
| 0:25–0:40 | **Guard catches** | `python -m ward.cli check d1` → `STALE: use v1 → superseded by d2 'use v2'`. Then the agent harness switches to v2. | "Session B starts cold, is about to use v1 — but Ward walks the SUPERSEDES chain and blocks it. It switches to v2 before writing code." |
| 0:40–0:55 | **Baseline fails** | `python demo/baseline/baseline.py` → reads `decisions.md`, ships v1 against a v2-only endpoint → visible runtime error. | "Same scenario with a flat decisions file: no chain to walk, no warning. The v1 call goes out and breaks at runtime." |
| 0:55–1:15 | **Trace** | A decision with no evidence slips through. `python -m ward.cli trace s4` → agent, task, decisions used, evidence read, and `unverifiable_decision_ids`. | "One decision had no evidence. When it broke, Ward traced who believed what and flagged the gap — exceptions visible, not hidden." |
| 1:15–1:30 | Reproduce | Show the two `.cypher` files in `neo_db/queries/`, then the README's Setup and run section. | "Both queries are in the repo. Clone it, run the seed, and see the graph yourself — no signup, no questions." |

## Framing notes

- Mirror Lyon's public structure: **with graph vs. without graph** on the same seeded scenario.
- Lead with the graph as mechanism, not with "AI-powered" language.
- The visible damage in shot 4 must be unmistakable — a runtime error, not just "a stale fact".
- Keep the whole thing ≤ 2 minutes; 90 seconds is the target.
- If recording is shaky, prefer a clean terminal capture with a voiceover over a live camera take.

## Required artifacts checked in the video

- `neo_db/ward.rl` exists and is committed.
- `ward check` and `ward trace` both run against it.
- The baseline visibly loses.
- The README's "Mode: single file / Why this mode" section is visible at the end.
