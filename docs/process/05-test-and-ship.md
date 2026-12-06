# 5. Test — days 18–20 (compressed to day 5), then Ship

## Dry-run the judging criteria like a judge

Score the submission against the official criteria before submitting. Be honest; a 7/10 here is a loss.

| Criterion | Points | Judge-style question | Pass condition |
|---|---|---|---|
| Creativity | 10 | Is this fresh, or another memory graph? | Supersession-chain pre-action guard is not in the gallery |
| Relate and connected context | 30 | Does the graph drive the intelligence? Can I run and explore it? | Both answers require multi-hop Cypher; store is committed and openable |
| Functionality and completeness | 25 | How much of the core use case works? | `check` and `trace` both return correct results on a fresh clone |
| Usefulness | 20 | Who benefits, and is it shown clearly? | Demo shows the v1→v2 failure and the caught guard |
| Documentation and reproducibility | 15 | Can I clone, run, and understand without asking? | Root README answers the template; one command seeds and runs the demo |

## Judge dry-run checklist

- [ ] Fresh clone, `pip install -r requirements.txt`, `python demo/seed_scenario.py`, `python demo/demo.py` — works with no manual steps.
- [ ] `python -m ward.cli check d1` returns `stale=True` with `current_ids=['d2']`.
- [ ] `python -m ward.cli check d2` returns `stale=False` with itself as current.
- [ ] `python -m ward.cli trace s2` reconstructs agent, task, decisions used, and evidence; flags the unverifiable decision.
- [ ] `neo_db/ward.rl` exists and is **not** gitignored.
- [ ] `relate -d neo_db/ward.rl --read-only --mode table "MATCH (n) RETURN labels(n)[0], count(*)"` returns all six labels.
- [ ] Demo video ≤ 2 minutes and shows the tool actually running, not slides.
- [ ] README matches the required template and states the mode + why.
- [ ] Repo is public; topics `relate` (required) and `relate-neo4j-hackathon` (recommended) are set.
- [ ] Working code **and** the prompts used with Relate are included.
- [ ] The entry "answers a question that depends on relationships" and a judge can reproduce that answer.

## Failure modes to guard against during QA

- Stale `.rl` file that doesn't match the code → always rebuild from `demo/seed_scenario.py` before final commit.
- Windows PowerShell expands `$param` in double-quoted Cypher → use single quotes for statements with parameters.
- Multi-agent write collisions → Relate's docs note one agent per process; use transactions / sequential writes in the harness. See `../research/04-relate-hands-on.md`.
- Scope creep into a third command → reject; the two-query fence is locked.

## Ship

- Submit on Devpost by **December 10**, one full day before the December 11 6:00pm PST deadline.
- Adding the GitHub topic after submission does not require resubmission — but do it before the deadline anyway.
- Prizes are per winning entry, not per team member. Repo must stay public through judging and winner announcement.
