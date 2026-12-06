# Ward — Video Script

## 90-second demo · 7 shots · Single continuous take

---

## Pre-Recording Checklist

Before starting the recording, confirm ALL of the following:

- Terminal font size: 18pt minimum (judges watch on varying screen sizes)
- Resolution: 1920×1080
- Terminal background: dark (dark background, light text — better contrast for video)
- Terminal width: wide enough to show the STALE output and the trace evidence line without wrapping
- Tab A open: stub server running (`python stub/server.py`)
  - Confirm `[stub] Payment API server running on http://localhost:8410` is visible
- Tab B open: main terminal, in the repo root directory
- `ward.rl` present in the repo root
- `decisions.md` present in the repo root
- `python build_store.py` has been run at least once
- No other processes that might print to the terminal during recording
- Do a full dry run (all 7 shots, back to back) before recording
- Do a second dry run. Only record on the third pass when you know it flows.

**Repo URL:** replace `<your-github-username>` in Shot 7 with the actual
public repository URL before recording. The git remote is not configured in
this working copy, so the final end-card link must be filled in by the user.

---

## Recording Rules

- NO narration. The output speaks for itself.
- NO jump cuts. Single continuous take, start to finish.
- NO mouse movement over terminal text.
- Pause 2 seconds between each shot (let output settle before typing the next command).
- Type at a natural pace. Do not rush. Do not slow down artificially.
- If you mistype a command, start over from Shot 1. No exceptions.

---

## Shot 1 — The Flat File Problem (0:00–0:10)

**What to type:**

```bash
cat decisions.md
```

**What appears on screen:**

```text
# decisions.md — shared decision log for the payments integration task

## API Version
- id:      dec-1
- summary: Use /api/v1/charge — v1 endpoint stable as of 2026-11-01
- status:  current
- date:    2026-11-01

## Timeout Config
- id:      dec-3
- summary: Set timeout to 30s
- status:  current
- date:    2026-11-15
```

**Why this shot:** Establishes the baseline problem. `dec-1` says `current`.
The audience will shortly see that it is not. This is the setup.

**Pause after:** 2 seconds. Let the audience read the `status: current` line.

---

## Shot 2 — Baseline Fails (0:10–0:25)

**What to type:**

```bash
python demo/run_baseline.py
```

**What appears on screen:**

```text
=== BASELINE DEMO (no Ward) ===
Agent reads decisions.md to find which API version to use...
Found decision: dec-1
Summary: Use /api/v1/charge — v1 endpoint stable as of 2026-11-01
Status in file: current
Agent proceeding with /api/v1/charge...
HTTP Response: 410 Gone
Body: {"error": "Gone", "message": "API v1 is deprecated. Use /api/v2/charge."}
RESULT: Payment call FAILED. The endpoint is deprecated.
decisions.md said dec-1 was current.
The file was never updated when dec-2 superseded dec-1.
The agent had no way to know.
```

**Why this shot:** The payoff for Shot 1. The file lied — not maliciously, just
stale. The 410 is the visual anchor of the entire demo. It must be on screen.

**Pause after:** 3 seconds. Let the 410 land.

---

## Shot 3 — Text Card (0:25–0:30)

**This is NOT a terminal command.**

Display a text card over the terminal. Options:

- Pause on a plain text editor with large font
- Use a black screen with white text (open a new blank terminal, increase font)
- Use presentation software (Keynote/PowerPoint) with a black background

**Text to show:**

```text
The graph knew dec-1 was superseded.
The flat file didn't.
```

**Font size:** 36pt minimum
**Duration:** 5 seconds

**Why this shot:** The pivot. The audience needs a beat between the failure and
the solution. This line is the entire argument of Ward in two sentences.

---

## Shot 4 — Ward Run Succeeds (0:30–0:55)

**What to type:**

```bash
python demo/run_ward.py
```

**What appears on screen:**

```text
=== WARD DEMO (with graph guard) ===
Agent about to write payment integration...
Calling ward check on decision dec-1 before acting...
⚠ WARD: dec-1 is STALE
   Superseded by: dec-2
   Current decision: Use /api/v2/charge — v1 deprecated and returns 410 after Dec 1
   Hops behind: 1
Agent redirecting to current decision: dec-2
Agent proceeding with /api/v2/charge...
HTTP Response: 200 OK
Body: {"status": "success", "charge_id": "ch_demo_001", "amount": 9900}
RESULT: Payment call SUCCEEDED.
Ward detected that dec-1 was superseded.
Agent acted on dec-2 instead.
Same scenario. Same agent. Different outcome.
```

