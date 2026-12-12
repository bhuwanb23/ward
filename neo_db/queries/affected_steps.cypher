// Blast radius: Steps that used this Decision.
// Parameter: $decision_id
MATCH (s:Step)-[:USED_DECISION]->(:Decision {id: $decision_id})
RETURN s.id AS id, s.name AS name
ORDER BY s.id
