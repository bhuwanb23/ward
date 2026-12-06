# Research 5 — official rules, rubric, and README template

Source: the official Devpost challenge page, fetched December 6, 2026.

## Challenge

**Relate by Neo4j Hackathon** — theme: **"Context, connected"**. Build a project that shows how connected data helps agents, apps, or people find and use relationships that matter. New projects and extensions are both welcome.

- Deadline: **December 11, 2026, 6:00pm PST / 9:00pm EST**
- Participants: **1,433** at time of research
- Format: hack as an individual; teammates allowed, but prizes are per winning entry, not per member. Neo4j employees may participate but are not eligible for the three prizes.
- **New projects only — must be started on or after November 11, 2026.**
- Prizes: 1st Mac Studio (M5 Max, 64GB/1TB, $3,799); 2nd Mac mini (M6, 32GB/512GB, $1,499); 3rd Mac mini (M6, 16GB/256GB, $899).

## Judging criteria (official weights)

| Criterion | Points | Official description |
|---|---|---|
| Creativity | 10 | How fresh is the idea or its use of Relate? Higher scores for original ideas or inventive ways to use Relate |
| **Relate and connected context** | **30** | How effectively the project uses Relate's graph relationships to support its main use case — including how easily judges can use the submission's instructions, running, and exploring with Relate working as described |
| Functionality and completeness | 25 | How much of the project's core use case works |
| Usefulness | 20 | How clearly the project addresses a real problem for an intended user; who benefits and whether that is shown clearly |
| Documentation and reproducibility | 15 | How clearly the README explains the project and how to try it |

**55/100** come from "does the graph actually matter + does it run when I clone it". Creativity is only 10.

## Submission checklist (verbatim intent)

- **Project description**: the use case, and what connects to what.
- **Public GitHub repo** with a README on how to set up and use it.
- **GitHub topic tag `relate`** — required. Adding `relate-neo4j-hackathon` is recommended. Submissions without it may be considered incomplete.
- **Persistent Relate store**: a directory or single file judges can inspect.
- **Working code** (or the prompts used) with Relate actually running.
- **Demo video**, 1–2 minutes. A screen share or presentation is fine.

## Good to know (verbatim intent)

- Tag your repo; it must be public so judges can verify it. Topics are set under *About* → gear icon → Topics. Adding a topic after submission does not require resubmission.
- **Persist your graph.** In-memory data disappears when the app stops, so judges can't inspect it. Include the store in the repo or show it in the demo.
- **Show it running.** Entries that are only prompts or AI-generated text, with no running Relate integration, won't be considered.
- Judges should be able to **clone the project, run it, and see the graph without asking you anything**.

## Exact README template

```markdown
# Project name
One-line pitch.

## Use case
What problem it solves and which relationships matter.

## How it uses Relate
- Mode: in memory | directory | single file
- Why this mode:
- What the graph models:

## Setup and run
Prerequisites, install steps, and the commands to reach a first result.

## Where the data lives
Path to the persistent store in this repo.
```

The root `README.md` in this repo follows this template exactly, then adds supporting sections. The mandatory question — **"how are you using Relate, and why?"** — is answered directly with: single file, zero-setup inspectability, and a graph of decisions/supersession/provenance.

## Accepted Relate surfaces (from the rules text)

> CLI, embedded use, WebAssembly, MCP, Bolt or HTTP

**Embedded Python use alone satisfies "meaningful use of Relate"** — this is why MCP is a stretch goal rather than a blocker. See `../process/06-locked-spec.md`.
