# 5-day sprint plan — Dec 6 → Dec 10, 2026 (early draft)

> Superseded by [`00-master-plan.md`](00-master-plan.md), the execution source of truth. Kept for the research trail.

Deadline: **Dec 11, 6:00pm PST / 9:00pm EST**. Submit Dec 10. The three-week plan is dead; this is the clock.

## Day 1 — Dec 6: Foundation ✅ largely done

| Stream | Owner | Deliverable | Status |
|---|---|---|---|
| A. Schema + core | Agent 1 | `ward/schema.py`, `ward/core.py` write layer — `add_agent`, `add_task`, `add_run`, `add_step`, `add_evidence`, `add_decision`, `supersede`, `link_evidence`, `use_decision` | Ready to start; interfaces defined in this repo |
| B. Seed scenario | Agent 2 | `demo/seed_scenario.py` populating `neo_db/ward.rl` with the exact v1→v2 sequence | Implemented in scaffold; agent verifies/hardens |

Also done today: research capture, README draft, both queries verified against Relate 1.5.0, repo scaffolded.

## Day 2 — Dec 7: The two core queries

| Stream | Owner | Deliverable |
|---|---|---|
| C. `ward check` | Agent 1 | Cypher + CLI wrapper, with `stale`, `hops`, `current_ids` |
| D. `ward trace` | Agent 2 | Cypher + CLI wrapper, with `unverifiable_decision_ids` |
| E. Baseline | Agent 3 | `demo/baseline/decisions.md` + `baseline.py` that visibly fails |

## Day 3 — Dec 8: Integration + MCP

| Stream | Owner | Deliverable |
|---|---|---|
| F. MCP skill wiring | Agent 3 | `relate skill install --agent <name>`; confirm an agent queries the graph via MCP. Fallback: scripted harness |
| G. Demo script | Agent 1 | `demo/demo.py` end-to-end: seed → check catches stale → baseline fails → trace on gap |

## Day 4 — Dec 9: Demo + docs

| Stream | Owner | Deliverable |
|---|---|---|
| H. Video recording | You | 90-second recording from `docs/architecture/04-demo-storyboard.md` |
| I. README | Agent 4 | Exact Devpost template, mode + why, two queries, video link |

## Day 5 — Dec 10: QA + submit

| Stream | Owner | Deliverable |
|---|---|---|
| J. Fresh-clone QA | You + agents | Checklist in `../process/05-test-and-ship.md` |
| K. Submit | You | Devpost submission, topics set, submit a full day early |

## Daily standup question

"Does the graph drive the intelligence, and can a judge run it without asking us anything?" If the answer to either half is no, fix that before adding anything new.
