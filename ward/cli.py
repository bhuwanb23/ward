"""CLI router for the two locked Ward operations, plus the optional viz helper.

    python -m ward check <decision_id> [--verbose]
    python -m ward trace <step_id> [--verbose] [--at YYYY-MM-DD]
    python -m ward check --list
    python -m ward check --stale
    python -m ward check --coverage
    python -m ward check --manifest FILE
    python -m ward viz
    python -m ward dashboard [--port N] [--open]
    python -m ward trace <step_id> --report FILE

Exit codes: 0 success, 1 usage/runtime/store error, 2 entity not found,
            3 policy failure from --fail-on-stale/--fail-on-unverifiable.
"""

import json
import sys
from datetime import date
from pathlib import Path

import relate

from .check import (
    coverage_report,
    list_decisions,
    list_stale,
    ward_check,
)
from .trace import get_step, trace_path, ward_trace

DEFAULT_STORE = "ward.rl"
SEPARATOR = "━" * 40
USAGE = """Usage: python -m ward <command> <id>

Commands:
  check <decision_id>   Check if a decision is current or stale
  trace <step_id>       Trace the provenance of a step's decisions
  check --list          List all decision IDs
  check --stale         List every stale decision and its current head
  check --coverage      Audit stale and unverified decisions
  check --manifest FILE Audit the decision IDs listed in a file
  viz                   Write an interactive HTML graph (optional)
  dashboard             Serve the read-only dashboard (optional)

Options:
  --verbose             Show traversal / provenance detail
  --json                Emit a machine-readable JSON result
  --at YYYY-MM-DD       Trace decisions as they stood on that date (trace only)
  --report FILE         Write a standalone HTML trace report (trace only)
  --port N              Dashboard port (default: 8500; dashboard only)
  --open                Open the dashboard in a browser (dashboard only)
  --handoff             Print a compact brief for the next agent (trace only)
  --fail-on-stale       Exit 3 when a check finds a stale decision
  --fail-on-unverifiable Exit 3 when a trace finds an evidence gap
  --store PATH          Use an alternate store (default: ward.rl)
  --help                Show this help

Examples:
  python -m ward check dec-1
  python -m ward check dec-1 --json
  python -m ward check --stale --fail-on-stale
  python -m ward trace step-3
  python -m ward trace step-3 --handoff --json
  python -m ward trace step-3 --at 2026-11-20
  python -m ward trace step-3 --report trace-step-3.html
  python -m ward dashboard --open"""


def _reconfigure_streams():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _print_usage(stream):
    print(USAGE, file=stream)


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


def _close(conn):
    try:
        conn.close()
    except Exception:
        pass


def _open_store(store):
    """Open a read-only store, or return a helpful error for missing/empty/corrupt."""
    path = Path(store)
    if not path.exists():
        print(
            f"ERROR: Store '{store}' not found. "
            "Run `python build_store.py` to initialize.",
            file=sys.stderr,
        )
        return None, 1

    try:
        conn = relate.connect(str(path), read_only=True)
    except Exception as exc:
        print(
            f"ERROR: Store '{store}' appears corrupt or unreadable: {exc}",
            file=sys.stderr,
        )
        print("Run `python build_store.py` to rebuild it.", file=sys.stderr)
        return None, 1

    try:
        rows = list(conn.execute("MATCH (d:Decision) RETURN count(d) AS n"))
        count = rows[0]["n"] if rows else 0
    except Exception as exc:
        _close(conn)
        print(f"ERROR: Store '{store}' appears corrupt: {exc}", file=sys.stderr)
        print("Run `python build_store.py` to rebuild it.", file=sys.stderr)
        return None, 1

    if count == 0:
        _close(conn)
        print(
            f"ERROR: Store '{store}' appears empty. "
            "Run `python build_store.py` to initialize.",
            file=sys.stderr,
        )
        return None, 1

    return conn, 0


def _render_list(rows, json_output=False):
    if json_output:
        print(json.dumps({"decisions": rows}, indent=2, ensure_ascii=False))
        return
    if not rows:
        print("No decisions found in store.")
        return
    print("Decision IDs:")
    for row in rows:
        print(f"  {row['id']}  [{row['status'] or '—'}]  {row['summary']}")


