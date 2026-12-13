"""Scale test — variable-length SUPERSEDES traversal over a long chain."""

import relate

from ward.check import ward_check


def _decision(db, number):
    status = "current" if number == 500 else "superseded"
    db.execute(
        "CREATE (:Decision {id: $id, summary: $summary, status: $status, "
        "made_at: '2026-01-01'})",
        {"id": f"d-{number}", "summary": f"decision {number}", "status": status},
    )


def test_500_hop_chain_resolves_to_head():
    db = relate.connect(":memory:")
    try:
        for number in range(1, 501):
            _decision(db, number)
        for number in range(2, 501):
            db.execute(
                "MATCH (a:Decision {id: $newer}), (b:Decision {id: $older}) "
                "CREATE (a)-[:SUPERSEDES]->(b)",
                {"newer": f"d-{number}", "older": f"d-{number - 1}"},
            )
        result = ward_check(db, "d-1")
        assert result["status"] == "STALE"
        assert result["current_decision"] == "d-500"
        assert result["hops_behind"] == 499
        assert ward_check(db, "d-500")["status"] == "CURRENT"
    finally:
        db.close()


def test_converging_branches_resolve_to_single_head():
    db = relate.connect(":memory:")
    try:
        for name in ("base", "left", "right", "head"):
            db.execute(
                "CREATE (:Decision {id: $id, summary: $id, status: 'current', "
                "made_at: '2026-01-01'})",
                {"id": name},
            )
        for newer, older in (("left", "base"), ("right", "base"), ("head", "left"), ("head", "right")):
            db.execute(
                "MATCH (a:Decision {id: $newer}), (b:Decision {id: $older}) "
                "CREATE (a)-[:SUPERSEDES]->(b)",
                {"newer": newer, "older": older},
            )
        result = ward_check(db, "base")
        assert result["current_decision"] == "head"
        assert result["hops_behind"] == 2
    finally:
        db.close()
