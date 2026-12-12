"""Read-only MCP server for Ward's two operations.

The server speaks MCP over stdio. It exposes exactly the existing operations:

    ward_check(decision_id)
    ward_trace(step_id, at?)

No third operation, no writer, no network listener. Run it with:

    python -m ward.mcp_server
    python -m ward.mcp_server --store path/to/ward.rl

A coding agent starts this process as an MCP tool server. All protocol
messages go to stdout; human-readable diagnostics go to stderr.
"""

import json
import os
import sys
from datetime import date
from pathlib import Path

import relate

from .check import list_decisions, ward_check
from .trace import get_step, trace_path, ward_trace

SERVER_NAME = "ward"
SERVER_VERSION = "0.2.0"
PROTOCOL_VERSION = "2024-11-05"
SUPPORTED_PROTOCOLS = {"2024-11-05", "2025-03-26", "2025-06-18"}
DEFAULT_STORE = "ward.rl"

SCHEMA_TEXT = """Ward graph schema (read-only)

Nodes:
  Task, Run, Step, Agent, Evidence, Decision

Relationships:
  Task -HAS_RUN-> Run
  Run -HAS_STEP-> Step
  Agent -PERFORMED-> Step
  Step -READ-> Evidence
  Step -PRODUCED-> Decision
  Step -USED_DECISION-> Decision
  Decision -BASED_ON-> Evidence
  Decision -SUPERSEDES-> Decision  (newer -> older)

Rule: a decision is current when it has no incoming SUPERSEDES edge.
"""

RESOURCES = [
    {
        "uri": "ward://decisions",
        "name": "Ward decisions",
        "description": "Every decision in the open store, with status and summary.",
        "mimeType": "application/json",
    },
    {
        "uri": "ward://schema",
        "name": "Ward graph schema",
        "description": "Node labels, relationship types, and the SUPERSEDES direction.",
        "mimeType": "text/plain",
    },
]

PROMPTS = [
    {
        "name": "check-before-edit",
        "description": (
            "Ask Ward whether a shared decision is still current before acting."
        ),
        "arguments": [
            {
                "name": "decision_id",
                "description": "Decision ID such as dec-1.",
                "required": True,
            }
        ],
    },
    {
        "name": "handoff-after-step",
        "description": (
            "Build a compact handoff brief after a step so the next agent can continue."
        ),
        "arguments": [
            {
                "name": "step_id",
                "description": "Step ID such as step-3.",
                "required": True,
            }
        ],
    },
]

