"""ward check — pre-action staleness guard.

Three exhaustive states: NOT_FOUND, CURRENT, STALE. The existence check always
runs first so a missing id never masquerades as CURRENT.
"""

EXISTENCE_QUERY = """
MATCH (d:Decision {id: $decision_id})
RETURN d.id AS id
LIMIT 1
"""

# Locked named-path query. SUPERSEDES points newer -> older, so this walks
# incoming edges from the decision under check to the current head.
STALENESS_QUERY = """
MATCH path = (d:Decision {id: $decision_id})<-[:SUPERSEDES*1..]-(current:Decision)
WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)
RETURN current.id AS current_decision,
       current.summary AS current_summary,
       length(path) AS hops_behind
"""


def ward_check(conn, decision_id):
    """Return NOT_FOUND, CURRENT, or STALE for ``decision_id``."""
    # 1) Existence check — a missing id must never read as CURRENT.
    exists = list(conn.execute(EXISTENCE_QUERY, {"decision_id": decision_id}))
    if not exists:
        return {
            "status": "NOT_FOUND",
            "decision_id": decision_id,
            "message": f"Decision '{decision_id}' not found in store.",
        }

    # 2) Staleness query — a row means a newer decision is the current head.
    rows = list(conn.execute(STALENESS_QUERY, {"decision_id": decision_id}))
    if rows:
        row = rows[0]
        return {
            "status": "STALE",
            "decision_id": decision_id,
            "current_decision": row["current_decision"],
            "current_summary": row["current_summary"],
            "hops_behind": row["hops_behind"],
        }

    return {"status": "CURRENT", "decision_id": decision_id}
