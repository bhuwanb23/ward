// ward check — pre-action staleness check. LOCKED, verbatim.
// Canonical: ../../docs/process/06-locked-spec.md
// Parameter: $decision_id
// Rows returned => STALE (current head returned). No rows => CURRENT.

MATCH (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT EXISTS { (current)<-[:SUPERSEDES]-(:Decision) }
RETURN current.id AS current_decision, current.summary AS current_summary,
       length(shortestPath((d)<-[:SUPERSEDES*]-(current))) AS hops_behind
