"""Test the optional full-graph HTML view."""

from pathlib import Path

import pytest

from ward.visualize import generate_viz

ROOT = Path(__file__).resolve().parents[1]


def test_full_graph_view_contains_all_nodes_and_edges(tmp_path):
    pytest.importorskip("neo4j_viz")
    output = tmp_path / "ward_graph.html"
    code = generate_viz(store=str(ROOT / "ward.rl"), output=str(output))
    assert code == 0
    assert output.exists()
    assert output.stat().st_size > 100_000

    html = output.read_text(encoding="utf-8")
    for node_id in [
        "integrate-payments",
        "run-1",
        "run-2",
        "run-3",
        "agent-a",
        "agent-b",
        "ev-1",
        "ev-2",
        "dec-1",
        "dec-2",
        "dec-3",
        "step-1",
        "step-2",
        "step-3",
        "step-4",
    ]:
        assert node_id in html

    for rel_type in [
        "HAS_RUN",
        "HAS_STEP",
        "PERFORMED",
        "READ",
        "PRODUCED",
        "USED_DECISION",
        "BASED_ON",
        "SUPERSEDES",
    ]:
        assert rel_type in html
