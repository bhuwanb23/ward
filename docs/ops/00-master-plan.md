# 🗺️ Ward — Master Plan (Start to Submission)

> **Execution source of truth.** This is the final planning document. Implementation begins in the next part, on the user's call. All design decisions are locked; nothing here reopens them.
>
> **Status note:** Phase 0 is genuinely complete in this workspace. Phase 1 is marked "TODAY" in the source plan, but **no agents have been dispatched and no code exists here yet** — the team-lead/user call to start is still pending. The phase contents below are the briefing, not a report of progress.

## The Big Picture

```
Phase 0 → Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6
 DONE      TODAY     DAY 2     DAY 3     DAY 4     DAY 5    SUBMIT
Planning   Build     Polish    Docs      Video     QA        Done
```

## Phase 0 — Foundation ✅ COMPLETE

Everything decided, nothing built yet.

- 0.1 Idea locked → Ward
- 0.2 Scope locked → exactly 2 features (check + trace)
- 0.3 Schema locked → 7 node types, 7 relationship types, PROV-DM aligned
- 0.4 Queries locked → ward check (named path), ward trace (backward traversal)
- 0.5 Tech stack locked → `relate-db==1.5.0`, Python, stdlib only for core
- 0.6 Repo structure locked → all file paths defined
- 0.7 Seed data locked → 10 nodes, 12 rels, specific stale link `step-3 → dec-1`
- 0.8 Demo scenario locked → baseline 410, Ward run 200
- 0.9 Video script locked → 90 seconds, 7 shots
- 0.10 Sprint plan locked → Dec 6–10, agents assigned

## Phase 1 — Core Build 🔨 TODAY (Dec 6)

Three agents in parallel. Goal: code runs end-to-end by end of day.

**1.1 Graph layer (Agent 1)**
- `schema.py` — constraints + PROV-DM comments
- `seed.py` — all nodes + rels, MERGE idempotent
- Generate `ward.rl` — committed to repo

**1.2 Logic layer (Agent 2)**
- `check.py` — STALE / CURRENT / NOT_FOUND
- `trace.py` — backward traversal + unverifiable flag
- `cli.py` — argparse router

**1.3 Demo layer (Agent 3)**
- `stub/server.py` — v1→410, v2→200
- `demo/run_baseline.py` — reads `decisions.md` → HTTP 410
- `demo/run_ward.py` — ward check → STALE → HTTP 200
- `decisions.md` — flat file baseline reads

**1.4 Integration test (end of day, all agents)**
```
python -m ward check dec-1        → STALE
python -m ward trace step-3       → dec-1 + agent-a + ev-1
python demo/run_baseline.py       → HTTP 410
python demo/run_ward.py           → HTTP 200
```

## Phase 2 — Polish & Harden 🔧 (Dec 7)

Core works. Now make it clean, robust, and judge-proof.

- **2.1 CLI output polish** — clean formatting for STALE / CURRENT / NOT_FOUND; `--verbose` flag; stderr for errors, stdout for results, correct exit codes
- **2.2 Trace output polish** — clear unverifiable warning on `dec-3`; decision chain printed in readable format
- **2.3 Edge case hardening** — `ward check dec-999` → NOT_FOUND (not silent CURRENT); `ward trace step-999` → clean error; idempotency check (run `seed.py` twice, no duplicates)
- **2.4 Stretch: ward viz** (only if 2.1–2.3 clean) — `ward/visualize.py`; stale=red, current=green; saves `ward_graph.html`

## Phase 3 — Documentation 📄 (Dec 8)

Everything a judge reads before running the code.

- **3.1 README.md** — match Devpost template exactly: what it is; how to run (3 commands max); Architecture section (PROV-DM, DAG reachability, event sourcing); differentiation paragraph (Ward vs Memory Dial, Memory PR, Agent Trail); single-writer design choice framing
- **3.2 `prompts/prompts_used.md`** — every prompt used with Relate (required by hackathon rules)
- **3.3 `demo/video_script.md`** — final shot list locked; recording notes (18pt font, 1920×1080, single take)
- **3.4 `decisions.md`** — already content-locked, just confirm it's in repo
- **3.5 Devpost description** — project title + tagline; use case explanation; PROV-DM sentence; differentiation paragraph; link to repo

## Phase 4 — Video Production 🎬 (Dec 9)

The 90-second demo. This is what judges watch first.

- **4.1 Environment setup** — fresh terminal, 18pt font, 1920×1080; stub server running in Tab A; Tab B ready for recording
- **4.2 Dry run** — at least 2 passes before recording; run all 7 shots in sequence; confirm outputs match script exactly
- **4.3 Record** — single continuous take, no jump cuts, no narration; all 7 shots in sequence
- **4.4 Review** — confirm 410 is visible; confirm STALE + dec-2 visible; confirm 200 visible; confirm unverifiable warning visible
- **4.5 Stretch: MCP wiring** (only if video done and clean) — `relate skill install --agent claude-code`; wire `ward check` as an MCP skill; test one real agent call

## Phase 5 — QA & Pre-Submit 🔍 (Dec 10)

Pretend you are a judge who just found the repo.

- **5.1 Fresh clone test** — new directory, `git clone`, `pip install -r requirements.txt`; run every command in README from scratch; zero errors allowed
- **5.2 Repo checklist** — `ward.rl` committed ✓; `ward.rl` NOT in `.gitignore` ✓; GitHub repo public ✓; topic tags `relate` ✓ + `relate-neo4j-hackathon` ✓; MIT LICENSE present ✓
- **5.3 Devpost checklist** — video uploaded and plays ✓; repo link correct and public ✓; description complete ✓; project started after Nov 11, 2026 ✓
- **5.4 Judge simulation** — read README cold, clear in 60 seconds? `ward check dec-1` STALE output clean? `ward trace step-3` chain + unverifiable readable? video 410 vs 200 contrast obvious?

## Phase 6 — Submit 🚀 (Dec 10, one day early)

Submit Dec 10, not Dec 11. Buffer for Devpost issues.

- 6.1 Submit on Devpost
- 6.2 Confirm submission confirmation email received
- 6.3 Repo stays public through winner announcement

## Master Timeline at a Glance

```
Dec 6  │ PHASE 1 │ Build everything. Integration test by EOD.
Dec 7  │ PHASE 2 │ Polish CLI, harden edge cases, stretch viz.
Dec 8  │ PHASE 3 │ README, Devpost, prompts_used, video script.
Dec 9  │ PHASE 4 │ Record video. Stretch MCP if time.
Dec 10 │ PHASE 5+6│ Fresh clone QA. Submit one day early.
Dec 11 │ DEADLINE │ 6:00 PM PST. Repo stays public.
```

## What Controls Everything

```
55 of 100 rubric points = "does the graph matter + does it run"
  ↓
The 410 vs 200 split is the entire argument
  ↓
Every phase either builds toward it or protects it
```

## Team-lead call on "which phase to go deeper on first"

**Phase 1 — Core Build.** Nothing downstream is real until `ward check dec-1` returns STALE and the baseline/Ward runs produce 410 vs 200. Phases 2–6 are polishing and packaging of that single argument. When the build is called, the first action is the Phase 1 integration test, not documentation or video.

## Reference chain

- Technical: `../architecture/00-canonical-architecture.md`
- Narrative: `../process/07-final-idea-document.md`
- Assignments / exact seed data: `04-prototype-handoff.md`
- Verified API assumptions: `../research/07-api-assumption-checks.md`
- PROV-DM foundations: `../research/08-prov-and-graph-foundations.md`
