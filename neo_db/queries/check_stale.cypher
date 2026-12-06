// Operation 1: pre-action staleness check
// An agent calls this BEFORE relying on a cached decision.
// Parameter: $id — the decision id the agent is about to use.
// Canonical copy lives in ward/queries.py — keep the two in sync.

MATCH (d:Decision {id: $id})
OPTIONAL MATCH (d)-[:SUPERSEDES*1..10]->(newer:Decision)
WITH d, [n IN collect(DISTINCT newer) WHERE n IS NOT NULL] AS chain
RETURN d.id AS checked_id, d.statement AS original, size(chain) AS hops,
       CASE WHEN size(chain) = 0 THEN [d.id]
            ELSE [n IN chain WHERE NOT (n)-[:SUPERSEDES]->(:Decision) | n.id] END AS current_ids,
       CASE WHEN size(chain) = 0 THEN [d.statement]
            ELSE [n IN chain WHERE NOT (n)-[:SUPERSEDES]->(:Decision) | n.statement] END AS current_statements,
       size(chain) > 0 AS stale
