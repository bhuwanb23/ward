# Research 4 — hands-on with Relate (verified in this environment)

Source: agent Task 4 ("try it broken") plus team-lead verification on December 6, 2026. Everything below was executed, not assumed.

## Environment

- Python 3.13.7 on Windows.
- `python -m pip install relate-db` → `Successfully installed relate-db-1.5.0`.
- `import relate` works; CLI binary was not installed at verification time (`where relate` found nothing) — the Python client was used.

## Verified API facts

```python
import relate
db = relate.connect(":memory:")          # or "./friends.rl" — directory or single .rl file
db.execute("CREATE (p:Person {name: $n})", {"n": "Alice"})
rows = list(db.execute("MATCH (p:Person) RETURN p.name AS name"))
# => [{'name': 'Alice'}]
```

- The package is `relate-db`; the import is `import relate`.
- Queries run **in-process** (native extension), no server, no subprocess.
- Row results are dicts keyed by the returned column alias, e.g. `row['p.name']`.
- Parameters are bound with `$name` in Cypher and passed as a dict to `execute`.
- The API is DB-API 2.0–flavoured: `relate.connect(path)` returns a connection with `execute`, `executemany`, cursors, `commit`/`rollback`, and context-manager support. Single-file mode: `relate.connect("ward.rl")`. `Node` and relationship `element_id` equals Cypher's `elementId()`, so `WHERE elementId(n) = $id` retrieves an entity again.
- **To verify at Prototype:** whether `relate.connect(path, read_only=True)` is supported in 1.5.0. If not, open normally and issue no writes in the read commands.
- A graph is a single `.rl` file, a directory, or `:memory:`.
- CLI machine modes: `--mode envelope|json|jsonl|table`; read-only with `--read-only`; parameters with `--param name=value`.
- Exit codes: 0 success, 1 runtime, 2 usage, 5 conflict/locked, 6 rejected statement, 7 timeout.
- Skill: `relate skill install --agent opencode` (also claude-code, cursor, codex, gemini-cli, copilot, …).
- MCP read-only: `relate serve --mcp stdio --database ./neo_db/ward.rl --read-only`.
- Cypher features relevant to Ward: quantified path patterns like `-[:SUPERSEDES*1..10]->`, `OPTIONAL MATCH`, `WITH`, list comprehensions, map literals, `collect(DISTINCT ...)`. All were exercised successfully.

## Friction found / notes for agents

1. **One agent per process.** Relate's own limitations note says a single user or agent per process is deliberate scope. The multi-agent harness must serialize writes or use transactions; do not assume concurrent writers are safe.
2. **PowerShell expands `$param` in double quotes.** Put Cypher containing `$id` in single quotes when invoking the CLI from PowerShell: `relate -d file.rl 'MATCH (d:Decision {id: $id}) RETURN d' --param id=d1`.
3. **`collect(DISTINCT x)` includes null** when an `OPTIONAL MATCH` misses. Filter with `[n IN collect(DISTINCT x) WHERE n IS NOT NULL]`, otherwise map literals produce `{id: None, ...}` rows. This is handled in both production queries.
4. **Schema-flexible.** No DDL is required for labels/relationships used in `CREATE`/`MERGE`; the graph is property-graph and schema-optional. Constraints/indexes can be added later if needed (not required for the demo).
5. **Durability default is `full`** (ack after WAL barrier). Batch seed writes into few statements if seeding gets slow; not needed at this graph size.

## Queries verified before code was written

Both production queries were executed against a 9-node probe graph with a one-hop `SUPERSEDES` chain. Results:

```
check d1 -> {'checked_id':'d1','original':'use v1','hops':1,
             'current_ids':['d2'],'current_statements':['use v2'],'stale':True}
check d2 -> {'checked_id':'d2','original':'use v2','hops':0,
             'current_ids':['d2'],'current_statements':['use v2'],'stale':False}
trace s2 -> {'step_id':'s2','action':'supersede','decisions_used':[...],
             'evidence_read':[],'unverifiable_decision_ids':[]}
```

The query files are kept verbatim in `../../neo_db/queries/` and mirrored in `../../ward/queries.py`. They are tested by `../../tests/`.
