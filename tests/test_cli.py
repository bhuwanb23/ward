"""CLI contract tests — exit codes and the three check states."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run(
        [sys.executable, "-m", "ward", *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30,
    )


def test_cli_check_stale():
    result = run("check", "dec-1")
    assert result.returncode == 0
    assert "STALE" in result.stdout
    assert "dec-2" in result.stdout


def test_cli_check_current():
    result = run("check", "dec-2")
    assert result.returncode == 0
    assert "CURRENT" in result.stdout


def test_cli_check_not_found_uses_exit_code_2():
    result = run("check", "dec-999")
    assert result.returncode == 2
    assert "not found" in result.stderr.lower()


def test_cli_trace_unverifiable():
    result = run("trace", "step-4")
    assert result.returncode == 0
    assert "UNVERIFIABLE" in result.stdout


def test_cli_trace_at_before_supersession():
    result = run("trace", "step-3", "--at", "2026-11-20")
    assert result.returncode == 0
    assert "CURRENT_AT_TIME" in result.stdout
    assert "2026-11-20" in result.stdout


def test_cli_trace_at_after_supersession():
    result = run("trace", "step-3", "--at", "2026-12-03")
    assert result.returncode == 0
    assert "STALE_AT_TIME" in result.stdout
    assert "dec-2" in result.stdout


def test_cli_trace_rejects_invalid_at_date():
    result = run("trace", "step-3", "--at", "not-a-date")
    assert result.returncode == 1
    assert "invalid --at date" in result.stderr.lower()


def test_cli_check_json_contract():
    result = run("check", "dec-1", "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["status"] == "STALE"
    assert payload["action"] == "redirect"
    assert payload["current_decision"] == "dec-2"


def test_cli_check_json_not_found_uses_exit_code_2():
    result = run("check", "dec-999", "--json")
    assert result.returncode == 2
    payload = json.loads(result.stdout)
    assert payload["status"] == "NOT_FOUND"
    assert payload["action"] == "stop"


def test_cli_trace_json_includes_temporal_view():
    result = run("trace", "step-3", "--json", "--at", "2026-11-20")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["summary"]["at"] == "2026-11-20"
    assert payload["decisions"][0]["temporal"]["status"] == "CURRENT_AT_TIME"


def test_cli_stale_audit():
    result = run("check", "--stale")
    assert result.returncode == 0
    assert "STALE decisions: 1" in result.stdout
    assert "dec-1" in result.stdout
    assert "dec-2" in result.stdout


def test_cli_stale_audit_json():
    result = run("check", "--stale", "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["status"] == "STALE"
    assert payload["count"] == 1
    assert payload["decisions"][0]["decision_id"] == "dec-1"
    assert payload["decisions"][0]["current_decision"] == "dec-2"


def test_cli_stale_audit_rejects_extra_id():
    result = run("check", "--stale", "dec-1")
    assert result.returncode == 1
    assert "takes no id" in result.stderr


def test_cli_check_reports_blast_radius():
    result = run("check", "dec-1")
    assert "Used by:" in result.stdout
    assert "step-3" in result.stdout


def test_cli_not_found_suggests_an_id():
    result = run("check", "dec-9")
    assert result.returncode == 2
    assert "Did you mean" in result.stderr


def test_cli_coverage_audit():
    result = run("check", "--coverage")
    assert result.returncode == 0
    assert "COVERAGE 3 decisions" in result.stdout
    assert "1 unverified" in result.stdout
    assert "UNVERIFIED  dec-3" in result.stdout


def test_cli_coverage_audit_json():
    result = run("check", "--coverage", "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["status"] == "COVERAGE"
    assert payload["unverified_decisions"][0]["id"] == "dec-3"


def test_cli_fail_on_stale_uses_exit_code_3():
    result = run("check", "dec-1", "--fail-on-stale")
    assert result.returncode == 3
    assert "STALE" in result.stdout


def test_cli_stale_audit_can_fail_the_run():
    result = run("check", "--stale", "--fail-on-stale")
    assert result.returncode == 3


def test_cli_manifest_audit(tmp_path):
    manifest = tmp_path / "session.txt"
    manifest.write_text("dec-1\ndec-2\n# ignore\n", encoding="utf-8")
    result = run("check", "--manifest", str(manifest))
    assert result.returncode == 0
    assert "MANIFEST 2 decisions" in result.stdout
    assert "STALE" in result.stdout
    assert "CURRENT" in result.stdout


def test_cli_manifest_json_and_fail_on_stale(tmp_path):
    manifest = tmp_path / "session.json"
    manifest.write_text(json.dumps(["dec-2", "dec-1"]), encoding="utf-8")
    result = run(
        "check", "--manifest", str(manifest), "--json", "--fail-on-stale"
    )
    assert result.returncode == 3
    payload = json.loads(result.stdout)
    assert payload["stale"] == 1
    assert payload["count"] == 2


def test_cli_manifest_not_found_uses_exit_code_2(tmp_path):
    manifest = tmp_path / "session.txt"
    manifest.write_text("dec-999\n", encoding="utf-8")
    result = run("check", "--manifest", str(manifest))
    assert result.returncode == 2
    assert "NOT_FOUND" in result.stdout


def test_cli_trace_handoff():
    result = run("trace", "step-3", "--handoff")
    assert result.returncode == 0
    assert "HANDOFF step-3" in result.stdout
    assert "1 stale now" in result.stdout
    assert "Graph path" in result.stdout


def test_cli_trace_handoff_json_includes_path():
    result = run("trace", "step-3", "--handoff", "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["summary"]["stale_now"] == 1
    assert any(
        edge["type"] == "USED_DECISION" for edge in payload["path"]
    )


def test_cli_trace_json_includes_path():
    result = run("trace", "step-3", "--json")
    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert any(edge["type"] == "BASED_ON" for edge in payload["path"])


def test_cli_trace_can_fail_on_evidence_gap():
    result = run("trace", "step-4", "--fail-on-unverifiable")
    assert result.returncode == 3
    assert "unverifiable" in result.stdout.lower()


def test_cli_trace_handoff_can_fail_on_evidence_gap():
    result = run("trace", "step-4", "--handoff", "--fail-on-unverifiable")
    assert result.returncode == 3
