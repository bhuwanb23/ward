// Operation 2: post-hoc provenance trace
// A human calls this AFTER something breaks.
// Parameter: $id — the step id to reconstruct.
// Canonical copy lives in ward/queries.py — keep the two in sync.

MATCH (s:Step {id: $id})
OPTIONAL MATCH (s)-[:USED_DECISION]->(used:Decision)
OPTIONAL MATCH (s)-[:READ]->(ev:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(s)
OPTIONAL MATCH (r:Run)-[:HAS_STEP]->(s)
OPTIONAL MATCH (t:Task)-[:HAS_RUN]->(r)
WITH s, a, r, t,
     [u IN collect(DISTINCT used) WHERE u IS NOT NULL] AS decisions,
     [e IN collect(DISTINCT ev) WHERE e IS NOT NULL] AS evidence
RETURN s.id AS step_id, s.action AS action, a.name AS agent, t.title AS task, r.id AS run_id,
       [u IN decisions | {id: u.id, statement: u.statement, status: u.status, evidence_id: u.evidence_id}] AS decisions_used,
       [e IN evidence | {id: e.id, content: e.content, source: e.source}] AS evidence_read,
       [u IN decisions WHERE u.evidence_id IS NULL | u.id] AS unverifiable_decision_ids
