import subprocess
import sys
from pathlib import Path

FIXTURE = Path(__file__).parent / "fixtures" / "sample_lookup.csv"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "scatterbeat_pf_verify", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_lookup_ok():
    proc = run("lookup", "-t", str(FIXTURE), "-r", "10", "--expected-id", "200")
    assert proc.returncode == 0
    assert "simulationId:   200" in proc.stdout
    assert "simulationId:   OK" in proc.stdout


def test_lookup_mismatch():
    proc = run("lookup", "-t", str(FIXTURE), "-r", "10", "--expected-id", "999")
    assert proc.returncode == 1
    assert "FAIL" in proc.stderr


def test_lookup_quiet():
    proc = run("lookup", "-t", str(FIXTURE), "-r", "40", "-q")
    assert proc.returncode == 0
    assert proc.stdout.strip() == "300"


def test_verify_lookup_only():
    proc = run(
        "verify",
        "-t",
        str(FIXTURE),
        "-r",
        "10",
        "--expected-id",
        "200",
    )
    assert proc.returncode == 0
    assert "=== lookup (simulationId) ===" in proc.stdout
    assert "simulationId:   OK" in proc.stdout
    assert "All checks passed" in proc.stdout
    assert "=== books ===" not in proc.stdout


def test_verify_requires_input():
    proc = run("verify")
    assert proc.returncode == 2
    assert "table and/or --books" in proc.stderr


def test_verify_books_requires_id():
    proc = run("verify", "-b", "/nonexistent/books.jsonl.zst")
    assert proc.returncode == 2
    assert "expected-id" in proc.stderr
