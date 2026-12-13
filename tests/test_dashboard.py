"""Dashboard server tests — graph payload, endpoints, read-only behaviour."""

import json
import threading
import urllib.error
import urllib.request

import pytest
import relate

from ward.dashboard_server import graph_data, make_server, trace_data
from ward.schema import create_schema
from ward.seed import seed


@pytest.fixture()
def conn():
    db = relate.connect(":memory:")
    create_schema(db)
    seed(db, store=":memory:")
    yield db
    db.close()


@pytest.fixture()
def base_url(conn):
    # Endpoint tests need a file store because the server opens its own
    # read-only connection; :memory: stores are per-connection.
    server = make_server("ward.rl", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def _get(base, path):
    with urllib.request.urlopen(base + path, timeout=10) as response:
        return response.status, response.headers.get_content_type(), response.read().decode("utf-8")


def test_graph_data_flags_stale_and_unverified(conn):
    data = graph_data(conn)
    assert len(data["nodes"]) == 15
    assert len(data["edges"]) == 20
    assert data["coverage"]["stale"] == 1
    assert data["coverage"]["unverified"] == 1
    by_id = {node["id"]: node for node in data["nodes"]}
    assert by_id["dec-1"]["stale"] is True
    assert by_id["dec-3"]["unverified"] is True
    assert by_id["dec-2"]["stale"] is False


def test_trace_data_mirrors_cli_payload(conn):
    payload = trace_data(conn, "step-3")
    assert payload["summary"] == {
        "decisions": 1,
        "unverifiable": 0,
        "stale_now": 1,
        "at": None,
    }
    assert trace_data(conn, "step-999") is None


def test_dashboard_serves_page(base_url):
    status, content_type, body = _get(base_url, "/")
    assert status == 200
    assert "text/html" in content_type
    assert "ward check" in body


def test_dashboard_graph_endpoint(base_url):
    status, _, body = _get(base_url, "/api/graph")
    assert status == 200
    payload = json.loads(body)
    assert payload["coverage"]["decisions"] == 3


def test_dashboard_check_endpoint(base_url):
    _, _, body = _get(base_url, "/api/check?id=dec-1")
    payload = json.loads(body)
    assert payload["status"] == "STALE"
    assert payload["current_decision"] == "dec-2"


def test_dashboard_trace_endpoint(base_url):
    _, _, body = _get(base_url, "/api/trace?step=step-4")
    payload = json.loads(body)
    assert payload["summary"]["unverifiable"] == 1


def test_dashboard_report_endpoint(base_url):
    status, content_type, body = _get(base_url, "/api/report?step=step-3")
    assert status == 200
    assert "text/html" in content_type
    assert "Trace for step-3" in body


def test_dashboard_unknown_path_is_404(base_url):
    with pytest.raises(urllib.error.HTTPError) as caught:
        _get(base_url, "/nope")
    assert caught.value.code == 404


def test_dashboard_check_without_id_is_400(base_url):
    with pytest.raises(urllib.error.HTTPError) as caught:
        _get(base_url, "/api/check")
    assert caught.value.code == 400
