"""Seed the Ward demo graph deterministically.

Every write uses MERGE, so running this twice produces the same graph rather
than doubling it. Node ids are fixed strings — no uuid4() anywhere.
"""

# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------

TASK = {
    "id": "integrate-payments",
    "name": "Integrate Payment Gateway",
}

RUNS = [
    {"id": "run-1", "started": "2026-11-01", "label": "Session A — initial research"},
    {"id": "run-2", "started": "2026-11-15", "label": "Session B — implementation"},
    {"id": "run-3", "started": "2026-12-02", "label": "Session C — post-deprecation update"},
]

AGENTS = [
    # `name` carries the id-style label used by `ward trace`; `display_name` is
    # the human-facing label.
    {"id": "agent-a", "name": "agent-a", "display_name": "Agent A", "role": "researcher"},
    {"id": "agent-b", "name": "agent-b", "display_name": "Agent B", "role": "implementer"},
]

EVIDENCE = [
    {
        "id": "ev-1",
        "summary": "Client B API docs v1.2 — /api/v1/charge stable, no v2 support mentioned",
        "source": "client-b-docs-v1.2",
        "recorded_at": "2026-11-01",
    },
    {
        "id": "ev-2",
        "summary": (
            "Client B changelog v2.0 — /api/v2/charge live, v1 deprecated, "
            "returns 410 after Dec 1 2026"
        ),
        "source": "client-b-changelog-v2.0",
        "recorded_at": "2026-12-02",
    },
]

DECISIONS = [
    {
        "id": "dec-1",
        "summary": "Use /api/v1/charge for payment calls",
        "status": "superseded",
        "made_at": "2026-11-01",
    },
    {
        "id": "dec-2",
        "summary": "Use /api/v2/charge — v1 deprecated and returns 410 after Dec 1",
        "status": "current",
        "made_at": "2026-12-02",
    },
    # dec-3 deliberately has no evidence and no producing step. ward trace must
    # flag it as unverifiable — a design feature, not a mistake.
    {
        "id": "dec-3",
        "summary": "Set request timeout to 30 seconds",
        "status": "current",
        "made_at": "2026-11-15",
    },
]

STEPS = [
    {
        "id": "step-1",
        "name": "research-api-version",
        "run_id": "run-1",
        "description": "Agent A researches Client B API version to use",
    },
    {
        "id": "step-2",
        "name": "update-api-version",
        "run_id": "run-3",
        "description": "Agent A discovers deprecation and supersedes dec-1 with dec-2",
    },
    {
        "id": "step-3",
        "name": "write-payment-call",
        "run_id": "run-2",
        "description": "Agent B writes payment integration using the API version decision",
    },
    {
        "id": "step-4",
        "name": "set-timeout-config",
        "run_id": "run-2",
        "description": "Agent B sets timeout configuration",
    },
]

# ---------------------------------------------------------------------------
# Relationships
# ---------------------------------------------------------------------------

HAS_RUN = [
    ("integrate-payments", "run-1"),
    ("integrate-payments", "run-2"),
    ("integrate-payments", "run-3"),
]

# (run_id, step_id)
HAS_STEP = [
    ("run-1", "step-1"),
    ("run-2", "step-3"),
    ("run-2", "step-4"),
    ("run-3", "step-2"),
]

# (agent_id, step_id)
PERFORMED = [
    ("agent-a", "step-1"),
    ("agent-a", "step-2"),
    ("agent-b", "step-3"),
    ("agent-b", "step-4"),
]

# (step_id, evidence_id) — step-3 and step-4 read no evidence.
READ = [
    ("step-1", "ev-1"),
    ("step-2", "ev-2"),
]

# (decision_id, evidence_id) — dec-3 deliberately has no BASED_ON edge.
BASED_ON = [
    ("dec-1", "ev-1"),
    ("dec-2", "ev-2"),
]

# (step_id, decision_id) — dec-3 has no producing step.
PRODUCED = [
    ("step-1", "dec-1"),
    ("step-2", "dec-2"),
]

# (step_id, decision_id) — the critical demo edge is step-3 -> dec-1.
USED_DECISION = [
    ("step-3", "dec-1"),
    ("step-4", "dec-3"),
]

