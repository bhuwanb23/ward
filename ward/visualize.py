"""Optional `ward viz` — interactive HTML graph of Decisions and SUPERSEDES edges.

This is a convenience view, not a third core operation. It ships only as the
Phase 2 stretch tier and must never block `check` or `trace`.
"""

import sys
from pathlib import Path

import relate

DEFAULT_STORE = "ward.rl"
OUTPUT = "ward_graph.html"

DECISIONS_QUERY = """
MATCH (d:Decision)
RETURN d.id AS id, d.summary AS summary, d.status AS status
ORDER BY d.id
"""

SUPERSEDES_QUERY = """
MATCH (newer:Decision)-[:SUPERSEDES]->(older:Decision)
RETURN newer.id AS source, older.id AS target
ORDER BY source, target
"""


def _load_graph(store):
    conn = relate.connect(store, read_only=True)
    try:
        decisions = [
            {"id": row["id"], "summary": row["summary"], "status": row["status"]}
            for row in conn.execute(DECISIONS_QUERY)
        ]
        edges = [
            {"source": row["source"], "target": row["target"]}
            for row in conn.execute(SUPERSEDES_QUERY)
        ]
    finally:
        conn.close()
    return decisions, edges


def generate_viz(store=DEFAULT_STORE, output=OUTPUT):
    """Write a self-contained interactive HTML graph and return an exit code."""
    try:
        from neo4j_viz import Node, Relationship, VisualizationGraph
    except ImportError:
        print(
            "ERROR: Visualization requires neo4j-viz. "
            "Run: python -m pip install neo4j-viz",
            file=sys.stderr,
        )
        return 1

    if not Path(store).exists():
        print(
            f"ERROR: Store '{store}' not found. "
            "Run `python build_store.py` to initialize.",
            file=sys.stderr,
        )
        return 1

    print("[ward] Querying store...")
    try:
        decisions, edges = _load_graph(store)
    except Exception as exc:
        print(f"ERROR: Could not read store '{store}': {exc}", file=sys.stderr)
        return 1

    if not decisions:
        print("No Decision nodes found in store.")
        return 0

    print(
        f"[ward] Found {len(decisions)} Decision nodes, "
        f"{len(edges)} SUPERSEDES relationship(s)"
    )

    nodes = []
    for decision in decisions:
        status = (decision["status"] or "").lower()
        color = "red" if status == "superseded" else "green"
        caption = decision["id"]
        if decision["summary"]:
            summary = decision["summary"]
            if len(summary) > 40:
                summary = summary[:39] + "…"
            caption += f" — {summary}"
        nodes.append(Node(id=decision["id"], caption=caption, color=color))

    relationships = [
        Relationship(
            id=f"{edge['source']}->{edge['target']}",
            source=edge["source"],
            target=edge["target"],
            caption="SUPERSEDES",
        )
        for edge in edges
    ]

    graph = VisualizationGraph(nodes=nodes, relationships=relationships)
    Path(output).write_text(graph.render().data, encoding="utf-8")
    print(f"[ward] Visualization saved → {output}")
    print(f"[ward] Open in browser: {output}")
    return 0
