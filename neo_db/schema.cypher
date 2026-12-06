// Ward graph schema — conventions enforced by ward/core.py
// Relate is property-graph and schema-optional; these are the documented shapes.

// Nodes
// (:Agent    {id, name, role})
// (:Task     {id, title})
// (:Run      {id, task_id, label, started_at})
// (:Step     {id, run_id, seq, action, note})
// (:Evidence {id, kind, content, source, captured_at})
// (:Decision {id, statement, status, made_at, agent_id, evidence_id})

// Relationships
// (:Task)-[:HAS_RUN]->(:Run)
// (:Run)-[:HAS_STEP]->(:Step)
// (:Agent)-[:PERFORMED]->(:Step)
// (:Step)-[:READ]->(:Evidence)
// (:Step)-[:PRODUCED]->(:Decision)
// (:Decision)-[:SUPERSEDES]->(:Decision)   // old -> new
// (:Step)-[:USED_DECISION]->(:Decision)

// Full description: docs/architecture/02-graph-schema.md

// Sanity check — run against ward.rl:
// MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label
// MATCH ()-[r]->() RETURN type(r) AS rel, count(*) AS n ORDER BY rel
