# Ward — Launch Video Shot List

## Shipped cut: 90.0 seconds · 10 scenes · 1920×1080 · 30 fps

The primary submission video is [`brag-output/brag.mp4`](../brag-output/brag.mp4).
It is a **produced motion-graphics edit built from real terminal output**, not a
raw single-take screen recording. There is no narration; the output is the
proof. A 20-second social cutdown is at
[`brag-output/brag-20s.mp4`](../brag-output/brag-20s.mp4).

Source and render pipeline:

- [`brag-output/work/scene90.html`](../brag-output/work/scene90.html) — the
  deterministic 10-scene visual timeline.
- [`brag-output/work/make_audio90.py`](../brag-output/work/make_audio90.py) —
  generates the score.
- [`brag-output/work/render90.mjs`](../brag-output/work/render90.mjs) — renders
  the frames and encodes the MP4 with Playwright + Chrome.
- [`brag-output/work/score90.wav`](../brag-output/work/score90.wav) and
  [`brag-output/work/frames90/`](../brag-output/work/frames90/) — generated
  audio and frames.

The terminal values on screen are the real outputs of `cat decisions.md`,
`python demo/run_baseline.py`, `python demo/run_ward.py`,
`python -m ward trace step-3`, `python -m ward trace step-4`, and a direct
Relate Cypher query. Re-run them with the commands below to check the footage.

---

## Storyboard

| Time | Scene | What the viewer sees | Beat |
|---|---|---|---|
| 0:00–0:06 | Hook | `decisions.md` shows `status: current`; a red **410 GONE** stamp lands over it. | “The file was stale.” |
| 0:06–0:14 | Reveal | The edge `(dec-2)-[:SUPERSEDES]->(dec-1)` draws; `dec-2` becomes current, `dec-1` is one hop behind. | “The graph knew. One edge changed the answer.” |
| 0:14–0:24 | Flat file | `cat decisions.md`; only `dec-1` and `dec-3` are present. | “No dec-2 anywhere. The file was never updated.” |
| 0:24–0:36 | Baseline | `python demo/run_baseline.py`; the agent follows the flat file and gets **HTTP 410 Gone**. | “The agent shipped the stale decision.” |
| 0:36–0:42 | Contrast | Text card: “The graph knew / dec-1 was superseded. / The flat file didn’t.” | The pivot. |
| 0:42–0:54 | Guard | `python demo/run_ward.py`; `ward check` returns **STALE** → `dec-2`; the same agent gets **200 OK**; a **410 → 200** badge lands. | “Guard before the call.” |
| 0:54–1:06 | Trace — verified | `python -m ward trace step-3`; the chain `dec-1 → agent-a → ev-1` is reconstructed and marked **VERIFIED ✓**, with a note that `dec-1` is now superseded. | “Every belief has a source.” |
| 1:06–1:16 | Trace — gap | `python -m ward trace step-4`; `dec-3` has no producing step and no evidence, and is reported **UNVERIFIABLE**. | “Ward reports its own coverage gaps.” |
| 1:16–1:26 | Store | A direct Cypher query shows `dec-1` as **superseded** and `dec-2` / `dec-3` as **current**. | The flat file said current; the store disagrees. |
| 1:26–1:30 | End card | `WARD` · “Act on what’s current.” · `ward check` · `ward trace` · `github.com/bhuwanb23/ward`. | CTA. |

Total: **90.0 seconds**. The hackathon limit is 2 minutes.

---

## Pre-flight checklist

- [ ] `ward.rl` exists at the repo root and is the committed store.
- [ ] `python -m pytest -q` passes.
- [ ] `python -m ward check dec-1` prints `STALE` and names `dec-2`.
- [ ] `python -m ward trace step-3` includes `dec-1`, `agent-a`, `ev-1`, and `VERIFIED`.
- [ ] `python -m ward trace step-4` includes `dec-3` and `UNVERIFIABLE`.
- [ ] `python stub/server.py` is running for the 410/200 demo; the server prints port 8410.
- [ ] `python demo/run_baseline.py` prints **410 Gone**.
- [ ] `python demo/run_ward.py` prints **STALE**, `dec-2`, and **200 OK**.
- [ ] The direct Cypher query returns `dec-1` as `superseded`.
- [ ] The end-card URL still resolves to the public repository.
- [ ] The exported MP4 is exactly 90.0 seconds and plays with audio.

For a one-command reproduction of the 410 → 200 sequence, run
`python demo/run_all.py` from the repo root. It starts the stub, runs the
baseline, runs the guarded path, and stops the stub.

---

## Dry-run sequence

```bash
# terminal A, repo root
python stub/server.py

# terminal B, repo root
cat decisions.md
python demo/run_baseline.py
python demo/run_ward.py
python -m ward trace step-3
python -m ward trace step-4
python -c "import relate; c=relate.connect('ward.rl', read_only=True); print(c.execute('MATCH (d:Decision) RETURN d.id AS id, d.status AS status ORDER BY id').fetchall())"
```

Or, with no second terminal:

```bash
python demo/run_all.py
```

The shipped video is already rendered; this checklist is for verifying the
footage and for re-rendering if the repository is renamed or the on-screen
values change.

---

## Render notes

The 90-second cut is deterministic: `scene90.html` controls every scene and
`render90.mjs` seeks the timeline frame by frame. Re-render with:

```bash
cd brag-output/work
python make_audio90.py
node render90.mjs
```

If the public repository URL changes, update the end-card URL in
`scene90.html` and re-render. Keep `brag.mp4` and the poster `brag.jpg` in sync.
