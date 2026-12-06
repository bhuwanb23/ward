"""Ward demo: check dec-1 before acting, then call the current endpoint."""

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
sys.path.insert(0, str(ROOT))

import relate  # noqa: E402
from ward.check import ward_check  # noqa: E402

STORE = ROOT / "ward.rl"
STUB_URL = "http://localhost:8410"


def endpoint_from_summary(summary):
    match = re.search(r"/api/v\d+/charge", summary or "")
    return match.group(0) if match else None


def main():
    print("=== WARD DEMO (with graph guard) ===")
    print("Agent about to write payment integration...")
    print("Calling ward check on decision dec-1 before acting...")

    if not STORE.exists():
        print(f"ERROR: {STORE} not found. Run 'python build_store.py' first.", file=sys.stderr)
        return 1

    conn = relate.connect(str(STORE), read_only=True)
    try:
        result = ward_check(conn, "dec-1")
    finally:
        try:
            conn.close()
        except Exception:
            pass

    status = result["status"]
    if status == "STALE":
        print("⚠ WARD: dec-1 is STALE")
        print(f"   Superseded by: {result['current_decision']}")
        print(f"   Current decision: {result['current_summary']}")
        print(f"   Hops behind: {result['hops_behind']}")
        endpoint = endpoint_from_summary(result["current_summary"])
        if not endpoint:
            print(
                "ERROR: could not extract an endpoint from the current decision.",
                file=sys.stderr,
            )
            return 1
        print(f"Agent redirecting to current decision: {result['current_decision']}")
    elif status == "CURRENT":
        print("✓ WARD: dec-1 is CURRENT. Proceeding.")
        endpoint = "/api/v1/charge"
    else:
        print(
            f"ERROR: {result.get('message', 'decision not found')}. Agent halting.",
            file=sys.stderr,
        )
        return 1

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

    if response.status_code == 200:
        print("RESULT: Payment call SUCCEEDED.")
        print("Ward detected that dec-1 was superseded.")
        print("Agent acted on dec-2 instead.")
        print("Same scenario. Same agent. Different outcome.")
        return 0

    print(f"RESULT: Unexpected response {response.status_code}.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
