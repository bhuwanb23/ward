// ward check — pre-action staleness guard. FINAL, no conditional fallback.
// Canonical: ../../docs/process/07-final-idea-document.md
// Technical: ../../docs/process/06-locked-spec.md
// Verification: ../../docs/research/07-api-assumption-checks.md
//
// Implementation note: run the existence check FIRST so a missing id never
// reads as CURRENT:
//   MATCH (d:Decision {id: $decision_id}) RETURN d.id AS id LIMIT 1
// If that returns nothing -> status NOT_FOUND.
// Then run the statement below: row -> STALE, no row -> CURRENT.

MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
