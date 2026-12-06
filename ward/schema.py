"""Ward graph schema — named uniqueness constraints + W3C PROV-DM annotations.

Relate is property-graph and schema-optional. These constraints are a
best-effort safety net; deterministic string ids are the real guarantee.

PROV-DM mapping (documentation only — no schema change):
  Decision  -> prov:Entity       (a thing that exists and can be used or superseded)
  Evidence  -> prov:Entity       (a thing that grounds a decision)
  Step      -> prov:Activity     (work done by an agent in a session)
  Agent     -> prov:Agent        (who performed the step)
  Run       -> prov:Activity     (a session/run of the task)
  Task      -> prov:Entity       (the top-level unit of work)

  PRODUCED       -> prov:wasGeneratedBy
  READ           -> prov:used
  USED_DECISION  -> prov:used
  SUPERSEDES     -> prov:wasDerivedFrom + prov:wasInvalidatedBy (fused)
  PERFORMED      -> prov:wasAssociatedWith
  BASED_ON       -> prov:wasDerivedFrom
  HAS_RUN        -> structural (no direct PROV-DM equivalent)
  HAS_STEP       -> structural (no direct PROV-DM equivalent)
"""

# Node types and their PROV-DM equivalents (comments above each definition).
# Decision  -> prov:Entity
# Evidence  -> prov:Entity
# Step      -> prov:Activity
# Agent     -> prov:Agent
# Run       -> prov:Activity
# Task      -> prov:Entity
NODE_TYPES = ("Task", "Run", "Agent", "Evidence", "Decision", "Step")

# Relationship types and their PROV-DM equivalents (comments above each definition).
# PRODUCED      -> prov:wasGeneratedBy      (Step -> Decision)
# READ          -> prov:used                (Step -> Evidence)
# USED_DECISION -> prov:used                (Step -> Decision)
# SUPERSEDES    -> prov:wasDerivedFrom + prov:wasInvalidatedBy (fused; newer -> older)
# PERFORMED     -> prov:wasAssociatedWith   (Agent -> Step)
# BASED_ON      -> prov:wasDerivedFrom      (Decision -> Evidence)
# HAS_RUN       -> structural               (Task -> Run)
# HAS_STEP      -> structural               (Run -> Step)
RELATIONSHIP_TYPES = (
    "HAS_RUN",
    "HAS_STEP",
    "PERFORMED",
    "READ",
    "PRODUCED",
    "BASED_ON",
    "USED_DECISION",
    "SUPERSEDES",
)

# (constraint name, label, variable) — named constraints are required by Relate.
CONSTRAINTS = (
    ("ward_decision_id", "Decision", "d"),
    ("ward_step_id", "Step", "s"),
    ("ward_evidence_id", "Evidence", "e"),
    ("ward_agent_id", "Agent", "a"),
    ("ward_task_id", "Task", "t"),
)


def _existing_constraint_names(conn):
    """Return the names of constraints already present, if the engine can report them."""
    try:
        return {row["name"] for row in conn.execute("SHOW CONSTRAINTS")}
    except Exception:
        return set()


def create_schema(conn):
    """Create the five named uniqueness constraints. Idempotent and best-effort."""
    existing = _existing_constraint_names(conn)
    for name, label, var in CONSTRAINTS:
        print(f"[ward] Creating constraint {name}...", end=" ", flush=True)
        if name in existing:
            print("already exists, skipping")
            continue
        statement = (
            f"CREATE CONSTRAINT {name} IF NOT EXISTS "
            f"FOR ({var}:{label}) REQUIRE {var}.id IS UNIQUE"
        )
        try:
            conn.execute(statement)
            print("OK")
        except Exception as exc:
            message = str(exc)
            if "AlreadyExists" in message or "already exists" in message.lower():
                print("already exists, skipping")
            else:
                # Best-effort: deterministic ids already guarantee uniqueness.
                print(f"skipped ({message})")
    conn.commit()
    print("[ward] Schema ready.")
