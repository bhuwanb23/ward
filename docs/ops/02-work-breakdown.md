# Work breakdown — streams A–K (early draft)

> **Superseded at Prototype by [04-prototype-handoff.md](04-prototype-handoff.md)**, which carries the locked ids, exact seed data, and final agent assignments. Kept for the research trail only. No implementation has started.

Parallelize across agents. Streams A and B are independent and start first. The scope fence is in `../process/02-define.md` — reject any stream that wants a third command.

| Stream | Owner | Output | Depends on | Days |
|---|---|---|---|---|
| **A. Relate core** | Agent 1 | `ward/schema.py`, `ward/core.py` — define nodes/edges, write layer: `add_agent`, `add_task`, `add_run`, `add_step`, `add_evidence`, `add_decision`, `supersede`, `link_evidence`, `use_decision`. Use stable ids and `MERGE` for idempotency | — | 1–3 |
| **B. Seed scenario** | Agent 2 | `demo/seed_scenario.py` — deterministic API-v1-vs-v2 sequence: Session A decides v1 backed by evidence → later run supersedes to v2 → Session B about to act on stale v1. Rebuilds `neo_db/ward.rl` | Schema conventions | 1–3 |
| **C. `ward check`** | Agent 1 | Forward `SUPERSEDES` traversal + CLI (`ward check <id>`) with stale/current output | A | 2–3 |
| **D. `ward trace`** | Agent 2 | Backward provenance reconstruction + CLI (`ward trace <step>`) incl. unverifiable ids | A, B | 2–3 |
| **E. Baseline** | Agent 3 | `demo/baseline/decisions.md` flat file + `baseline.py` that ships v1 against v2-only endpoint and fails | B | 2–3 |
| **F. MCP/skill wiring** | Agent 3 | `relate skill install`, confirm agents can read/write via MCP natively (not just the Python wrapper). Fallback: scripted harness | A, B | 3–4 |
| **G. Demo script** | Agent 1 | `demo/demo.py` — one command runs the whole scenario | C, D, E | 3–4 |
| **H. Video** | You | 90-second recording, shot-by-shot from the storyboard | G | 4 |
| **I. README + topics** | Agent 4, You | Root README to exact template; GitHub topics `relate` + `relate-neo4j-hackathon` | G | 4 |
| **J. Final QA** | You + agents | Fresh clone, run, `.rl` committed, queries correct, video ≤ 2 min | All | 5 |
| **K. Submit** | You | Devpost submission by Dec 10 | J | 5 |

## Integration rules

- `neo_db/queries/*.cypher` is the single source of truth for query text; `ward/queries.py` mirrors it verbatim. Tests compare them.
- `demo/seed_scenario.py` is the only writer of the committed `neo_db/ward.rl`. If you change the graph, change the seed and regenerate.
- Serialize all writes (Relate is one-agent-per-process).
- `demo/baseline/decisions.md` stays wrong on purpose. Do not fix it.

## Definition of done for a stream

1. Code runs from a fresh clone with only `pip install -r requirements.txt`.
2. `python -m pytest tests/` passes.
3. The stream's output is visible in `demo/demo.py`.
4. No scope fence crossed.
