# Ward — documentation index

**Current phase:** **Submission-ready** (Dec 11, 2026). Research → Define → Ideate/Decide, Prototype, Phase 2, and the documentation pass are complete. The **judge-facing entry point** is the root [`README.md`](../README.md); the implementation lives in `ward/`, `demo/`, `stub/`, and `build_store.py`. The 90-second launch cut is [`brag-output/brag.mp4`](../brag-output/brag.mp4); the Devpost copy is [`devpost.md`](devpost.md). The **narrative source of truth** remains [`process/07-final-idea-document.md`](process/07-final-idea-document.md); the technical spec is [`process/06-locked-spec.md`](process/06-locked-spec.md); verified API assumptions are in [`research/07-api-assumption-checks.md`](research/07-api-assumption-checks.md).

Everything here is derived from the raw research and decision notes produced during planning, plus the team-lead decisions that closed each stage. This folder is the evidence trail and the operating manual for the agents.

## Read in this order

| Path | What it is |
|---|---|
| **[ops/00-master-plan.md](ops/00-master-plan.md)** | **Execution source of truth — Phases 0–6, timeline, integration test, submit checklist** |
| **[architecture/00-canonical-architecture.md](architecture/00-canonical-architecture.md)** | **Canonical agent reference — single unambiguous architecture + locked stack** |
| [00-executive-summary.md](00-executive-summary.md) | One-page team-lead summary, phase status, next actions |
| **[process/07-final-idea-document.md](process/07-final-idea-document.md)** | **Canonical final idea — agents build from this, not earlier versions** |
| [process/06-locked-spec.md](process/06-locked-spec.md) | Technical spec: locked queries, constraints, API decisions, stretch tiers |
| [research/07-api-assumption-checks.md](research/07-api-assumption-checks.md) | Three verified assumptions; final check query and NOT_FOUND fix |
| [research/08-prov-and-graph-foundations.md](research/08-prov-and-graph-foundations.md) | W3C PROV-DM mapping, DAG leaf reachability, derivation paths, event sourcing |
| [research/09-hackathon-gallery-features.md](research/09-hackathon-gallery-features.md) | Gallery research and the ten shipped features, with rejected ideas |
| [architecture/05-formal-foundations.md](architecture/05-formal-foundations.md) | Quick formal reference (PROV projection + algorithms) |
| [research/06-competitive-scan-v2.md](research/06-competitive-scan-v2.md) | Named nearest competitors, differentiation matrix, README pitch line |
| [process/01-empathize.md](process/01-empathize.md) | Research tasks, what we heard, the pain we chose |
| [process/02-define.md](process/02-define.md) | POV statement and locked scope |
| [process/03-ideate.md](process/03-ideate.md) | Concept variants and rubric scoring; why Ward won |
| [process/04-prototype-plan.md](process/04-prototype-plan.md) | Earlier architecture draft — useful context, superseded by locked spec |
| [process/05-test-and-ship.md](process/05-test-and-ship.md) | Judge dry-run checklist and submission plan |
| [process/decision-log.md](process/decision-log.md) | Every idea killed and why — don't relitigate these |
| [research/01-pain-points.md](research/01-pain-points.md) | Raw pain signals that pointed to silent staleness |
| [research/02-competition-and-gallery.md](research/02-competition-and-gallery.md) | Earlier gallery scan (superseded for current field by scan v2) |
| [research/03-judges.md](research/03-judges.md) | What the judges have publicly said they value |
| [research/04-relate-hands-on.md](research/04-relate-hands-on.md) | Verified install/API notes from actually running Relate |
| [research/05-rules-and-rubric.md](research/05-rules-and-rubric.md) | Official rules, exact scoring weights, README template |
| [architecture/02-graph-schema.md](architecture/02-graph-schema.md) | Locked schema with `BASED_ON` and direction convention |
| [architecture/03-queries.md](architecture/03-queries.md) | Locked Cypher queries, verbatim |
| [architecture/04-demo-storyboard.md](architecture/04-demo-storyboard.md) | Real HTTP 410/200 demo shot list |
| [ops/01-sprint-plan.md](ops/01-sprint-plan.md) | 5-day schedule |
| [ops/02-work-breakdown.md](ops/02-work-breakdown.md) | Streams and owners |
| [ops/03-agent-task-prompts.md](ops/03-agent-task-prompts.md) | Earlier copy-paste prompts — superseded by handoff notes |
| **[ops/04-prototype-handoff.md](ops/04-prototype-handoff.md)** | **Raw build notes for Prototype — not executed** |

## Supersession map (avoid stale docs)

| Earlier document | Superseded by |
|---|---|
| `process/04-prototype-plan.md` schema/ids | `process/06-locked-spec.md` |
| `architecture/02-graph-schema.md` first draft | current `architecture/02-graph-schema.md` + locked spec |
| `architecture/03-queries.md` first draft | current `architecture/03-queries.md` + locked spec |
| `research/02-competition-and-gallery.md` | `research/06-competitive-scan-v2.md` |
| `ops/03-agent-task-prompts.md` | `ops/04-prototype-handoff.md` |
| Provisional code scaffold (`ward/`, `demo/`, `tests/`, `neo_db/ward.rl`, `pyproject.toml`, `requirements.txt`, `conftest.py`) | Implemented in `ward/`, `demo/`, `stub/`, and `build_store.py`; see the root README |

## Ground rules

- Scope is locked: exactly two operations (`ward check`, `ward trace`), one seeded scenario, one failing baseline, one persisted store.
- Deadline: **December 11, 2026, 6:00pm PST (9:00pm EST)**. Internal target: submit December 10.
- Required GitHub topic: `relate`. Recommended: `relate-neo4j-hackathon`.
- Projects must be started on or after November 11, 2026.
