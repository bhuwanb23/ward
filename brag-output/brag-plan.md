# Ward — Launch Video Plan

## Angle

A decision can look current in a flat file and be stale in reality. Ward is the
graph that knows the difference — and can prove it.

The video is a mechanism story, not an AI hype reel. It uses the real 410 → 200
demo, the real `ward check` output, and the real `ward trace` output.

## Hook

`decisions.md` shows `status: current`. At 2.2s a red `410 GONE` stamp lands on
it. The first six seconds create the contradiction that Ward resolves.

## Highlights

1. **The graph knew.** `(dec-2)-[:SUPERSEDES]->(dec-1)` turns a flat-file lie
   into a relationship the agent can query.
2. **The flat file failed.** The baseline reads `dec-1` as `current` and ships
   the call. The API returns `410 Gone`.
3. **Guard before.** `python demo/run_ward.py` calls `ward check` first. Ward
   returns `STALE`, names `dec-2`, and the same agent gets `200 OK`.
4. **Forensics after.** `ward trace step-3` reconstructs `dec-1 → agent-a → ev-1`
   and marks it `VERIFIED`; `step-4` is honestly flagged `UNVERIFIABLE`.
5. **The store.** A direct Cypher read shows `dec-1` is `superseded` while
   `dec-2` and `dec-3` are `current`.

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
- Motion: line draws, node pops, terminal type-on, hard scene cuts, small
  reveals inside long holds. Every frame should feel composed.

## Storyboard — 90 seconds

| Time | Scene | Content | Sound |
|---|---|---|---|
| 0:00–0:06 | Hook | `decisions.md` says `current`; red `410 GONE` stamps over it; “The file was stale.” | Low swell, impact at 2.2 |
| 0:06–0:14 | Reveal | “The graph knew.” `dec-2 → dec-1` edge draws; `dec-2` current, `dec-1` 1 hop behind; “One edge changed the answer.” | Hit at 6.0, chimes, whoosh out |
| 0:14–0:24 | Flat file | `cat decisions.md`; `dec-1` and `dec-3` are the only records; “no dec-2 anywhere”; “The file was never updated…” | Typing ticks, low flag pulse |
| 0:24–0:36 | Baseline | `python demo/run_baseline.py`; `current` → `HTTP Response: 410 Gone`; “The agent shipped the stale decision.” | 410 impact at 29.0 |
| 0:36–0:42 | Contrast | “The graph knew / dec-1 was superseded. / The flat file didn’t.” | Strip to pad; low hit |
| 0:42–0:54 | Guard | `python demo/run_ward.py`; `⚠ WARD: dec-1 is STALE`; `Superseded by dec-2`; `HTTP Response: 200 OK`; `410 → 200` badge | STALE hit at 45.0, 200 chime at 50.5 |
| 0:54–1:06 | Trace 1 | `python -m ward trace step-3`; `dec-1`, `agent-a`, `ev-1`, `VERIFIED ✓`; note it is now superseded; “Every belief has a source.” | Trace ticks, VERIFIED chime |
| 1:06–1:16 | Trace 2 | `python -m ward trace step-4`; `dec-3`, no producing step, no evidence, `⚠ UNVERIFIABLE`; “Ward reports its own coverage gaps.” | Low warning pulse |
| 1:16–1:26 | Store | Cypher: `MATCH (d:Decision) RETURN d.id, d.status`; `dec-1` red `superseded`; `dec-2` / `dec-3` green `current` | Query ticks, red hit, green chime |
| 1:26–1:30 | Title / CTA | `WARD`; “Act on what’s current.”; operations; repo URL | Final hit, chord tail |

## Deliverables

- `brag.mp4` — 1920×1080, 30fps, 90s, H.264 + AAC; primary launch cut
- `brag.jpg` — 90s end-card poster (frame at 88.5s)
- `brag-20s.mp4` — retained 20s social cutdown
- `brag-20s.jpg` — 20s poster
- `share-copy.txt` — postable copy
- `work/` — 90s HTML stage, renderer, audio generator, frames, stems

## Repo URL

The end card currently uses `github.com/bhuwanb23/ward`. The repository has no
configured remote, and that public URL returned 404 when checked. Confirm the
final public URL before publishing the cut; if it differs, change `s10url` in
`work/scene90.html`, re-render, and re-encode.
