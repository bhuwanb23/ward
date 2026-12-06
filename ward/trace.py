"""ward trace — post-hoc provenance reconstruction.

Walks backward from a Step through the decisions it used, the steps that
produced them, the agents that performed those steps, and the evidence the
decisions rest on. A decision with no evidence is flagged unverifiable.
"""

TRACE_QUERY = """
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision, d.summary AS what_was_decided,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary
"""


def ward_trace(conn, step_id):
    """Return the provenance chain for ``step_id`` as a list of dicts."""
    rows = list(conn.execute(TRACE_QUERY, {"step_id": step_id}))
    results = []
    for row in rows:
        evidence_id = row["evidence_id"]
        results.append(
            {
                "decision": row["decision"],
                "what_was_decided": row["what_was_decided"],
                "decided_by": row["decided_by"],
                "evidence_id": evidence_id,
                "evidence_summary": row["evidence_summary"],
                "unverifiable": evidence_id is None,
            }
        )
    return results
