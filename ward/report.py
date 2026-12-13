"""Standalone HTML report for one `ward trace` result.

Usage from the dashboard server or the CLI (`ward trace step-3 --report FILE`).
The output is a single file with inline CSS. It needs no network access and
no companion files, so a judge can open or share it directly.
"""

from html import escape

from .trace import trace_path

_CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; background: #050b18; color: #e6eefc;
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif; }
main { max-width: 980px; margin: 0 auto; padding: 40px 24px 64px; }
.eyebrow { color: #22d3ee; font-size: 12px; letter-spacing: .22em;
  text-transform: uppercase; font-weight: 700; }
h1 { font-size: 32px; margin: 8px 0 4px; }
.sub { color: #8fa6c9; margin: 0 0 28px; }
.cards { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 28px; }
.card { background: #0a1428; border: 1px solid #1c2c4d; border-radius: 14px;
  padding: 16px 20px; min-width: 150px; }
.card b { display: block; font-size: 26px; }
.card span { color: #8fa6c9; font-size: 12px; text-transform: uppercase;
  letter-spacing: .12em; }
.bad { color: #fb7185; } .warn { color: #fbbf24; } .good { color: #34d399; }
table { width: 100%; border-collapse: collapse; background: #0a1428;
  border: 1px solid #1c2c4d; border-radius: 14px; overflow: hidden; }
th, td { text-align: left; padding: 12px 14px; font-size: 14px;
  vertical-align: top; border-bottom: 1px solid #16233f; }
th { color: #8fa6c9; font-size: 11px; text-transform: uppercase;
  letter-spacing: .14em; }
tr:last-child td { border-bottom: none; }
.pill { display: inline-block; padding: 2px 10px; border-radius: 999px;
  font-size: 11px; font-weight: 700; letter-spacing: .08em; }
.pill.ok { background: #064e3b; color: #6ee7b7; }
.pill.bad { background: #4c0519; color: #fda4af; }
.pill.warn { background: #451a03; color: #fcd34d; }
h2 { margin: 36px 0 12px; font-size: 20px; }
.path { background: #0a1428; border: 1px solid #1c2c4d; border-radius: 14px;
  padding: 16px 20px; font-family: Consolas, "Courier New", monospace;
  font-size: 13px; line-height: 1.9; }
.note { color: #8fa6c9; font-size: 13px; margin-top: 32px; }
""".strip()


def _grounding_pill(row):
    if row["unverifiable"]:
        return '<span class="pill bad">UNVERIFIABLE</span>'
    return '<span class="pill ok">VERIFIED</span>'


def _temporal_text(row):
    temporal = row.get("temporal")
    if not temporal:
        return ""
    status = temporal["status"]
    if status == "CURRENT_AT_TIME":
        return f"Current at {temporal['at']}"
    if status == "STALE_AT_TIME":
        return f"Stale at {temporal['at']} → {temporal['current_decision']}"
    return f"Not yet made at {temporal['at']}"


def build_report(step, rows, at=None):
    """Return a self-contained HTML report for one ward_trace result."""
    decisions = len(rows)
    unverifiable = sum(1 for row in rows if row["unverifiable"])
    stale_now = sum(1 for row in rows if row["superseded_by"])
    path = trace_path(step["id"], rows)

    body_rows = []
    for row in rows:
        stale_note = ""
        if row["superseded_by"]:
            stale_note = (
                f'<br><span class="pill bad">STALE NOW → '
                f"{escape(str(row['superseded_by']))}</span>"
            )
        temporal = _temporal_text(row)
        if temporal:
            stale_note += f"<br>{escape(temporal)}"
        evidence = escape(str(row["evidence_id"] or "none"))
        if row["evidence_summary"]:
            evidence += f" — {escape(str(row['evidence_summary']))}"
        body_rows.append(
            "<tr>"
            f"<td><b>{escape(str(row['decision']))}</b><br>"
            f"{escape(str(row['what_was_decided'] or ''))}{stale_note}</td>"
            f"<td>{escape(str(row['decided_by'] or '—'))}<br>"
            f"{escape(str(row['origin_step_id'] or 'no producing step'))}</td>"
            f"<td>{evidence}</td>"
            f"<td>{_grounding_pill(row)}</td>"
            "</tr>"
        )

    if not body_rows:
        body_rows.append(
            '<tr><td colspan="4">No decisions used by this step.</td></tr>'
        )

    path_lines = "<br>".join(
        f"{escape(str(edge['source']))} "
        f"<span class='warn'>—[{escape(str(edge['type']))}]→</span> "
        f"{escape(str(edge['target']))}"
        for edge in path
    )
    if not path_lines:
        path_lines = "No recorded edges."

    title = escape(str(step["id"]))
    step_name = escape(str(step.get("name") or ""))
    run_label = escape(str(step.get("run_id") or "—"))
    at_line = ""
    if at:
        at_line = f" Temporal view as of {escape(str(at))}."

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ward trace report — {title}</title>
<style>{_CSS}</style>
</head>
<body>
<main>
<p class="eyebrow">Ward · Provenance report</p>
<h1>Trace for {title}</h1>
<p class="sub">{step_name} · Run {run_label}.{at_line}</p>
<div class="cards">
<div class="card"><b>{decisions}</b><span>Decisions traced</span></div>
<div class="card"><b class="bad">{stale_now}</b><span>Stale now</span></div>
<div class="card"><b class="warn">{unverifiable}</b><span>Unverifiable</span></div>
<div class="card"><b class="good">{len(path)}</b><span>Graph edges</span></div>
</div>
<table>
<thead><tr><th>Decision</th><th>Decided by</th><th>Evidence</th><th>Grounding</th></tr></thead>
<tbody>
{''.join(body_rows)}
</tbody>
</table>
<h2>Citation path</h2>
<div class="path">{path_lines}</div>
<p class="note">Generated by Ward from the committed Relate store (ward.rl).
An unverifiable decision means no evidence was recorded for it — not that
the decision was wrong.</p>
</main>
</body>
</html>
"""
    return html
