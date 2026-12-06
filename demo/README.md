# Demo

```
demo/
├── seed_scenario.py        # rebuilds neo_db/ward.rl deterministically
├── demo.py                 # the full 90-second scenario in one command
└── baseline/
    ├── decisions.md        # flat control — deliberately stale, do not fix
    └── baseline.py         # ships v1 against v2-only endpoint and fails
```

Run everything:

```bash
python demo/demo.py
```

Storyboard and narration: `../docs/architecture/04-demo-storyboard.md`.

The seed is the **only** writer of the committed `neo_db/ward.rl`. Re-running it is idempotent (MERGE on `id`). If you change the graph, change the seed and regenerate the store before committing.
