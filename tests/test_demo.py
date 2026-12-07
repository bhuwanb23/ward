"""Integration test: the stub API and the real 410 → 200 demo scripts."""

import socket
import subprocess
import sys
import threading
from http.server import HTTPServer
from pathlib import Path

import pytest
import requests

from stub.server import PaymentHandler

ROOT = Path(__file__).resolve().parents[1]
PORT = 8410


@pytest.fixture(scope="module")
def stub_server():
    # Skip rather than fail if the demo port is already in use.
    probe = socket.socket()
    try:
        probe.bind(("127.0.0.1", PORT))
    except OSError:
        pytest.skip(f"port {PORT} is already in use")
    finally:
        probe.close()

    HTTPServer.allow_reuse_address = True
    server = HTTPServer(("127.0.0.1", PORT), PaymentHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def test_stub_endpoints(stub_server):
    v1 = requests.post(f"http://localhost:{PORT}/api/v1/charge", json={}, timeout=5)
    assert v1.status_code == 410
    assert v1.json()["error"] == "Gone"

    v2 = requests.post(f"http://localhost:{PORT}/api/v2/charge", json={}, timeout=5)
    assert v2.status_code == 200
    assert v2.json()["status"] == "success"

    missing = requests.post(f"http://localhost:{PORT}/unknown", json={}, timeout=5)
    assert missing.status_code == 404


def test_baseline_ships_stale_v1_and_fails(stub_server):
    result = subprocess.run(
        [sys.executable, "demo/run_baseline.py"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30,
    )
    assert result.returncode == 0
    assert "410 Gone" in result.stdout
    assert "FAILED" in result.stdout


def test_ward_run_guards_and_succeeds(stub_server):
    result = subprocess.run(
        [sys.executable, "demo/run_ward.py"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30,
    )
    assert result.returncode == 0
    assert "STALE" in result.stdout
    assert "dec-2" in result.stdout
    assert "200 OK" in result.stdout
    assert "SUCCEEDED" in result.stdout
