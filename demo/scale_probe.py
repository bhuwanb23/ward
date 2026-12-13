"""Scale probe: prove the variable-length SUPERSEDES walk over a long chain.

Builds an in-memory store with 500 decisions in one chain (d-1 .. d-500,
each newer decision superseding the previous), then checks that the oldest
decision resolves to the head with hops_behind=499.

    python demo/scale_probe.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import relate

from ward.check import ward_check
from ward.schema import create_schema


def main():
    db = relate.connect(":memory:")
    try:
        create_schema(db)
        for number in range(1, 501):
            status = "current" if number == 500 else "superseded"
            db.execute(
                "CREATE (:Decision {id: $id, summary: $summary, status: $status, "
                "made_at: '2026-01-01'})",
                {
                    "id": f"d-{number}",
                    "summary": f"decision {number}",
                    "status": status,
                },
            )
        for number in range(2, 501):
            db.execute(
                "MATCH (a:Decision {id: $newer}), (b:Decision {id: $older}) "
                "CREATE (a)-[:SUPERSEDES]->(b)",
                {"newer": f"d-{number}", "older": f"d-{number - 1}"},
            )

        oldest = ward_check(db, "d-1")
        head = ward_check(db, "d-500")
        print(
            f"check d-1   -> {oldest['status']} "
            f"-> {oldest['current_decision']} ({oldest['hops_behind']} hops behind)"
        )
        print(f"check d-500 -> {head['status']}")
        assert oldest["current_decision"] == "d-500"
        assert oldest["hops_behind"] == 499
        assert head["status"] == "CURRENT"
        print("SCALE OK: 500-decision chain, oldest resolves to head.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
