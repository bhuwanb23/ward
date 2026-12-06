# Competitive scan v2 — the live gallery, named competitors

This supersedes the earlier gallery scan in `02-competition-and-gallery.md` for the *current* field. It was produced from a full scan of the actual Devpost gallery and the official rules. The conclusion did not change — Ward is differentiated — but the nearest neighbours are now named precisely, so the pitch can answer them directly.

## Nearest submitted projects

### Memory Dial
Uses **supersession** explicitly — a `(Memory)-[:SUPERSEDES]->(Memory)` edge — plus a `Memory.active` toggle. It selectively toggles memories on/off to see how answers change.

- **Structural overlap:** Ward's supersession chain.
- **Difference:** Memory Dial is an *experiment knob* — which memories does the agent see? Ward is a *guard* — should the agent act right now? The distinction is real but must be made unmistakable in the pitch.

### Memory PR
> "Git can merge a pull request cleanly while silently deleting links from an agent's shared memory. Memory PR catches that by reviewing the proposed merge as a Relate graph. A required GitHub check shows which facts or relationships would disappear."

- **Overlap:** a guard against stale/wrong memory.
- **Difference:** it guards at the **git/PR merge** layer; Ward guards at the **agent decision/action** layer.

### Agent Trail
> "A provenance graph in one Relate file: which AI coding agent changed what, and which test actually verified it."

- **Overlap:** this is Ward's `ward trace` half — provenance forensics.
- **Difference:** no live guard. It explains after the fact; it cannot prevent the action.

### Contract Drift
Reads explicit meaning tags on shared contract fields, loads base and head snapshots of a monorepo into one Relate graph, finds the meaning change with a Cypher query, and gives the reviewer a ranked shortlist.

- **Overlap:** drift detection pattern; "drift" is a cousin of "staleness".
- **Difference:** code-level drift on contract schemas at PR review, not agent-decision staleness at action time.

### Earlier scan (still relevant)
Warm Path (outreach send/hold/block), AFTERMATH (cascading infra failures — killed "Circuit"), Xiaoyuan Memory Graph (passive audit), Witness (probes/Cypher rules), fraud-ring detection, Deadline Trace, Recall Drill, and an already-submitted "embedded Relate persistent graph memory + MCP + PR diff guardrail" (killed "Loom").

## Differentiation matrix

| Capability | Memory Dial | Memory PR | Agent Trail | Contract Drift | **Ward** |
|---|:---:|:---:|:---:|:---:|:---:|
| Supersession chain | ✅ | ❌ | ❌ | ❌ | ✅ |
| Live pre-action guard | ❌ (toggle, not guard) | ✅ (at PR merge) | ❌ | ✅ (at PR review) | ✅ (at agent action) |
| Post-hoc provenance trace | ❌ | ❌ | ✅ | ❌ | ✅ |
| **Both in one tool** | ❌ | ❌ | ❌ | ❌ | **✅** |

**Ward's unique position:** the same graph prevents failures *and* reconstructs them. No submitted project does both.

## The sentence that goes near the top of the README

> Memory Dial lets you toggle which memories an agent sees. Memory PR catches memory loss at a git merge. Agent Trail shows who changed what. Ward is the only one where the same graph both stops an agent from acting on stale information and reconstructs why it failed when something still slips through — a guard and a forensic trace, sharing one schema.

Judges comparing hundreds of entries need the differentiation handed to them in one breath. Do not bury this.

## What this scan changed

- Nothing about the idea — Ward stays locked.
- It **added** the `BASED_ON` edge decision (direct provenance hop, visually obvious in the `.rl` file).
- It **sharpened** the demo: real HTTP 410 from a stub server, not a narrated "wrong decision".
- It **confirmed** the baseline must feel like a fair fight that a flat file loses on merit.
- It **confirmed** MCP is a stretch goal; embedded Python is enough under the rules.
