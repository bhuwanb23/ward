"""Local read-only dashboard server for Ward.

Serves the static dashboard in ``dashboard/`` and a small JSON API. The API
reuses the same ``ward_check`` and ``ward_trace`` functions as the CLI and
MCP server, so the page can never disagree with the terminal output.

    python -m ward dashboard
    python -m ward dashboard --port 9000 --open

The server binds to 127.0.0.1 only. Every request opens the store with
``read_only=True``. The store is never written.
"""

import json
import sys
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import relate

from .check import coverage_report, ward_check
from .report import build_report
from .trace import get_step, trace_path, ward_trace

DASHBOARD_DIR = Path(__file__).resolve().parent.parent / "dashboard"
DEFAULT_STORE = "ward.rl"
HOST = "127.0.0.1"
DEFAULT_PORT = 8500

NODES_QUERY = """
MATCH (n)
RETURN labels(n)[0] AS label,
       n.id AS id,
       n.name AS name,
       n.summary AS summary,
       n.status AS status,
       n.started AS started,
       n.label AS run_label,
       n.display_name AS display_name,
       n.role AS role,
       n.made_at AS made_at,
       n.recorded_at AS recorded_at,
       n.source AS source,
       n.description AS description
ORDER BY label, id
"""

EDGES_QUERY = """
MATCH (a)-[r]->(b)
RETURN a.id AS source, b.id AS target, type(r) AS type
ORDER BY source, target, type
"""

_STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


def _reconfigure_streams():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def graph_data(conn):
    """Return nodes and edges, flagged with stale and unverified decisions."""
    coverage = coverage_report(conn)
    stale_ids = {row["decision_id"] for row in coverage["stale_decisions"]}
    unverified_ids = {row["id"] for row in coverage["unverified_decisions"]}

    nodes = []
    for row in conn.execute(NODES_QUERY):
        node = {
            "label": row["label"],
            "id": row["id"],
            "name": row["name"],
            "summary": row["summary"],
            "status": row["status"],
            "started": row["started"],
            "run_label": row["run_label"],
            "display_name": row["display_name"],
            "role": row["role"],
            "made_at": row["made_at"],
            "recorded_at": row["recorded_at"],
            "source": row["source"],
            "description": row["description"],
            "stale": row["id"] in stale_ids,
            "unverified": row["id"] in unverified_ids,
        }
        nodes.append(node)

    edges = [
        {"source": row["source"], "target": row["target"], "type": row["type"]}
        for row in conn.execute(EDGES_QUERY)
    ]
    return {
        "nodes": nodes,
        "edges": edges,
        "coverage": coverage,
        "store": DEFAULT_STORE,
    }


def trace_data(conn, step_id, at=None):
    """Mirror the MCP trace payload: step, decisions, citation path, summary."""
    step = get_step(conn, step_id)
    if step is None:
        return None
    rows = ward_trace(conn, step_id, at=at)
    return {
        "step": step,
        "decisions": rows,
        "path": trace_path(step_id, rows),
        "summary": {
            "decisions": len(rows),
            "unverifiable": sum(1 for row in rows if row["unverifiable"]),
            "stale_now": sum(1 for row in rows if row["superseded_by"]),
            "at": at,
        },
    }


def make_handler(store):
    """Build a request handler class bound to one store path."""

    class DashboardHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def _send(self, status, body, content_type):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status, payload):
            self._send(
                status,
                json.dumps(payload, ensure_ascii=False),
                "application/json; charset=utf-8",
            )

        def _connect(self):
            return relate.connect(store, read_only=True)

        def _fail(self, message):
            self._send_json(400, {"error": message})

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path
            query = {key: values[0] for key, values in parse_qs(parsed.query).items()}

            if path in _STATIC_FILES:
                filename, content_type = _STATIC_FILES[path]
                target = DASHBOARD_DIR / filename
                if not target.exists():
                    self._send_json(404, {"error": "dashboard file missing"})
                    return
                self._send(200, target.read_bytes(), content_type)
                return

            if path == "/api/graph":
                conn = self._connect()
                try:
                    self._send_json(200, graph_data(conn))
                except Exception as exc:
                    self._send_json(500, {"error": str(exc)})
                finally:
                    conn.close()
                return

            if path == "/api/coverage":
                conn = self._connect()
                try:
                    self._send_json(200, coverage_report(conn))
                except Exception as exc:
                    self._send_json(500, {"error": str(exc)})
                finally:
                    conn.close()
                return

            if path == "/api/check":
                decision_id = query.get("id", "").strip()
                if not decision_id:
                    self._fail("check requires an id, for example /api/check?id=dec-1")
                    return
                conn = self._connect()
                try:
                    self._send_json(200, ward_check(conn, decision_id))
                except Exception as exc:
                    self._send_json(500, {"error": str(exc)})
                finally:
                    conn.close()
                return

            if path in ("/api/trace", "/api/report"):
                step_id = query.get("step", "").strip()
                at = query.get("at", "").strip() or None
                if not step_id:
                    self._fail("trace requires a step, for example step-3")
                    return
                if at:
                    try:
                        date.fromisoformat(at)
                    except ValueError:
                        self._fail("at must use YYYY-MM-DD")
                        return
                conn = self._connect()
                try:
                    payload = trace_data(conn, step_id, at=at)
                    if payload is None:
                        self._send_json(
                            404, {"error": f"Step '{step_id}' not found in store."}
                        )
                        return
                    if path == "/api/report":
                        html = build_report(
                            payload["step"], payload["decisions"], at=at
                        )
                        self._send(200, html, "text/html; charset=utf-8")
                        return
                    self._send_json(200, payload)
                except Exception as exc:
                    self._send_json(500, {"error": str(exc)})
                finally:
                    conn.close()
                return

            self._send_json(404, {"error": f"Unknown path: {path}"})

    return DashboardHandler


def make_server(store=DEFAULT_STORE, port=DEFAULT_PORT):
    """Create (but do not start) the dashboard HTTP server."""
    server = ThreadingHTTPServer((HOST, port), make_handler(store))
    server.daemon_threads = True
    return server


def serve(store=DEFAULT_STORE, port=DEFAULT_PORT, open_browser=False):
    """Run the dashboard until Ctrl+C. Return a process exit code."""
    _reconfigure_streams()
    if not Path(store).exists():
        print(
            f"ERROR: Store '{store}' not found. "
            "Run `python build_store.py` to initialize.",
            file=sys.stderr,
        )
        return 1

    server = make_server(store, port)
    actual_port = server.server_address[1]
    url = f"http://{HOST}:{actual_port}/"
    print(f"[ward] Dashboard reading {store} (read-only)")
    print(f"[ward] Open {url}")
    print("[ward] Stop with Ctrl+C.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[ward] Dashboard stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(serve())
