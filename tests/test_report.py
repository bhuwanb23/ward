"""Report generator tests — escaping, pills, citation path."""

import relate

from ward.report import build_report
from ward.schema import create_schema
from ward.seed import seed
from ward.trace import ward_trace


def _seeded():
    db = relate.connect(":memory:")
    create_schema(db)
    seed(db, store=":memory:")
    return db


def test_report_for_verified_step():
    db = _seeded()
    try:
        rows = ward_trace(db, "step-3")
        html = build_report(
            {"id": "step-3", "name": "write-payment-call", "run_id": "run-2"},
            rows,
        )
        assert "Trace for step-3" in html
        assert "STALE NOW" in html
        assert "VERIFIED" in html
        assert "USED_DECISION" in html
    finally:
        db.close()


def test_report_flags_unverifiable():
    db = _seeded()
    try:
        rows = ward_trace(db, "step-4")
        html = build_report(
            {"id": "step-4", "name": "set-timeout-config", "run_id": "run-2"},
            rows,
        )
        assert "UNVERIFIABLE" in html
        assert "dec-3" in html
    finally:
        db.close()


def test_report_escapes_html_in_summaries():
    html = build_report(
        {"id": "step-x", "name": "<script>alert(1)</script>", "run_id": "run-1"},
        [
            {
                "decision": "dec-x",
                "what_was_decided": "<b>bad</b>",
                "superseded_by": None,
                "temporal": None,
                "evidence_id": None,
                "evidence_summary": None,
                "decided_by": "agent-x",
                "origin_step_id": None,
                "unverifiable": True,
                "based_on_evidence_id": None,
                "read_evidence_id": None,
                "decided_by_id": None,
                "producing_run_id": None,
            }
        ],
    )
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert "<b>bad</b>" not in html
