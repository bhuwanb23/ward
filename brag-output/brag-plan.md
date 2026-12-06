# Ward — Launch Video Plan

## Angle

A decision can look current in a flat file and be stale in reality. Ward is the
graph that knows the difference — and can prove it.

The video is a mechanism story, not an AI hype reel. It uses the real 410 → 200
demo, the real `ward check` output, and the real `ward trace` output.

## Hook

`decisions.md` shows `status: current`. A red `410 GONE` stamp lands on top of it.
The first two seconds create the contradiction that Ward resolves.

## Highlights

1. **The graph knew.** `(dec-2)-[:SUPERSEDES]->(dec-1)` turns a flat-file lie
   into a relationship the agent can query.
2. **Guard before.** `ward check dec-1` returns `STALE`, names `dec-2`, and says
   “Act on dec-2, not dec-1.” The same agent gets 410 without it and 200 with it.
3. **Forensics after.** `ward trace step-3` reconstructs `dec-1 → agent-a → ev-1`
   and marks it `VERIFIED`; `step-4` is honestly flagged `UNVERIFIABLE`.

## Punchline

**Ward. Act on what’s current.**

Relate-backed staleness guard + forensic trace. One graph, two answers.

## Tone

`polished` with a technical edge: restrained, confident, mechanism-focused.
No narration. No generic SaaS language. The terminal output is the proof.

## Visual Identity

- Background: near-black `#07090C` with a fine blueprint grid and subtle grain.
- Text: `#F2F5F7`; muted `#8996A6`.
- Current / verified: lime `#C6FF63` and mint `#7CFFB2`.
- Stale / failure: coral `#FF5C5C`; warning amber `#FFB86B`.
- Type: Bahnschrift / Segoe UI Display for headlines, Consolas for commands and
  terminal output.
- Motion: line draws, node pops, terminal type-on, hard scene cuts, slow camera
  drift. Every frame should feel composed.

## Storyboard — 20 seconds

| Time | Scene | Content | Sound |
|---|---|---|---|
| 0.0–2.3 | Hook | `decisions.md` says `current`; red `410 GONE` stamps over it; “The file was stale.” | Low swell, impact at 1.1 |
| 2.3–4.5 | Reveal | “The graph knew.” `dec-2 → dec-1` edge draws; `dec-2` current, `dec-1` 1 hop behind | Riser, soft hit |
| 4.5–7.5 | Guard | Terminal: `python -m ward check dec-1` types on; `⚠ STALE`; current summary; “Act on dec-2, not dec-1.” | Typing ticks, STALE hit |
| 7.5–10.3 | Contrast | Split cards: flat file → `410 Gone`; Ward → `200 OK` | Split whoosh, 410 hit, 200 chime |
| 10.3–13.5 | Forensics | `ward trace step-3`: `dec-1`, `agent-a`, `ev-1`, `VERIFIED`; `step-4`: `UNVERIFIABLE` | Trace ticks, low warning pulse |
| 13.5–15.9 | One schema | Schema graph draws; “One schema. Two answers.” | Shimmer, rising pad |
| 15.9–20.0 | Title / CTA | `WARD`; “Act on what’s current.”; operations; `github.com/bhuwanb23/ward` | Final hit, chord tail |

## Deliverables

- `brag.mp4` — 1920×1080, 30fps, 20s, H.264 + AAC
- `brag.jpg` — settled poster frame baked into frame 0
- `share-copy.txt` — postable copy
- `work/` — HTML stage, renderer, audio generator, frames, stems
