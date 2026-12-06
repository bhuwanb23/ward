# Formal foundations — concise reference

Full research: `../research/08-prov-and-graph-foundations.md`. This document is the quick reference for judges and agents. **No schema or query changes result from this** — it names what already exists.

## PROV-DM projection

Ward's graph is a domain-specific projection of [W3C PROV-DM](https://www.w3.org/TR/prov-dm/) onto a labeled property graph:

| Ward | PROV |
|---|---|
| Decision, Evidence | `prov:Entity` |
| Step | `prov:Activity` |
| Agent | `prov:Agent` |
| `PRODUCED` | `prov:wasGeneratedBy` |
| `READ`, `USED_DECISION` | `prov:used` |
| `PERFORMED` | `prov:wasAssociatedWith` |
| `BASED_ON` | `prov:wasDerivedFrom` |
| `SUPERSEDES` | `prov:wasDerivedFrom` + `prov:wasInvalidatedBy` (fused) |

`SUPERSEDES` deliberately fuses derivation and invalidation: for linear decision chains, supersession implies invalidation.

## Algorithms

**`ward check` = DAG leaf reachability.** Supersession edges form a DAG. Traverse reverse edges; nodes with in-degree zero are current. `WHERE NOT (current)<-[:SUPERSEDES]-(:Decision)` is exactly that topological filter — the same operation as resolving Git HEAD on a branch. Linear-chain cost: O(k).

**`ward trace` = backward derivation-path traversal** (PROV-DM §3.3.1: `Entities · (Events · Activities · Events · Entities)+`). From a Step, walk `USED_DECISION → Decision → PRODUCED ← Step → READ → Evidence` plus `BASED_ON → Evidence` and `PERFORMED ← Agent`. Missing evidence → unverifiable.

## Architectural pattern

**Append-only decision event graph** = event sourcing on a property graph. Decisions are superseded, never mutated or deleted; evidence stays linked; steps are immutable. Full history remains queryable — that is what makes forensic trace possible.

## Novel contribution

Explicit **unverifiable-decision detection**: entity-level provenance is the practical middle ground between expensive triple-level precision and vague logging; Ward surfaces exactly where that middle ground has gaps instead of asserting completeness.

## Language to use / avoid

- ✅ "Domain-specific projection of W3C PROV-DM onto a Relate property graph"
- ✅ "DAG leaf reachability for staleness; backward derivation-path traversal for forensics"
- ✅ "Append-only decision event graph — event sourcing applied to a graph store"
- ❌ "We invented a provenance system"
- ❌ "Ward solves provenance for multi-agent systems"
