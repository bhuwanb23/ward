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
       d.made_at AS decision_made_at,
       a.id AS decided_by_id,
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


TEMPORAL_QUERY = """
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(newer:Decision)
WHERE newer.made_at <= $at
RETURN newer.id AS id,
       newer.made_at AS made_at,
       newer.summary AS summary,
       length(path) AS hops
ORDER BY newer.made_at DESC, hops ASC
"""


def _temporal_status(conn, decision_id, made_at, at):
    """Classify a decision as of ``at`` (YYYY-MM-DD), not as of today.

    CURRENT_AT_TIME means it was the head on that date. STALE_AT_TIME means a
    newer decision already existed. NOT_YET_MADE means the decision itself did
    not exist yet, so the step could not have used it on that date.
    """
    if made_at and made_at > at:
        return {
            "at": at,
            "status": "NOT_YET_MADE",
            "current_decision": None,
            "current_made_at": None,
            "superseded_by": None,
            "superseded_at": None,
            "hops_behind": None,
        }

    rows = list(
        conn.execute(
            TEMPORAL_QUERY,
            {"decision_id": decision_id, "at": at},
        )
    )
    if rows:
        current = rows[0]
        return {
            "at": at,
            "status": "STALE_AT_TIME",
            "current_decision": current["id"],
            "current_made_at": current["made_at"],
            "superseded_by": current["id"],
            "superseded_at": current["made_at"],
            "hops_behind": current["hops"],
        }

    return {
        "at": at,
        "status": "CURRENT_AT_TIME",
        "current_decision": decision_id,
        "current_made_at": made_at,
        "superseded_by": None,
        "superseded_at": None,
        "hops_behind": 0,
    }


def trace_path(step_id, rows):
    """Build the unique graph edges behind a trace as citation-ready data."""
    edges = []
    seen = set()

    def add(source, rel_type, target):
        if not source or not target:
            return
        key = (source, rel_type, target)
        if key in seen:
            return
        seen.add(key)
        edges.append({"source": source, "type": rel_type, "target": target})

    for row in rows:
        add(step_id, "USED_DECISION", row["decision"])
        add(row["decision"], "BASED_ON", row["based_on_evidence_id"])
        add(row["origin_step_id"], "PRODUCED", row["decision"])
        add(row["decided_by_id"], "PERFORMED", row["origin_step_id"])
        add(row["origin_step_id"], "READ", row["read_evidence_id"])
        add(row["producing_run_id"], "HAS_STEP", row["origin_step_id"])

    return edges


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


def ward_trace(conn, step_id, at=None):
    """Return the provenance chain for ``step_id`` as a list of dicts.

    When ``at`` is supplied (YYYY-MM-DD), each row also carries a ``temporal``
    view of whether that decision was current, stale, or not yet made on that
    date. The default view is unchanged.
    """
    rows = list(conn.execute(TRACE_QUERY, {"step_id": step_id}))
    results = []
    for row in rows:
        evidence_id = row["evidence_id"]
        staleness = ward_check(conn, row["decision"])
        temporal = None
        if at:
            temporal = _temporal_status(
                conn,
                row["decision"],
                row["decision_made_at"],
                at,
            )
        results.append(
            {
                "decision": row["decision"],
                "what_was_decided": row["what_was_decided"],
                "decision_made_at": row["decision_made_at"],
                "decided_by_id": row["decided_by_id"],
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
                "temporal": temporal,
            }
        )
    return results
