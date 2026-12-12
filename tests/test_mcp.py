"""MCP protocol tests — initialize, list tools, call both operations."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_mcp(messages):
    payload = "\n".join(json.dumps(message) for message in messages) + "\n"
    result = subprocess.run(
        [sys.executable, "-m", "ward.mcp_server"],
        input=payload,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]


def _by_id(responses, request_id):
    return next(item for item in responses if item.get("id") == request_id)


def test_mcp_initialize_and_tools_list():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ]
    )

    init = _by_id(responses, 1)["result"]
    assert init["serverInfo"]["name"] == "ward"
    assert init["capabilities"]["tools"] == {}
    assert init["capabilities"]["resources"] == {}
    assert init["capabilities"]["prompts"] == {}

    tools = _by_id(responses, 2)["result"]["tools"]
    assert {tool["name"] for tool in tools} == {"ward_check", "ward_trace"}


def test_mcp_check_returns_action_contract():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_check",
                    "arguments": {"decision_id": "dec-1"},
                },
            }
        ]
    )
    result = _by_id(responses, 1)["result"]
    assert result["isError"] is False
    payload = json.loads(result["content"][0]["text"])
    assert payload["status"] == "STALE"
    assert payload["action"] == "redirect"
    assert payload["current_decision"] == "dec-2"


def test_mcp_check_includes_blast_radius():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_check",
                    "arguments": {"decision_id": "dec-1"},
                },
            }
        ]
    )
    payload = json.loads(_by_id(responses, 1)["result"]["content"][0]["text"])
    assert payload["affected_steps_count"] == 1
    assert payload["affected_steps"][0]["id"] == "step-3"


def test_mcp_trace_includes_citation_path():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_trace",
                    "arguments": {"step_id": "step-3"},
                },
            }
        ]
    )
    payload = json.loads(_by_id(responses, 1)["result"]["content"][0]["text"])
    assert any(edge["type"] == "USED_DECISION" for edge in payload["path"])
    assert any(edge["type"] == "BASED_ON" for edge in payload["path"])


def test_mcp_lists_resources_and_reads_schema():
    responses = run_mcp(
        [
            {"jsonrpc": "2.0", "id": 1, "method": "resources/list"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "resources/read",
                "params": {"uri": "ward://schema"},
            },
        ]
    )
    resources = _by_id(responses, 1)["result"]["resources"]
    assert {item["uri"] for item in resources} == {
        "ward://decisions",
        "ward://schema",
    }
    content = _by_id(responses, 2)["result"]["contents"][0]
    assert "SUPERSEDES" in content["text"]
    assert content["mimeType"] == "text/plain"


def test_mcp_reads_decisions_resource():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "resources/read",
                "params": {"uri": "ward://decisions"},
            }
        ]
    )
    content = _by_id(responses, 1)["result"]["contents"][0]
    decisions = json.loads(content["text"])
    assert [row["id"] for row in decisions] == ["dec-1", "dec-2", "dec-3"]


def test_mcp_lists_and_gets_prompts():
    responses = run_mcp(
        [
            {"jsonrpc": "2.0", "id": 1, "method": "prompts/list"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "prompts/get",
                "params": {
                    "name": "check-before-edit",
                    "arguments": {"decision_id": "dec-1"},
                },
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "prompts/get",
                "params": {
                    "name": "handoff-after-step",
                    "arguments": {"step_id": "step-3"},
                },
            },
        ]
    )
    prompts = _by_id(responses, 1)["result"]["prompts"]
    assert {prompt["name"] for prompt in prompts} == {
        "check-before-edit",
        "handoff-after-step",
    }
    check_prompt = _by_id(responses, 2)["result"]["messages"][0]
    assert "dec-1" in check_prompt["content"]["text"]
    handoff_prompt = _by_id(responses, 3)["result"]["messages"][0]
    assert "step-3" in handoff_prompt["content"]["text"]


def test_mcp_unknown_resource_returns_error():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "resources/read",
                "params": {"uri": "ward://nope"},
            }
        ]
    )
    assert "error" in _by_id(responses, 1)
    assert "Unknown resource" in _by_id(responses, 1)["error"]["message"]


def test_mcp_trace_supports_at():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_trace",
                    "arguments": {"step_id": "step-3", "at": "2026-11-20"},
                },
            }
        ]
    )
    result = _by_id(responses, 1)["result"]
    assert result["isError"] is False
    payload = json.loads(result["content"][0]["text"])
    assert payload["summary"]["at"] == "2026-11-20"
    assert payload["decisions"][0]["temporal"]["status"] == "CURRENT_AT_TIME"


def test_mcp_unknown_step_is_a_tool_error():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_trace",
                    "arguments": {"step_id": "step-999"},
                },
            }
        ]
    )
    result = _by_id(responses, 1)["result"]
    assert result["isError"] is True
    assert "not found" in result["content"][0]["text"].lower()


def test_mcp_check_not_found_is_a_stop_result():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_check",
                    "arguments": {"decision_id": "dec-999"},
                },
            }
        ]
    )
    result = _by_id(responses, 1)["result"]
    assert result["isError"] is False
    payload = json.loads(result["content"][0]["text"])
    assert payload["status"] == "NOT_FOUND"
    assert payload["action"] == "stop"


def test_mcp_trace_rejects_invalid_at():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "ward_trace",
                    "arguments": {"step_id": "step-3", "at": "not-a-date"},
                },
            }
        ]
    )
    result = _by_id(responses, 1)["result"]
    assert result["isError"] is True
    assert "invalid at date" in result["content"][0]["text"].lower()


def test_mcp_ping():
    responses = run_mcp([{"jsonrpc": "2.0", "id": 1, "method": "ping"}])
    assert _by_id(responses, 1)["result"] == {}


def test_mcp_unknown_method_returns_jsonrpc_error():
    responses = run_mcp([{"jsonrpc": "2.0", "id": 1, "method": "nope"}])
    response = _by_id(responses, 1)
    assert "error" in response
    assert "Method not found" in response["error"]["message"]


def test_mcp_negotiates_supported_protocol():
    responses = run_mcp(
        [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2025-03-26"},
            }
        ]
    )
    assert _by_id(responses, 1)["result"]["protocolVersion"] == "2025-03-26"
