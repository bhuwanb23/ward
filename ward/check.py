"""ward check — pre-action staleness guard.

Three exhaustive states: NOT_FOUND, CURRENT, STALE. The existence check always
runs first so a missing id never masquerades as CURRENT.
"""

import difflib

EXISTENCE_QUERY = """
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id,
       d.summary AS summary,
       d.status AS status,
       d.made_at AS made_at
LIMIT 1
"""

# Locked named-path query. SUPERSEDES points newer -> older, so this walks
# incoming edges from the decision under check to the current head.
STALENESS_QUERY = """
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       current.made_at AS current_made_at,
       length(path) AS hops_behind
"""

LIST_DECISIONS_QUERY = """
MATCH (d:Decision)
RETURN d.id AS id, d.summary AS summary, d.status AS status
ORDER BY d.id
"""

AFFECTED_STEPS_QUERY = """
MATCH (s:Step)-[:USED_DECISION]->(:Decision {id: $decision_id})
RETURN s.id AS id, s.name AS name
ORDER BY s.id
"""

COVERAGE_QUERY = """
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
"""


def list_decisions(conn):
    """Return every Decision as a plain dict, ordered by id."""
    rows = list(conn.execute(LIST_DECISIONS_QUERY))
    return [
        {"id": row["id"], "summary": row["summary"], "status": row["status"]}
        for row in rows
    ]


def list_stale(conn):
    """Return every decision that is currently stale, with its current head."""
    stale = []
    for decision in list_decisions(conn):
        result = ward_check(conn, decision["id"])
        if result["status"] == "STALE":
            stale.append(result)
    return stale


def affected_steps(conn, decision_id):
    """Return the Steps that used ``decision_id`` (the blast radius)."""
    return [
        {"id": row["id"], "name": row["name"]}
        for row in conn.execute(
            AFFECTED_STEPS_QUERY, {"decision_id": decision_id}
        )
    ]


def coverage_report(conn):
    """Summarize stale decisions and decisions with no recorded evidence."""
    rows = list(conn.execute(COVERAGE_QUERY))
    stale = list_stale(conn)
    unverified = [
        {"id": row["id"], "summary": row["summary"]}
        for row in rows
        if not row["verified"]
    ]
    return {
        "status": "COVERAGE",
        "decisions": len(rows),
        "stale": len(stale),
        "unverified": len(unverified),
        "stale_decisions": stale,
        "unverified_decisions": unverified,
    }


def ward_check(conn, decision_id):
    """Return NOT_FOUND, CURRENT, or STALE for ``decision_id``."""
    # 1) Existence check — a missing id must never read as CURRENT.
    exists = list(conn.execute(EXISTENCE_QUERY, {"decision_id": decision_id}))
    if not exists:
        ids = [row["id"] for row in list_decisions(conn)]
        suggestions = difflib.get_close_matches(
            decision_id, ids, n=2, cutoff=0.45
        )
        return {
            "status": "NOT_FOUND",
            "decision_id": decision_id,
            "message": f"Decision '{decision_id}' not found in store.",
            "action": "stop",
            "suggestions": suggestions,
            "affected_steps": [],
            "affected_steps_count": 0,
        }

    node = exists[0]
    steps = affected_steps(conn, decision_id)

    # 2) Staleness query — a row means a newer decision is the current head.
    rows = list(conn.execute(STALENESS_QUERY, {"decision_id": decision_id}))
    if rows:
        row = rows[0]
        return {
            "status": "STALE",
            "decision_id": decision_id,
            "summary": node["summary"],
            "decision_status": node["status"],
            "decision_made_at": node["made_at"],
            "current_decision": row["current_decision"],
            "current_summary": row["current_summary"],
            "current_made_at": row["current_made_at"],
            "hops_behind": row["hops_behind"],
            "action": "redirect",
            "affected_steps": steps,
            "affected_steps_count": len(steps),
        }

    return {
        "status": "CURRENT",
        "decision_id": decision_id,
        "summary": node["summary"],
        "decision_status": node["status"],
        "decision_made_at": node["made_at"],
        "action": "proceed",
        "affected_steps": steps,
        "affected_steps_count": len(steps),
    }
