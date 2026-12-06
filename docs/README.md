# Ward — documentation index

Everything here is derived from the raw research and decision notes produced during the planning phase, plus the team-lead decisions that closed each stage. The README at the repo root is the judging-facing document; this folder is the evidence trail and the operating manual for the agents building it.

## Read in this order

| Path | What it is |
|---|---|
| [00-executive-summary.md](00-executive-summary.md) | One-page team-lead summary: the locked decision, why, and the next actions |
| [process/01-empathize.md](process/01-empathize.md) | Research tasks, what we heard, and the pain we chose |
| [process/02-define.md](process/02-define.md) | POV statement and locked scope |
| [process/03-ideate.md](process/03-ideate.md) | Concept variants and rubric scoring; why Ward won |
| [process/04-prototype-plan.md](process/04-prototype-plan.md) | Architecture, schema, two operations, demo shape |
| [process/05-test-and-ship.md](process/05-test-and-ship.md) | Judge dry-run checklist and submission plan |
| [process/decision-log.md](process/decision-log.md) | Every idea killed and why — don't relitigate these |
| [research/01-pain-points.md](research/01-pain-points.md) | Raw pain signals that pointed to silent staleness |
| [research/02-competition-and-gallery.md](research/02-competition-and-gallery.md) | Saturated ideas and the live gallery scan |
| [research/03-judges.md](research/03-judges.md) | What the judges have publicly said they value |
| [research/04-relate-hands-on.md](research/04-relate-hands-on.md) | Verified install/API notes from actually running Relate |
| [research/05-rules-and-rubric.md](research/05-rules-and-rubric.md) | Official rules, exact scoring weights, README template |
| [architecture/01-system-design.md](architecture/01-system-design.md) | Components and data flow |
| [architecture/02-graph-schema.md](architecture/02-graph-schema.md) | Nodes, edges, properties, constraints |
| [architecture/03-queries.md](architecture/03-queries.md) | The two Cypher operations, verified against Relate 1.5.0 |
| [architecture/04-demo-storyboard.md](architecture/04-demo-storyboard.md) | Shot-by-shot 90-second video plan |
| [ops/01-sprint-plan.md](ops/01-sprint-plan.md) | 5-day compressed schedule (Dec 6–10) |
| [ops/02-work-breakdown.md](ops/02-work-breakdown.md) | Streams A–K and owners |
| [ops/03-agent-task-prompts.md](ops/03-agent-task-prompts.md) | Copy-paste task prompts for agents |

## Ground rules

- Scope is locked: exactly two Cypher operations, one seeded scenario, one failing baseline, one persisted single-file store. See `process/02-define.md`.
- Deadline: **December 11, 2026, 6:00pm PST (9:00pm EST)**. Internal target: submit December 10.
- Required GitHub topic: `relate`. Recommended: `relate-neo4j-hackathon`.
