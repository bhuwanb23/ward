# Demo

The demo is a two-run comparison against the same stub payment API and the same
seeded graph.

- `run_baseline.py` reads the flat `decisions.md`, finds `dec-1`, calls
  `/api/v1/charge`, and gets **410 Gone**. The file was never updated when
  `dec-2` superseded `dec-1`.
- `run_ward.py` opens `ward.rl`, calls `ward check dec-1`, sees **STALE**,
  redirects to `dec-2`, and calls `/api/v2/charge` for **200 OK**.

## Run it

One command, no second terminal:

```bash
python demo/run_all.py
```

It starts the stub, runs the baseline (410), runs the guarded path (200), and
stops the stub. If port 8410 is already serving the stub, it reuses it.

Or run the pieces manually. From the repo root, in one terminal:

```bash
python build_store.py
python stub/server.py
```

In a second terminal:

```bash
python demo/run_baseline.py
python demo/run_ward.py
```

The stub listens on `http://localhost:8410` and returns 410 for
`/api/v1/charge` and 200 for `/api/v2/charge`.

For the shipped 90-second launch cut's shot list, see
[`video_script.md`](video_script.md). For the full project overview, see the
root [`README.md`](../README.md).