# (newer_decision, older_decision) — SUPERSEDES points newer -> older.
SUPERSEDES = [
    ("dec-2", "dec-1"),
]


def _merge_node(conn, label, node):
    props = {key: value for key, value in node.items() if key != "id"}
    assignments = ", ".join(f"n.{key} = ${key}" for key in props)
    conn.execute(
        f"MERGE (n:{label} {{id: $id}}) SET {assignments}",
        {"id": node["id"], **props},
    )


def _merge_rel(conn, left_label, left_id, rel_type, right_label, right_id):
    conn.execute(
        f"MATCH (a:{left_label} {{id: $left}}), (b:{right_label} {{id: $right}}) "
        f"MERGE (a)-[:{rel_type}]->(b)",
        {"left": left_id, "right": right_id},
    )


def seed(conn, store="ward.rl"):
    """Write all demo nodes and relationships. Returns the created counts."""
    print("[ward] Seeding nodes...")

    _merge_node(conn, "Task", TASK)
    print(f"[ward]   Task: {TASK['id']} ✓")

    for run in RUNS:
        _merge_node(conn, "Run", run)
    print(f"[ward]   Runs: {', '.join(run['id'] for run in RUNS)} ✓")

    for agent in AGENTS:
        _merge_node(conn, "Agent", agent)
    print(f"[ward]   Agents: {', '.join(agent['id'] for agent in AGENTS)} ✓")

    for evidence in EVIDENCE:
        _merge_node(conn, "Evidence", evidence)
    print(f"[ward]   Evidence: {', '.join(ev['id'] for ev in EVIDENCE)} ✓")

    for decision in DECISIONS:
        _merge_node(conn, "Decision", decision)
    print(f"[ward]   Decisions: {', '.join(dec['id'] for dec in DECISIONS)} ✓")

    for step in STEPS:
        _merge_node(conn, "Step", step)
    print(f"[ward]   Steps: {', '.join(step['id'] for step in STEPS)} ✓")

    print("[ward] Seeding relationships...")

    for left_id, right_id in HAS_RUN:
        _merge_rel(conn, "Task", left_id, "HAS_RUN", "Run", right_id)
    for left_id, right_id in HAS_STEP:
        _merge_rel(conn, "Run", left_id, "HAS_STEP", "Step", right_id)
    print(f"[ward]   Structural: {len(HAS_RUN) + len(HAS_STEP)} rels ✓")

    for left_id, right_id in PERFORMED:
        _merge_rel(conn, "Agent", left_id, "PERFORMED", "Step", right_id)
    print(f"[ward]   Agent: {len(PERFORMED)} rels ✓")

    for left_id, right_id in READ:
        _merge_rel(conn, "Step", left_id, "READ", "Evidence", right_id)
    for left_id, right_id in BASED_ON:
        _merge_rel(conn, "Decision", left_id, "BASED_ON", "Evidence", right_id)
    print(f"[ward]   Evidence: {len(READ) + len(BASED_ON)} rels ✓")

    for left_id, right_id in PRODUCED:
        _merge_rel(conn, "Step", left_id, "PRODUCED", "Decision", right_id)
    for left_id, right_id in USED_DECISION:
        _merge_rel(conn, "Step", left_id, "USED_DECISION", "Decision", right_id)
    print(f"[ward]   Decision: {len(PRODUCED) + len(USED_DECISION)} rels ✓")

    for left_id, right_id in SUPERSEDES:
        _merge_rel(conn, "Decision", left_id, "SUPERSEDES", "Decision", right_id)
    print(f"[ward]   Supersession: {len(SUPERSEDES)} rel ✓")

    conn.commit()

    node_count = len(RUNS) + len(AGENTS) + len(EVIDENCE) + len(DECISIONS) + len(STEPS) + 1
    rel_count = len(HAS_RUN) + len(HAS_STEP) + len(PERFORMED) + len(READ) + len(BASED_ON)
    rel_count += len(PRODUCED) + len(USED_DECISION) + len(SUPERSEDES)
    print(f"[ward] Seed complete. Store: {store}")
    return {"nodes": node_count, "relationships": rel_count}
