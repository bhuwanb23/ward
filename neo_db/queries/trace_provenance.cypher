// ward trace — post-hoc provenance reconstruction. LOCKED, verbatim.
// Canonical: ../../docs/process/06-locked-spec.md
// Parameter: $step_id
// A decision with neither BASED_ON nor step-read evidence is unverifiable.

MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision, d.summary AS what_was_decided,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary
