# Neo DB — schema and query specification

This folder holds the graph specification artifacts. The persisted `.rl` store will be generated at Prototype; the earlier provisional `ward.rl` in this folder is superseded by the locked design.

```
neo_db/
├── schema.cypher                   # locked node/edge conventions
└── queries/
    ├── check_stale.cypher          # ward check — pre-action staleness check
    └── trace_provenance.cypher     # ward trace — post-hoc provenance trace
```

Canonical source: `../docs/process/06-locked-spec.md`. The `.cypher` files here mirror it verbatim.

**Open item (decision log #24):** the locked build spec puts the store at repo root as `ward.rl`; the earlier "Neo DB subfolder" requirement points here. Recommendation: root for discoverability, `neo_db/` for schema/query docs. Confirm at Prototype kickoff.

## Inspecting the store at Prototype

```bash
relate --database ward.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label"
```