def _render_stale(rows, json_output=False, fail_on_stale=False):
    if json_output:
        print(
            json.dumps(
                {
                    "status": "STALE" if rows else "CURRENT",
                    "count": len(rows),
                    "decisions": rows,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 3 if fail_on_stale and rows else 0

    if not rows:
        print("No stale decisions.")
        return 0

    print(f"STALE decisions: {len(rows)}")
    for row in rows:
        hops = row["hops_behind"]
        unit = "hop" if hops == 1 else "hops"
        print(
            f"  {row['decision_id']}  →  {row['current_decision']}  "
            f"({hops} {unit} behind)"
        )
        if row.get("affected_steps"):
            names = ", ".join(step["id"] for step in row["affected_steps"])
            print(f"    used by: {names}")
    return 3 if fail_on_stale else 0


def _render_coverage(report, json_output=False, fail_on_stale=False):
    if json_output:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 3 if fail_on_stale and report["stale"] else 0

    if not report["stale"] and not report["unverified"]:
        print(
            f"COVERAGE {report['decisions']} decisions · "
            "all current · all verified"
        )
        return 0

    print(
        f"COVERAGE {report['decisions']} decisions · "
        f"{report['stale']} stale · {report['unverified']} unverified"
    )
    for row in report["stale_decisions"]:
        hops = row["hops_behind"]
        unit = "hop" if hops == 1 else "hops"
        print(
            f"  STALE       {row['decision_id']} → {row['current_decision']} "
            f"({hops} {unit} behind)"
        )
    for row in report["unverified_decisions"]:
        print(f"  UNVERIFIED  {row['id']} — {row['summary']}")
    return 3 if fail_on_stale and report["stale"] else 0


def _read_manifest(path):
    """Read IDs from a plain-text or JSON manifest."""
    text = Path(path).read_text(encoding="utf-8").strip()
    if not text:
        return []

    values = None
    if text[0] in "[{":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("decisions", data.get("decision_ids", []))
        if not isinstance(data, list):
            raise ValueError("manifest JSON must be a list or have a decisions list")
        values = data
    else:
        values = []
        for line in text.splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                values.append(line)

    ids = []
    for value in values:
        if isinstance(value, dict):
            value = value.get("id") or value.get("decision_id")
        if not isinstance(value, str) or not value.strip():
            raise ValueError("manifest entries must be non-empty strings or objects with id")
        value = value.strip()
        if value not in ids:
            ids.append(value)
    return ids


def _render_manifest(results, json_output=False, fail_on_stale=False):
    stale = sum(1 for row in results if row["status"] == "STALE")
    not_found = sum(1 for row in results if row["status"] == "NOT_FOUND")

    if json_output:
        print(
            json.dumps(
                {
                    "status": "MANIFEST",
                    "count": len(results),
                    "stale": stale,
                    "not_found": not_found,
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    elif not results:
        print("MANIFEST is empty.")
    else:
        print(
            f"MANIFEST {len(results)} decisions · {stale} stale · "
            f"{not_found} not found"
        )
        for row in results:
            status = row["status"]
            if status == "STALE":
                hops = row["hops_behind"]
                unit = "hop" if hops == 1 else "hops"
                print(
                    f"  STALE       {row['decision_id']} → "
                    f"{row['current_decision']} ({hops} {unit} behind)"
                )
            elif status == "CURRENT":
                print(f"  CURRENT     {row['decision_id']}")
            else:
                print(f"  NOT_FOUND   {row['decision_id']}")

    if not_found:
        return 2
    if fail_on_stale and stale:
        return 3
    return 0


def _render_affected(result):
    steps = result.get("affected_steps") or []
    if not steps:
        print("Used by:   no recorded steps")
        return
    labels = []
    for step in steps:
        label = step["id"]
        if step.get("name"):
            label += f" ({step['name']})"
        labels.append(label)
    print(f"Used by:   {', '.join(labels)}")


def _render_check_verbose(result):
    print()
    print("--- verbose ---")
    print(f"Decision queried:   {result['decision_id']}")
    made_at = result.get("decision_made_at") or "—"
    print(
        f"Status:             {result.get('decision_status') or '—'} "
        f"(made {made_at})"
    )
    if result["status"] == "STALE":
        current_made_at = result.get("current_made_at") or "—"
        print(
            f"Superseded by:      {result['current_decision']} "
            f"(made {current_made_at})"
        )
        hops = result["hops_behind"]
        unit = "hop" if hops == 1 else "hops"
        print(f"Chain length:       {hops} {unit}")
        print(
            f"Traversal:          {result['decision_id']} "
            f"←[SUPERSEDES]─ {result['current_decision']}"
        )
    print(
        f"Current leaf:       {result.get('current_decision', result['decision_id'])} "
        "(no incoming SUPERSEDES)"
    )


def _render_check(
    result,
    verbose=False,
    json_output=False,
    fail_on_stale=False,
):
    status = result["status"]
    decision_id = result["decision_id"]

    if json_output:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if status == "NOT_FOUND":
            return 2
        return 3 if fail_on_stale and status == "STALE" else 0

    if status == "NOT_FOUND":
        print(f"ERROR: {result['message']}", file=sys.stderr)
        suggestions = result.get("suggestions") or []
        if suggestions:
            print(f"Did you mean: {', '.join(suggestions)}?", file=sys.stderr)
        print(
            "Run `python -m ward check --list` to see all decision IDs.",
            file=sys.stderr,
        )
        return 2

    if status == "STALE":
        hops = result["hops_behind"]
        unit = "hop" if hops == 1 else "hops"
        current = result["current_decision"]
        print(f"⚠  STALE  {decision_id}  →  {current}  ({hops} {unit} behind)")
        print()
        print(f"Outdated:  {result['summary']}")
        print(f"Current:   {result['current_summary']}")
        _render_affected(result)
        print()
        print(f"Act on {current}, not {decision_id}.")
        if verbose:
            _render_check_verbose(result)
        return 3 if fail_on_stale else 0

    print(f"✓  CURRENT  {decision_id}")
    print()
    print(f"Summary: {result['summary']}")
    _render_affected(result)
    if verbose:
        _render_check_verbose(result)
    return 0


def _render_trace_row(index, row, at=None):
    print(f"  [{index}] Decision   {row['decision']}")
    print(f"      Summary    {row['what_was_decided']}")

    if row["decided_by"]:
        made_by = row["decided_by"]
        if row["origin_step_id"]:
            made_by += f"  (via {row['origin_step_id']}: {row['origin_step_name'] or '—'})"
        else:
            made_by += "  (no producing step recorded)"
    else:
        made_by = "— (no producing step recorded)"
    print(f"      Made by    {made_by}")

    if row["evidence_id"]:
        evidence = row["evidence_id"]
        if row["evidence_summary"]:
            evidence += f" — {row['evidence_summary']}"
        print(f"      Evidence   {evidence}")
        print("      Grounding  VERIFIED ✓")
    else:
        print("      Evidence   — (none)")
        print("      Grounding  ⚠ UNVERIFIABLE — no evidence recorded for this decision")

    if row["superseded_by"]:
        if at:
            print(
                f"      ⚠ NOTE: as of today, {row['decision']} is superseded by "
                f"{row['superseded_by']}."
            )
        else:
            print(
                f"      ⚠ NOTE: {row['decision']} has since been superseded by "
                f"{row['superseded_by']}"
            )
            print("               This step acted on a decision that is now stale.")

    temporal = row.get("temporal")
    if temporal:
        status = temporal["status"]
        if status == "CURRENT_AT_TIME":
            print(
                f"      At {temporal['at']}  CURRENT_AT_TIME — "
                f"{row['decision']} was the head; no newer decision existed yet."
            )
        elif status == "STALE_AT_TIME":
            print(
                f"      At {temporal['at']}  STALE_AT_TIME — superseded by "
                f"{temporal['current_decision']} on {temporal['superseded_at']}."
            )
        else:
            print(
                f"      At {temporal['at']}  NOT_YET_MADE — "
                f"{row['decision']} was made on {row['decision_made_at']}."
            )


def _render_trace_verbose(step, rows):
    print()
    print("--- verbose ---")
    step_label = step["id"]
    if step["name"]:
        step_label += f" ({step['name']})"
    print(f"Step:            {step_label}")

    run = "—"
    if step["run_id"]:
        run = step["run_id"]
        if step["run_started"]:
            run += f" ({step['run_started']})"
    print(f"Run:             {run}")
    print(f"Decisions used:  {len(rows)}")

    for row in rows:
        print(f"  {row['decision']}:")
        origin = "—"
        if row["origin_step_id"]:
            origin = row["origin_step_id"]
            if row["origin_step_name"]:
                origin += f" ({row['origin_step_name']})"
        print(f"    Producing step:  {origin}")

        producing_run = "—"
        if row["producing_run_id"]:
            producing_run = row["producing_run_id"]
            if row["producing_run_started"]:
                producing_run += f" ({row['producing_run_started']})"
        print(f"    Producing run:   {producing_run}")
        print(f"    Evidence read:   {row['read_evidence_id'] or '—'}")
        print(f"    Agent:           {row['decided_by'] or '—'}")
        if row["based_on_evidence_id"]:
            print(
                f"    BASED_ON edge:   {row['based_on_evidence_id']} "
                "(direct grounding confirmed)"
            )
        else:
            print("    BASED_ON edge:   —")


def _render_handoff(step, rows, path, at=None, json_output=False):
    unverifiable = sum(1 for row in rows if row["unverifiable"])
    stale_now = sum(1 for row in rows if row["superseded_by"])
    stale_at = sum(
        1 for row in rows
        if (row.get("temporal") or {}).get("status") == "STALE_AT_TIME"
    )

    if json_output:
        print(
            json.dumps(
                {
                    "step": step,
                    "summary": {
                        "decisions": len(rows),
                        "unverifiable": unverifiable,
                        "stale_now": stale_now,
                        "stale_at": stale_at if at else None,
                        "at": at,
                    },
                    "decisions": rows,
                    "path": path,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    header = f"HANDOFF {step['id']}"
    if step["name"]:
        header += f" ({step['name']})"
    print(header)
    run = step.get("run_id") or "—"
    if step.get("run_started"):
        run += f" ({step['run_started']})"
    print(f"Run:       {run}")
    print(
        f"Decisions: {len(rows)} · {stale_now} stale now · "
        f"{unverifiable} unverifiable"
    )
    if at:
        print(f"At {at}:   {stale_at} stale on that date")
    print()

    for row in rows:
        line = f"  {row['decision']} — {row['what_was_decided']}"
        print(line)
        evidence = row.get("evidence_id") or "none"
        print(f"    evidence: {evidence}")
        if at and row.get("temporal"):
            print(
                f"    at {at}: {row['temporal']['status']}"
            )
        if row.get("superseded_by"):
            print(
                f"    now: STALE → {row['superseded_by']}; "
                f"act on {row['superseded_by']}"
            )

    if not rows:
        print("  No decisions used by this step.")
    print()
    print(f"Graph path: {len(path)} edges")
    if stale_now or unverifiable:
        print("Next: resolve the stale or unverifiable items before continuing.")
    else:
        print("Ready: all decisions are current and grounded.")
    return 0


def _render_trace(
    step,
    rows,
    verbose=False,
    at=None,
    json_output=False,
    handoff=False,
    fail_on_unverifiable=False,
):
    header = f"Provenance trace for {step['id']}"
    if step["name"]:
        header += f" ({step['name']})"

    unverifiable = sum(1 for row in rows if row["unverifiable"])
    path = trace_path(step["id"], rows)

    if handoff:
        _render_handoff(step, rows, path, at=at, json_output=json_output)
        return 3 if fail_on_unverifiable and unverifiable else 0

    if json_output:
        payload = {
            "step": step,
            "decisions": rows,
            "path": path,
            "summary": {
                "decisions": len(rows),
                "unverifiable": unverifiable,
                "at": at,
            },
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 3 if fail_on_unverifiable and unverifiable else 0

    print(SEPARATOR)
    print(header)
    print(SEPARATOR)
    if at:
        print(f"Temporal view: {at} (decision state on that date)")
    print()

    if not rows:
        print("  No decisions used by this step.")
    else:
        for index, row in enumerate(rows, start=1):
            _render_trace_row(index, row, at=at)
            if index != len(rows):
                print()

    print()
    print(SEPARATOR)
    print(f"{len(rows)} decision(s) traced. {unverifiable} unverifiable.")

    if at:
        current = sum(
            1 for row in rows
            if row.get("temporal", {}).get("status") == "CURRENT_AT_TIME"
        )
        stale = sum(
            1 for row in rows
            if row.get("temporal", {}).get("status") == "STALE_AT_TIME"
        )
        future = sum(
            1 for row in rows
            if row.get("temporal", {}).get("status") == "NOT_YET_MADE"
        )
        print(
            f"At {at}: {current} current, {stale} stale, "
            f"{future} not yet made."
        )

    if unverifiable:
        print()
        print("Note: Ward reports coverage gaps honestly. An unverifiable decision")
        print("      means no evidence was recorded — not that the decision was wrong.")

    if verbose:
        _render_trace_verbose(step, rows)

    return 3 if fail_on_unverifiable and unverifiable else 0


def _run_viz(store):
    from .visualize import generate_viz

    return generate_viz(store)


def _run_dashboard(store, port, open_browser):
    from .dashboard_server import serve

    return serve(store, port=port, open_browser=open_browser)


def main(argv=None):
    _reconfigure_streams()
    args = list(sys.argv[1:] if argv is None else argv)

    verbose = False
    if "--verbose" in args:
        verbose = True
        args = [arg for arg in args if arg != "--verbose"]

    json_output = False
    if "--json" in args:
        json_output = True
        args = [arg for arg in args if arg != "--json"]

    fail_on_stale = "--fail-on-stale" in args
    if fail_on_stale:
        args = [arg for arg in args if arg != "--fail-on-stale"]

    fail_on_unverifiable = "--fail-on-unverifiable" in args
    if fail_on_unverifiable:
        args = [arg for arg in args if arg != "--fail-on-unverifiable"]

    handoff = "--handoff" in args
    if handoff:
        args = [arg for arg in args if arg != "--handoff"]

    manifest_path = None
    if "--manifest" in args:
        index = args.index("--manifest")
        if index + 1 >= len(args):
            print("ERROR: --manifest requires a file path", file=sys.stderr)
            return 1
        manifest_path = args[index + 1]
        del args[index : index + 2]

    at = None
    if "--at" in args:
        index = args.index("--at")
        if index + 1 >= len(args):
            print("ERROR: --at requires a date in YYYY-MM-DD form", file=sys.stderr)
            return 1
        at = args[index + 1]
        try:
            date.fromisoformat(at)
        except ValueError:
            print(
                f"ERROR: invalid --at date '{at}'. Use YYYY-MM-DD.",
                file=sys.stderr,
            )
            return 1
        del args[index : index + 2]

    report_path = None
    if "--report" in args:
        index = args.index("--report")
        if index + 1 >= len(args):
            print("ERROR: --report requires a file path", file=sys.stderr)
            return 1
        report_path = args[index + 1]
        del args[index : index + 2]

    dashboard_port = 8500
    dashboard_port_given = "--port" in args
    if dashboard_port_given:
        index = args.index("--port")
        if index + 1 >= len(args):
            print("ERROR: --port requires a number", file=sys.stderr)
            return 1
        try:
            dashboard_port = int(args[index + 1])
        except ValueError:
            print("ERROR: --port must be an integer", file=sys.stderr)
            return 1
        if not 0 <= dashboard_port <= 65535:
            print("ERROR: --port must be between 0 and 65535", file=sys.stderr)
            return 1
        del args[index : index + 2]

    open_browser = "--open" in args
    if open_browser:
        args = [arg for arg in args if arg != "--open"]

    if "--help" in args or "-h" in args:
        _print_usage(sys.stdout)
        return 0

    store, args = _extract_store(args)
    if store is None:
        print("ERROR: --store requires a path", file=sys.stderr)
        return 1

    if not args:
        _print_usage(sys.stdout)
        return 1

    command = args[0]
    if command not in ("check", "trace", "viz", "dashboard"):
        print(f"ERROR: Unknown command '{command}'", file=sys.stderr)
        _print_usage(sys.stderr)
        return 1

    if manifest_path is not None and command != "check":
        print("ERROR: --manifest is check-only.", file=sys.stderr)
        return 1

    if report_path is not None and command != "trace":
        print("ERROR: --report is trace-only.", file=sys.stderr)
        return 1

    if dashboard_port_given and command != "dashboard":
        print("ERROR: --port is dashboard-only.", file=sys.stderr)
        return 1

    if open_browser and command != "dashboard":
        print("ERROR: --open is dashboard-only.", file=sys.stderr)
        return 1

    if command == "dashboard":
        if len(args) > 1:
            print("ERROR: dashboard takes no id.", file=sys.stderr)
            _print_usage(sys.stderr)
            return 1
        if at:
            print("ERROR: --at is only supported by trace.", file=sys.stderr)
            return 1
        if json_output or verbose or fail_on_stale or fail_on_unverifiable or handoff or manifest_path or report_path:
            print("ERROR: policy/render flags are not supported by dashboard.", file=sys.stderr)
            return 1
        return _run_dashboard(store, dashboard_port, open_browser)

    if command == "viz":
        if len(args) > 1:
            print("ERROR: viz takes no id.", file=sys.stderr)
            _print_usage(sys.stderr)
            return 1
        if at:
            print("ERROR: --at is only supported by trace.", file=sys.stderr)
            return 1
        if json_output:
            print("ERROR: --json is not supported by viz.", file=sys.stderr)
            return 1
        if fail_on_stale or fail_on_unverifiable or handoff or manifest_path:
            print("ERROR: policy flags are not supported by viz.", file=sys.stderr)
            return 1
        return _run_viz(store)

    if command == "check" and manifest_path is not None:
        if len(args) > 1:
            print("ERROR: --manifest takes no id.", file=sys.stderr)
            return 1
        if at:
            print("ERROR: --at is only supported by trace.", file=sys.stderr)
            return 1
        if handoff or fail_on_unverifiable:
            print("ERROR: --handoff/--fail-on-unverifiable are trace-only.", file=sys.stderr)
            return 1
        try:
            ids = _read_manifest(manifest_path)
        except Exception as exc:
            print(f"ERROR: could not read manifest: {exc}", file=sys.stderr)
            return 1
        conn, code = _open_store(store)
        if conn is None:
            return code
        try:
            results = [ward_check(conn, decision_id) for decision_id in ids]
            return _render_manifest(
                results,
                json_output=json_output,
                fail_on_stale=fail_on_stale,
            )
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        finally:
            _close(conn)

    if command == "check" and len(args) >= 2 and args[1] in (
        "--list",
        "--stale",
        "--coverage",
    ):
        if len(args) > 2:
            print(
                "ERROR: check --list/--stale/--coverage takes no id.",
                file=sys.stderr,
            )
            _print_usage(sys.stderr)
            return 1
        if at:
            print("ERROR: --at is only supported by trace.", file=sys.stderr)
            return 1
        if handoff or fail_on_unverifiable:
            print("ERROR: --handoff/--fail-on-unverifiable are trace-only.", file=sys.stderr)
            return 1
        conn, code = _open_store(store)
        if conn is None:
            return code
        try:
            if args[1] == "--list":
                if fail_on_stale:
                    print("ERROR: --fail-on-stale is not supported by --list.", file=sys.stderr)
                    return 1
                _render_list(list_decisions(conn), json_output=json_output)
                return 0
            if args[1] == "--stale":
                return _render_stale(
                    list_stale(conn),
                    json_output=json_output,
                    fail_on_stale=fail_on_stale,
                )
            return _render_coverage(
                coverage_report(conn),
                json_output=json_output,
                fail_on_stale=fail_on_stale,
            )
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        finally:
            _close(conn)

    if len(args) < 2:
        print(f"ERROR: Missing <id> for '{command}'", file=sys.stderr)
        _print_usage(sys.stderr)
        return 1
    if len(args) > 2:
        print("ERROR: Too many arguments.", file=sys.stderr)
        _print_usage(sys.stderr)
        return 1

    if command == "check" and (handoff or fail_on_unverifiable):
        print("ERROR: --handoff/--fail-on-unverifiable are trace-only.", file=sys.stderr)
        return 1
    if report_path is not None and (json_output or handoff or verbose):
        print("ERROR: --report cannot be combined with --json/--handoff/--verbose.", file=sys.stderr)
        return 1
    if command == "trace" and fail_on_stale:
        print("ERROR: --fail-on-stale is check-only.", file=sys.stderr)
        return 1

    identifier = args[1]
    conn, code = _open_store(store)
    if conn is None:
        return code

    try:
        if command == "check":
            if at:
                print("ERROR: --at is only supported by trace.", file=sys.stderr)
                return 1
            return _render_check(
                ward_check(conn, identifier),
                verbose=verbose,
                json_output=json_output,
                fail_on_stale=fail_on_stale,
            )

        step = get_step(conn, identifier)
        if step is None:
            if json_output:
                print(
                    json.dumps(
                        {"error": f"Step '{identifier}' not found in store."},
                        ensure_ascii=False,
                    ),
                    file=sys.stderr,
                )
            else:
                print(f"ERROR: Step '{identifier}' not found in store.", file=sys.stderr)
                print("Expected a Step ID such as step-3.", file=sys.stderr)
            return 2

        rows = ward_trace(conn, identifier, at=at)
        if report_path is not None:
            from .report import build_report

            try:
                Path(report_path).write_text(
                    build_report(step, rows, at=at), encoding="utf-8"
                )
            except OSError as exc:
                print(f"ERROR: could not write report: {exc}", file=sys.stderr)
                return 1
            print(f"Report written: {report_path}")
            unverifiable = sum(1 for row in rows if row["unverifiable"])
            return 3 if fail_on_unverifiable and unverifiable else 0
        return _render_trace(
            step,
            rows,
            verbose=verbose,
            at=at,
            json_output=json_output,
            handoff=handoff,
            fail_on_unverifiable=fail_on_unverifiable,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        _close(conn)
