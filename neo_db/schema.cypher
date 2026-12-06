// Ward graph schema — LOCKED. Canonical: ../docs/process/06-locked-spec.md
// Relate is property-graph and schema-optional; these are the documented shapes.
// This file replaces the earlier draft (which lacked BASED_ON and had the
// SUPERSEDES direction reversed).

// W3C PROV-DM projection (documentation annotation — no schema change):
//   Decision, Evidence -> prov:Entity
//   Step               -> prov:Activity
//   Agent              -> prov:Agent
//   PRODUCED           -> prov:wasGeneratedBy
//   READ, USED_DECISION-> prov:used
//   PERFORMED          -> prov:wasAssociatedWith
//   BASED_ON           -> prov:wasDerivedFrom
//   SUPERSEDES         -> prov:wasDerivedFrom + prov:wasInvalidatedBy (fused)
// See ../../docs/research/08-prov-and-graph-foundations.md

// Nodes
// (:Task     {id})                         e.g. integrate-payments
// (:Run      {id, started})                run-1 | run-2 | run-3
// (:Step     {id, action, timestamp})      step-1 .. step-4
// (:Agent    {id, name})                   agent-a | agent-b
// (:Evidence {id, summary, source})        ev-1 | ev-2
// (:Decision {id, summary, status})        dec-1 | dec-2 | dec-3

// Relationships
// (:Task)-[:HAS_RUN]->(:Run)
// (:Run)-[:HAS_STEP]->(:Step)
// (:Agent)-[:PERFORMED]->(:Step)
// (:Step)-[:READ]->(:Evidence)
// (:Step)-[:PRODUCED]->(:Decision)
// (:Decision)-[:SUPERSEDES]->(:Decision)   // NEWER -> OLDER
// (:Decision)-[:BASED_ON]->(:Evidence)     // direct provenance hop
// (:Step)-[:USED_DECISION]->(:Decision)    // what check guards

// The critical demo edge:
// (step-3)-[:USED_DECISION]->(dec-1)

// Sanity queries (against the generated store):
// MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label
// MATCH ()-[r]->() RETURN type(r) AS rel, count(*) AS n ORDER BY rel
