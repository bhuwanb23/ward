"""Build the committed Ward store deterministically: schema, then seed."""

import sys
from pathlib import Path

import relate

from ward.schema import create_schema
from ward.seed import seed

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

STORE = Path(__file__).resolve().parent / "ward.rl"


def main():
    print(f"[ward] Opening store {STORE.name}...")
    conn = relate.connect(str(STORE))
    try:
        create_schema(conn)
        seed(conn, store=STORE.name)
    finally:
        try:
            conn.close()
        except Exception:
            pass
    print(f"[ward] Store ready: {STORE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
