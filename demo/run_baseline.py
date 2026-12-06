"""Baseline demo: the agent reads only the flat decisions.md and acts on it."""

import json
import re
import sys
from pathlib import Path

import requests

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
DECISIONS_FILE = ROOT / "decisions.md"
STUB_URL = "http://localhost:8410"


def first_api_decision(text):
    """Parse the first decision in the ``## API Version`` section."""
    section = None
    decision = {}
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            section = stripped[3:].strip().lower()
            continue
        if section == "api version":
            match = re.match(r"-\s*(id|summary|status|date):\s*(.+)", stripped)
            if match:
                decision[match.group(1)] = match.group(2).strip()
    return decision


def main():
    print("=== BASELINE DEMO (no Ward) ===")
    print("Agent reads decisions.md to find which API version to use...")

    if not DECISIONS_FILE.exists():
        print(f"ERROR: {DECISIONS_FILE} not found.", file=sys.stderr)
        return 1

    decision = first_api_decision(DECISIONS_FILE.read_text(encoding="utf-8"))
    if not decision:
        print("ERROR: no API Version decision found in decisions.md.", file=sys.stderr)
        return 1

    summary = decision.get("summary", "")
    endpoint_match = re.search(r"/api/v\d+/charge", summary)
    if not endpoint_match:
        print(f"ERROR: no endpoint found in summary: {summary}", file=sys.stderr)
        return 1
    endpoint = endpoint_match.group(0)

    print(f"Found decision: {decision.get('id', '?')}")
    print(f"Summary: {summary}")
    print(f"Status in file: {decision.get('status', '?')}")
    print(f"Agent proceeding with {endpoint}...")

    try:
        response = requests.post(
            STUB_URL + endpoint,
            json={"amount": 9900, "currency": "USD", "agent": "agent-b"},
            timeout=5,
        )
    except requests.exceptions.RequestException as exc:
        print(f"ERROR: could not reach stub server at {STUB_URL}: {exc}", file=sys.stderr)
        print("Start it with: python stub/server.py", file=sys.stderr)
        return 1

    print(f"HTTP Response: {response.status_code} {response.reason}")
    try:
        print(f"Body: {json.dumps(response.json())}")
    except ValueError:
        print(f"Body: {response.text}")

    if response.status_code == 410:
        print("RESULT: Payment call FAILED. The endpoint is deprecated.")
        print("decisions.md said dec-1 was current.")
        print("The file was never updated when dec-2 superseded dec-1.")
        print("The agent had no way to know.")
        return 0

    print(
        f"RESULT: Unexpected response {response.status_code}. "
        "The baseline was expected to fail with 410."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
