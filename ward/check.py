"""ward check — pre-action staleness guard.

Three exhaustive states: NOT_FOUND, CURRENT, STALE. The existence check always
runs first so a missing id never masquerades as CURRENT.
"""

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


def ward_check(conn, decision_id):
    """Return NOT_FOUND, CURRENT, or STALE for ``decision_id``."""
    # 1) Existence check — a missing id must never read as CURRENT.
    exists = list(conn.execute(EXISTENCE_QUERY, {"decision_id": decision_id}))
    if not exists:
        return {
            "status": "NOT_FOUND",
            "decision_id": decision_id,
            "message": f"Decision '{decision_id}' not found in store.",
            "action": "stop",
        }

    node = exists[0]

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
        }

    return {
        "status": "CURRENT",
        "decision_id": decision_id,
        "summary": node["summary"],
        "decision_status": node["status"],
        "decision_made_at": node["made_at"],
        "action": "proceed",
    }