TOOLS = [
    {
        "name": "ward_check",
        "description": (
            "Check whether a shared decision is still current before acting on it. "
            "Returns STALE, CURRENT, or NOT_FOUND, plus an action: "
            "proceed, redirect, or stop."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "decision_id": {
                    "type": "string",
                    "description": "Decision ID such as dec-1.",
                }
            },
            "required": ["decision_id"],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "Ward check",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "ward_trace",
        "description": (
            "Reconstruct the provenance of a step: the decisions it used, the "
            "agents and evidence behind them, and any unverifiable gaps. "
            "Use the optional at date to ask whether the belief was justified then."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "step_id": {
                    "type": "string",
                    "description": "Step ID such as step-3.",
                },
                "at": {
                    "type": "string",
                    "description": "Optional YYYY-MM-DD date for time-travel provenance.",
                },
            },
            "required": ["step_id"],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "Ward trace",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
]


def _reconfigure_streams():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _error(message, code=-32602):
    return {"code": code, "message": message}


def _content(payload, is_error=False):
    if isinstance(payload, str):
        text = payload
    else:
        text = json.dumps(payload, ensure_ascii=False)
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


def _open_store(store):
    path = Path(store)
    if not path.exists():
        raise FileNotFoundError(f"Store '{store}' not found.")
    return relate.connect(str(path), read_only=True)


def _check(store, arguments):
    decision_id = arguments.get("decision_id")
    if not isinstance(decision_id, str) or not decision_id:
        return _content("ward_check requires a non-empty decision_id", True)
    conn = _open_store(store)
    try:
        return _content(ward_check(conn, decision_id))
    finally:
        conn.close()


def _trace(store, arguments):
    step_id = arguments.get("step_id")
    if not isinstance(step_id, str) or not step_id:
        return _content("ward_trace requires a non-empty step_id", True)
    at = arguments.get("at")
    if at is not None:
        if not isinstance(at, str):
            return _content("at must be a YYYY-MM-DD string", True)
        try:
            date.fromisoformat(at)
        except ValueError:
            return _content(f"invalid at date '{at}'. Use YYYY-MM-DD.", True)

    conn = _open_store(store)
    try:
        step = get_step(conn, step_id)
        if step is None:
            return _content(f"Step '{step_id}' not found in store.", True)
        rows = ward_trace(conn, step_id, at=at)
        return _content(
            {
                "step": step,
                "decisions": rows,
                "path": trace_path(step_id, rows),
                "summary": {
                    "decisions": len(rows),
                    "unverifiable": sum(1 for row in rows if row["unverifiable"]),
                    "at": at,
                },
            }
        )
    finally:
        conn.close()


def _call_tool(store, name, arguments):
    if name == "ward_check":
        return _check(store, arguments)
    if name == "ward_trace":
        return _trace(store, arguments)
    return _content(f"Unknown tool: {name}", True)


def handle(request, store):
    """Handle one JSON-RPC request object. Return a response, or None."""
    method = request.get("method")
    request_id = request.get("id")

    if method == "initialize":
        params = request.get("params") or {}
        requested = params.get("protocolVersion")
        protocol = requested if requested in SUPPORTED_PROTOCOLS else PROTOCOL_VERSION
        return {
            "protocolVersion": protocol,
            "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": (
                "Call ward_check before relying on a shared decision. "
                "Call ward_trace after a step to reconstruct what it believed. "
                "Read ward://decisions and ward://schema for read-only context."
            ),
        }

    if method in ("notifications/initialized", "notifications/cancelled"):
        return None

    if method == "ping":
        return {}

    if method == "tools/list":
        return {"tools": TOOLS}

    if method == "resources/list":
        return {"resources": RESOURCES}

    if method == "resources/read":
        params = request.get("params") or {}
        uri = params.get("uri")
        if uri == "ward://schema":
            return {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "text/plain",
                        "text": SCHEMA_TEXT,
                    }
                ]
            }
        if uri == "ward://decisions":
            conn = _open_store(store)
            try:
                decisions = list_decisions(conn)
            finally:
                conn.close()
            return {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(decisions, ensure_ascii=False),
                    }
                ]
            }
        raise ValueError(f"Unknown resource: {uri}")

    if method == "prompts/list":
        return {"prompts": PROMPTS}

    if method == "prompts/get":
        params = request.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise ValueError("prompt arguments must be an object")
        if name == "check-before-edit":
            decision_id = arguments.get("decision_id", "the decision")
            text = (
                f"Before you rely on {decision_id}, call ward_check with that ID. "
                "If the result is STALE, use current_decision and do not use the old one. "
                "If it is NOT_FOUND, stop and ask for the correct ID."
            )
            description = "Check a decision before acting."
        elif name == "handoff-after-step":
            step_id = arguments.get("step_id", "the completed step")
            text = (
                f"Call ward_trace for {step_id}. "
                "Report the decisions, evidence, stale items, and unverifiable gaps "
                "to the next agent before it continues."
            )
            description = "Prepare a provenance handoff."
        else:
            raise ValueError(f"Unknown prompt: {name}")
        return {
            "description": description,
            "messages": [
                {"role": "user", "content": {"type": "text", "text": text}}
            ],
        }

    if method == "tools/call":
        params = request.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return _content("arguments must be an object", True)
        return _call_tool(store, name, arguments)

    raise ValueError(f"Method not found: {method}")


def main(argv=None):
    _reconfigure_streams()
    args = list(sys.argv[1:] if argv is None else argv)

    store = os.environ.get("WARD_STORE", DEFAULT_STORE)
    if "--store" in args:
        index = args.index("--store")
        if index + 1 >= len(args):
            print("ERROR: --store requires a path", file=sys.stderr)
            return 1
        store = args[index + 1]
        del args[index : index + 2]

    if args and args[0] in ("--help", "-h"):
        print(
            "Usage: python -m ward.mcp_server [--store PATH]\n"
            "Read-only MCP server exposing ward_check and ward_trace over stdio.",
            file=sys.stderr,
        )
        return 0
    if args:
        print(f"ERROR: unknown argument {args[0]}", file=sys.stderr)
        return 1

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": _error("Invalid JSON", code=-32700),
            }
            print(json.dumps(response, ensure_ascii=False), flush=True)
            continue

        if not isinstance(request, dict):
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": _error("Request must be an object"),
            }
            print(json.dumps(response, ensure_ascii=False), flush=True)
            continue

        request_id = request.get("id")
        try:
            result = handle(request, store)
        except Exception as exc:
            if request_id is None:
                continue
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": _error(str(exc)),
            }
            print(json.dumps(response, ensure_ascii=False), flush=True)
            continue

        if result is None:
            continue
        response = {"jsonrpc": "2.0", "id": request_id, "result": result}
        print(json.dumps(response, ensure_ascii=False), flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
