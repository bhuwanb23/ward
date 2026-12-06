# Decisions Log

Flat-file baseline — **the control that loses**. In this phase this is a drafted artifact only; it becomes executable at Prototype.

## 2026-11-01 — API Version Selection
- **Decision:** Use `/api/v1/charge` for Client B payments
- **Reason:** Client B docs (v1.2) show no v2 support
- **Owner:** Agent A

## 2026-11-01 — Timeout Configuration
- **Decision:** Set payment call timeout to 30s
- **Reason:** Seemed reasonable (no specific evidence)
- **Owner:** Agent A

## 2026-11-15 — API Version Update
- **Decision:** Use `/api/v2/charge` — v1 deprecated, returns 410 after Dec 1
- **Reason:** Client B changelog v2.0 confirms v2 endpoint live
- **Owner:** Agent A

## Why this loses

Session B reads the first API-version entry it finds. A flat file has no structural link from the 11-15 update to the 11-01 decision, so the agent has no way to know the earlier decision was superseded. It ships `/api/v1/charge` and the stub returns **HTTP 410 Gone**. That is a fair fight, not a strawman — see `docs/process/06-locked-spec.md` and `docs/architecture/04-demo-storyboard.md`.

**Do not "fix" this file.** Its staleness is the point of the demo.