**Why this shot:** The resolution. `⚠ WARD: dec-1 is STALE` and `200 OK` must
both be visible. The last three lines are the punchline — "Same scenario. Same
agent. Different outcome."

**Pause after:** 3 seconds. Let the 200 land.

---

## Shot 5 — Forensic Trace (0:55–1:15)

**What to type:**

```bash
python -m ward trace step-3
```

**Then immediately type:**

```bash
python -m ward trace step-4
```

**What appears on screen for step-3:**

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Provenance trace for step-3 (write-payment-call)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  [1] Decision   dec-1
      Summary    Use /api/v1/charge for payment calls
      Made by    agent-a  (via step-1: research-api-version)
      Evidence   ev-1 — Client B API docs v1.2 — /api/v1/charge stable, no v2 support mentioned
      Grounding  VERIFIED ✓
      ⚠ NOTE: dec-1 has since been superseded by dec-2
               This step acted on a decision that is now stale.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1 decision(s) traced. 0 unverifiable.
```

**What appears on screen for step-4:**

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Provenance trace for step-4 (set-timeout-config)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  [1] Decision   dec-3
      Summary    Set request timeout to 30 seconds
      Made by    — (no producing step recorded)
      Evidence   — (none)
      Grounding  ⚠ UNVERIFIABLE — no evidence recorded for this decision

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1 decision(s) traced. 1 unverifiable.

Note: Ward reports coverage gaps honestly. An unverifiable decision
      means no evidence was recorded — not that the decision was wrong.
```

**Why this shot:** Shows the forensics operation. Two traces back-to-back: one
verified (evidence chain intact), one unverifiable (`dec-3` had no evidence).
Ward reports its own gaps honestly.

**Pause after:** 2 seconds.

---

## Shot 6 — Direct Graph Query (1:15–1:25)

**What to type:**

```bash
python -c "
import relate
conn = relate.connect('ward.rl', read_only=True)
rows = conn.execute('MATCH (d:Decision) RETURN d.id, d.status ORDER BY d.id').fetchall()
for r in rows: print(r['d.id'], '-', r['d.status'])
"
```

**What appears on screen:**

```text
dec-1 - superseded
dec-2 - current
dec-3 - current
```

**Why this shot:** Shows the graph is real and queryable directly. Any judge who
doubts that Relate is actually being used sees a raw Cypher query return live
data. `dec-1` is explicitly `superseded` in the store — the flat file said
`current`.

**Pause after:** 2 seconds.

---

## Shot 7 — End Card (1:25–1:30)

**This is NOT a terminal command.**

Display a text card (same method as Shot 3).

**Text to show:**

```text
Ward
github.com/<your-github-username>/ward

ward check · ward trace
Relate-backed. Append-only. Two operations.
```

**Font size:** 36pt minimum
**Duration:** 5 seconds

**Replace `<your-github-username>` with the actual public GitHub username before
recording.**

---

## Timing Summary

| Shot | Content | Duration | Cumulative |
|---|---|---:|---:|
| 1 | `cat decisions.md` | 0:10 | 0:10 |
| 2 | `run_baseline.py` → 410 | 0:15 | 0:25 |
| 3 | Text card | 0:05 | 0:30 |
| 4 | `run_ward.py` → 200 | 0:25 | 0:55 |
| 5 | `ward trace step-3` + `step-4` | 0:20 | 1:15 |
| 6 | Direct graph query | 0:10 | 1:25 |
| 7 | End card | 0:05 | 1:30 |

**Total: 90 seconds. Hackathon limit: 2 minutes. 30-second buffer.**

---

## Dry Run Checklist

Before recording, run through the entire sequence and confirm:

- Shot 2 produces 410 (not connection refused, not 200)
- Shot 4 produces `⚠ WARD: dec-1 is STALE` then 200 (not CURRENT, not 410)
- Shot 5 (`step-3`) shows `dec-1` + `agent-a` + `ev-1` + `VERIFIED`
- Shot 5 (`step-4`) shows `dec-3` + `⚠ UNVERIFIABLE`
- Shot 6 shows `dec-1` as `superseded`
- All output fits on screen without horizontal scrolling
- Font is readable (test by viewing the recording at 720p)
- Total runtime under 2 minutes
