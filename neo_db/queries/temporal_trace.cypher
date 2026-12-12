// Temporal annotation for `ward trace --at YYYY-MM-DD`.
// SUPERSEDES points newer -> older, so walk incoming edges from the
// decision the step used. Only decisions made on or before $at count.
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(newer:Decision)
WHERE newer.made_at <= $at
RETURN newer.id AS id,
       newer.made_at AS made_at,
       newer.summary AS summary,
       length(path) AS hops
ORDER BY newer.made_at DESC, hops ASC
