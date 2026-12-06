"""Stub payment API for the Ward demo.

    POST /api/v1/charge -> 410 Gone
    POST /api/v2/charge -> 200 OK
    anything else       -> 404
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

HOST = "127.0.0.1"
PORT = 8410


class PaymentHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # Consume the request body so keep-alive clients behave.
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length:
            self.rfile.read(length)

        if self.path == "/api/v1/charge":
            print("[stub] /api/v1/charge called → 410 Gone", flush=True)
            self._send_json(
                410,
                {
                    "error": "Gone",
                    "message": "API v1 is deprecated. Use /api/v2/charge.",
                },
            )
        elif self.path == "/api/v2/charge":
            print("[stub] /api/v2/charge called → 200 OK", flush=True)
            self._send_json(
                200,
                {"status": "success", "charge_id": "ch_demo_001", "amount": 9900},
            )
        else:
            print(f"[stub] {self.path} called → 404 Not Found", flush=True)
            self._send_json(
                404,
                {"error": "Not Found", "message": f"Unknown path: {self.path}"},
            )

    def log_message(self, format, *args):
        # Keep terminal output clean for the demo recording.
        pass


def main():
    HTTPServer.allow_reuse_address = True
    server = HTTPServer((HOST, PORT), PaymentHandler)
    print(f"[stub] Payment API server running on http://localhost:{PORT}")
    print(f"[stub]   POST /api/v1/charge → 410 Gone")
    print(f"[stub]   POST /api/v2/charge → 200 OK")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[stub] Shutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
