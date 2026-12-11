"""Run the complete 410 -> 200 demo with one command.

Starts the local payment stub in a background thread, runs the flat-file
baseline, runs the Ward-guarded path, then stops the stub. If a stub is already
listening on port 8410, this reuses it and leaves it running.
"""

import socket
import subprocess
import sys
import threading
from http.server import HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from stub.server import HOST, PORT, PaymentHandler  # noqa: E402


def port_is_open(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def run_script(name):
    print(f"\n{'=' * 64}\n{name}\n{'=' * 64}", flush=True)
    result = subprocess.run(
        [sys.executable, str(ROOT / "demo" / name)],
        cwd=ROOT,
        check=False,
    )
    return result.returncode


def main():
    server = None
    thread = None

    if port_is_open(HOST, PORT):
        print(f"[demo] Reusing the stub already listening on http://{HOST}:{PORT}")
    else:
        HTTPServer.allow_reuse_address = True
        server = HTTPServer((HOST, PORT), PaymentHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"[demo] Started stub on http://{HOST}:{PORT}")

    baseline = guarded = 1
    try:
        baseline = run_script("run_baseline.py")
        guarded = run_script("run_ward.py")
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
            if thread is not None:
                thread.join(timeout=2)
            print("[demo] Stopped stub.")

    print(f"\n[demo] baseline exit={baseline} · guarded exit={guarded}")
    if baseline != 0 or guarded != 0:
        print("[demo] One or more runs failed. Check the output above.")
        return 1

    print("[demo] 410 -> 200 verified: the flat file failed; the graph redirected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
