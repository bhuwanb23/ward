"""CLI contract tests — exit codes and the three check states."""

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
