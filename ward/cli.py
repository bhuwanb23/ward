"""CLI router for the two locked Ward operations.

    python -m ward check <decision_id>
    python -m ward trace <step_id>

Exit codes: 0 success, 1 usage/runtime error, 2 NOT_FOUND.
"""

import sys
from pathlib import Path

import relate

from .check import ward_check
from .trace import ward_trace

DEFAULT_STORE = "ward.rl"
USAGE = "Usage: python -m ward {check|trace} <id> [--store PATH]"


def _reconfigure_streams():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _extract_store(argv):
    """Remove --store PATH from argv, returning (store, remaining_args)."""
    store = DEFAULT_STORE
    if "--store" in argv:
        index = argv.index("--store")
        if index + 1 >= len(argv):
            return None, argv
        store = argv[index + 1]
        del argv[index : index + 2]
    return store, argv


def _render_check(result):
    status = result["status"]
    if status == "NOT_FOUND":
        print(f"ERROR: {result['message']}", file=sys.stderr)
        return 2
    if status == "STALE":
        hops = result["hops_behind"]
        unit = "hop" if hops == 1 else "hops"
        print(
            f"STALE {result['decision_id']} → {result['current_decision']} "
            f"({hops} {unit} behind)"
        )
        print(f"Current decision: {result['current_summary']}")
        return 0
    print(f"CURRENT {result['decision_id']}")
    return 0


def _render_trace(step_id, rows):
    print(f"Trace for {step_id}:")
    if not rows:
        print("  No decisions used by this step.")
        return
    for row in rows:
        print(f"  Decision: {row['decision']} — {row['what_was_decided']}")
        if row["unverifiable"]:
            print("  ⚠ UNVERIFIABLE — no evidence recorded for this decision")
        else:
            print(f"  Decided by: {row['decided_by']}")
            print(f"  Evidence: {row['evidence_id']} — {row['evidence_summary']}")


def main(argv=None):
    _reconfigure_streams()
    args = list(sys.argv[1:] if argv is None else argv)

    store, args = _extract_store(args)
    if store is None:
        print("ERROR: --store requires a path", file=sys.stderr)
        return 1

    if len(args) < 2:
        print(USAGE, file=sys.stderr)
        return 1

    command, identifier = args[0], args[1]
    if command not in ("check", "trace"):
        print(f"ERROR: Unknown command '{command}'", file=sys.stderr)
        return 1
    if len(args) > 2:
        print(USAGE, file=sys.stderr)
        return 1

    if not Path(store).exists():
        print(
            f"ERROR: Store '{store}' not found. Run 'python build_store.py' first.",
            file=sys.stderr,
        )
        return 1

    try:
        conn = relate.connect(store, read_only=True)
    except Exception as exc:
        print(f"ERROR: Could not open store '{store}': {exc}", file=sys.stderr)
        return 1

    try:
        if command == "check":
            return _render_check(ward_check(conn, identifier))
        return _render_trace(identifier, ward_trace(conn, identifier)) or 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        try:
            conn.close()
        except Exception:
            pass
