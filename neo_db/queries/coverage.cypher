// Evidence coverage for every Decision.
// A decision is verified when it has a direct BASED_ON edge or its
// producing Step read at least one Evidence node.
MATCH (d:Decision)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct:Evidence)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin:Step)-[:READ]->(read:Evidence)
WITH d,
     count(DISTINCT direct) AS direct_evidence,
     count(DISTINCT read) AS read_evidence
RETURN d.id AS id,
       d.summary AS summary,
       d.status AS status,
       direct_evidence AS direct_evidence,
       read_evidence AS evidence_read,
       direct_evidence + read_evidence > 0 AS verified
ORDER BY d.id
