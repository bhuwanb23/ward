"""ward trace — post-hoc provenance reconstruction.

Walks backward from a Step through the decisions it used, the steps that
produced them, the agents that performed those steps, and the evidence the
decisions rest on. A decision with no evidence is flagged unverifiable.
"""

from .check import ward_check

STEP_QUERY = """
MATCH (s:Step {id: $step_id})
OPTIONAL MATCH (r:Run)-[:HAS_STEP]->(s)
RETURN s.id AS id,
       s.name AS name,
       s.description AS description,
       r.id AS run_id,
       r.started AS run_started
LIMIT 1
"""

TRACE_QUERY = """
MATCH (s:Step {id: $step_id})-[:USED_DECISION]->(d:Decision)
OPTIONAL MATCH (d)<-[:PRODUCED]-(origin_step:Step)
OPTIONAL MATCH (origin_step)-[:READ]->(e:Evidence)
OPTIONAL MATCH (producing_run:Run)-[:HAS_STEP]->(origin_step)
OPTIONAL MATCH (a:Agent)-[:PERFORMED]->(origin_step)
OPTIONAL MATCH (d)-[:BASED_ON]->(direct_ev:Evidence)
RETURN d.id AS decision,
       d.summary AS what_was_decided,
       a.name AS decided_by,
       coalesce(direct_ev.id, e.id) AS evidence_id,
       coalesce(direct_ev.summary, e.summary) AS evidence_summary,
       origin_step.id AS origin_step_id,
       origin_step.name AS origin_step_name,
       producing_run.id AS producing_run_id,
       producing_run.started AS producing_run_started,
       e.id AS read_evidence_id,
       direct_ev.id AS based_on_evidence_id
"""


def get_step(conn, step_id):
    """Return the Step's basic metadata, or None if the id is not a Step."""
    rows = list(conn.execute(STEP_QUERY, {"step_id": step_id}))
    if not rows:
        return None
    row = rows[0]
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "run_id": row["run_id"],
        "run_started": row["run_started"],
    }


def ward_trace(conn, step_id):
    """Return the provenance chain for ``step_id`` as a list of dicts."""
    rows = list(conn.execute(TRACE_QUERY, {"step_id": step_id}))
    results = []
    for row in rows:
        evidence_id = row["evidence_id"]
        staleness = ward_check(conn, row["decision"])
        results.append(
            {
                "decision": row["decision"],
                "what_was_decided": row["what_was_decided"],
                "decided_by": row["decided_by"],
                "evidence_id": evidence_id,
                "evidence_summary": row["evidence_summary"],
                "unverifiable": evidence_id is None,
                "origin_step_id": row["origin_step_id"],
                "origin_step_name": row["origin_step_name"],
                "producing_run_id": row["producing_run_id"],
                "producing_run_started": row["producing_run_started"],
                "read_evidence_id": row["read_evidence_id"],
                "based_on_evidence_id": row["based_on_evidence_id"],
                "superseded_by": (
                    staleness["current_decision"]
                    if staleness["status"] == "STALE"
                    else None
                ),
            }
        )
    return results
