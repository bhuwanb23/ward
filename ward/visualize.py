"""Optional `ward viz` — interactive HTML view of the full Ward graph.

This is a read-only convenience view, not a third core operation. It shows all
node labels and all relationship types, so a judge can inspect the provenance
structure that `check` and `trace` traverse.
"""

import sys
from pathlib import Path

import relate

DEFAULT_STORE = "ward.rl"
OUTPUT = "ward_graph.html"

NODES_QUERY = """
MATCH (n)
RETURN labels(n)[0] AS label,
       n.id AS id,
       n.name AS name,
       n.summary AS summary,
       n.status AS status,
       n.started AS started,
       n.label AS run_label,
       n.display_name AS display_name,
       n.role AS role
ORDER BY label, id
"""

RELATIONSHIPS_QUERY = """
MATCH (a)-[r]->(b)
RETURN a.id AS source, b.id AS target, type(r) AS type
ORDER BY source, target, type
"""

NODE_COLORS = {
    "Task": "purple",
    "Run": "blue",
    "Step": "teal",
    "Agent": "orange",
    "Evidence": "green",
    "Decision": "green",
}


def _short(text, limit=52):
    if not text:
        return ""
    text = str(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _caption(node):
    label = node["label"]
    node_id = node["id"]

    if label == "Task":
        detail = node["name"]
    elif label == "Run":
        detail = node["run_label"] or node["started"]
    elif label == "Step":
        detail = node["name"]
    elif label == "Agent":
        detail = node["display_name"] or node["name"]
        if node["role"]:
            detail = f"{detail} ({node['role']})" if detail else node["role"]
    elif label == "Decision":
        detail = node["summary"]
    elif label == "Evidence":
        detail = node["summary"]
    else:
        detail = node["name"] or node["summary"]

    detail = _short(detail)
    return f"{node_id} — {detail}" if detail else node_id


def _color(node):
    if node["label"] == "Decision":
        status = (node["status"] or "").lower()
        return "red" if status == "superseded" else "green"
    return NODE_COLORS.get(node["label"], "gray")


def _load_graph(store):
    conn = relate.connect(store, read_only=True)
    try:
        nodes = list(conn.execute(NODES_QUERY))
        edges = list(conn.execute(RELATIONSHIPS_QUERY))
    finally:
        conn.close()
    return nodes, edges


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
        nodes_data, edges = _load_graph(store)
    except Exception as exc:
        print(f"ERROR: Could not read store '{store}': {exc}", file=sys.stderr)
        return 1

    if not nodes_data:
        print("No nodes found in store.")
        return 0

    print(
        f"[ward] Found {len(nodes_data)} nodes, "
        f"{len(edges)} relationships"
    )

    nodes = [
        Node(
            id=node["id"],
            caption=_caption(node),
            color=_color(node),
        )
        for node in nodes_data
    ]

    relationships = [
        Relationship(
            id=f"{edge['source']}->{edge['target']}:{edge['type']}",
            source=edge["source"],
            target=edge["target"],
            caption=edge["type"],
        )
        for edge in edges
    ]

    graph = VisualizationGraph(nodes=nodes, relationships=relationships)
    Path(output).write_text(graph.render().data, encoding="utf-8")
    print(f"[ward] Visualization saved → {output}")
    print(f"[ward] Open in browser: {output}")
    return 0
