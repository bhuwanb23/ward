"""Unit tests for the two canonical operations against an in-memory store."""

import pytest
import relate

from ward.check import (
    coverage_report,
    list_decisions,
    list_stale,
    ward_check,
)
from ward.schema import NODE_TYPES, RELATIONSHIP_TYPES, create_schema
from ward.seed import seed
from ward.trace import trace_path, ward_trace


@pytest.fixture()
def conn():
    db = relate.connect(":memory:")
    create_schema(db)
    seed(db, store=":memory:")
    yield db
    db.close()


def _scalar(db, query):
    return list(db.execute(query))[0]


def test_seeded_graph_shape(conn):
    assert _scalar(conn, "MATCH (n) RETURN count(n) AS n")["n"] == 15
    assert _scalar(conn, "MATCH ()-[r]->() RETURN count(r) AS r")["r"] == 20
    assert len(NODE_TYPES) == 6
    assert len(RELATIONSHIP_TYPES) == 8


def test_supersedes_points_newer_to_older(conn):
    rows = list(conn.execute(
        "MATCH (newer:Decision)-[:SUPERSEDES]->(older:Decision) "
        "RETURN newer.id AS newer, older.id AS older"
    ))
    assert [(r["newer"], r["older"]) for r in rows] == [("dec-2", "dec-1")]


def test_check_reports_stale_with_current_head(conn):
    result = ward_check(conn, "dec-1")
    assert result["status"] == "STALE"
    assert result["current_decision"] == "dec-2"
    assert result["hops_behind"] == 1
    assert result["action"] == "redirect"
    assert "v2" in result["current_summary"]


def test_check_reports_current_decision(conn):
    result = ward_check(conn, "dec-2")
    assert result["status"] == "CURRENT"
    assert result["action"] == "proceed"
    assert "v2" in result["summary"]


def test_check_reports_not_found_for_unknown_id(conn):
    result = ward_check(conn, "dec-999")
    assert result["status"] == "NOT_FOUND"
    assert result["action"] == "stop"
    assert "not found" in result["message"].lower()


def test_list_decisions_returns_all_three(conn):
    assert [d["id"] for d in list_decisions(conn)] == ["dec-1", "dec-2", "dec-3"]


def test_list_stale_returns_only_dec1(conn):
    stale = list_stale(conn)
    assert [row["decision_id"] for row in stale] == ["dec-1"]
    assert stale[0]["current_decision"] == "dec-2"
    assert stale[0]["action"] == "redirect"


def test_check_reports_affected_steps(conn):
    result = ward_check(conn, "dec-1")
    assert result["affected_steps"] == [
        {"id": "step-3", "name": "write-payment-call"}
    ]
    assert result["affected_steps_count"] == 1


def test_check_not_found_offers_suggestions(conn):
    result = ward_check(conn, "dec-9")
    assert result["status"] == "NOT_FOUND"
    assert "dec-1" in result["suggestions"] or "dec-2" in result["suggestions"]


def test_coverage_report_finds_stale_and_unverified(conn):
    report = coverage_report(conn)
    assert report["decisions"] == 3
    assert report["stale"] == 1
    assert report["unverified"] == 1
    assert report["stale_decisions"][0]["decision_id"] == "dec-1"
    assert report["unverified_decisions"][0]["id"] == "dec-3"


def test_trace_reconstructs_verified_provenance(conn):
    result = ward_trace(conn, "step-3")
    assert len(result) == 1
    item = result[0]
    assert item["decision"] == "dec-1"
    assert item["decided_by"] == "agent-a"
    assert item["evidence_id"] == "ev-1"
    assert item["unverifiable"] is False
    assert item["superseded_by"] == "dec-2"


def test_trace_path_builds_citation_edges(conn):
    rows = ward_trace(conn, "step-3")
    path = trace_path("step-3", rows)
    pairs = {(edge["source"], edge["type"], edge["target"]) for edge in path}
    assert ("step-3", "USED_DECISION", "dec-1") in pairs
    assert ("dec-1", "BASED_ON", "ev-1") in pairs
    assert ("step-1", "PRODUCED", "dec-1") in pairs
    assert ("agent-a", "PERFORMED", "step-1") in pairs
    assert ("step-1", "READ", "ev-1") in pairs


def test_trace_flags_unverifiable_decision(conn):
    result = ward_trace(conn, "step-4")
    assert len(result) == 1
    item = result[0]
    assert item["decision"] == "dec-3"
    assert item["evidence_id"] is None
    assert item["unverifiable"] is True


def test_trace_at_before_supersession_marks_current(conn):
    result = ward_trace(conn, "step-3", at="2026-11-20")
    temporal = result[0]["temporal"]
    assert temporal["status"] == "CURRENT_AT_TIME"
    assert temporal["current_decision"] == "dec-1"


def test_trace_at_after_supersession_marks_stale(conn):
    result = ward_trace(conn, "step-3", at="2026-12-03")
    temporal = result[0]["temporal"]
    assert temporal["status"] == "STALE_AT_TIME"
    assert temporal["current_decision"] == "dec-2"
    assert temporal["superseded_at"] == "2026-12-02"


def test_trace_at_before_decision_marks_not_yet_made(conn):
    result = ward_trace(conn, "step-3", at="2026-10-01")
    temporal = result[0]["temporal"]
    assert temporal["status"] == "NOT_YET_MADE"
    assert temporal["current_decision"] is None


def test_check_follows_two_hop_chain_to_head():
    db = relate.connect(":memory:")
    try:
        db.execute(
            "CREATE (:Decision {id: 'd1', summary: 'one', status: 'superseded', "
            "made_at: '2026-01-01'})"
        )
        db.execute(
            "CREATE (:Decision {id: 'd2', summary: 'two', status: 'superseded', "
            "made_at: '2026-02-01'})"
        )
        db.execute(
            "CREATE (:Decision {id: 'd3', summary: 'three', status: 'current', "
            "made_at: '2026-03-01'})"
        )
        db.execute(
            "MATCH (a:Decision {id: 'd2'}), (b:Decision {id: 'd1'}) "
            "CREATE (a)-[:SUPERSEDES]->(b)"
        )
        db.execute(
            "MATCH (a:Decision {id: 'd3'}), (b:Decision {id: 'd2'}) "
            "CREATE (a)-[:SUPERSEDES]->(b)"
        )
        result = ward_check(db, "d1")
        assert result["status"] == "STALE"
        assert result["current_decision"] == "d3"
        assert result["hops_behind"] == 2
    finally:
        db.close()


def test_trace_unknown_step_returns_empty_list(conn):
    assert ward_trace(conn, "step-999") == []


def test_seed_is_idempotent(conn):
    counts = lambda: (
        _scalar(conn, "MATCH (n) RETURN count(n) AS n")["n"],
        _scalar(conn, "MATCH ()-[r]->() RETURN count(r) AS r")["r"],
    )
    before = counts()
    seed(conn, store=":memory:")
    assert counts() == before == (15, 20)
