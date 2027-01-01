"""Exercise the CI gate entry point with synthetic installed metadata and scanner output."""

import json
import runpy
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from types import SimpleNamespace

import pytest

GATE = Path(__file__).resolve().parents[1] / "ci" / "audit_dependencies.py"
SECRET_MARKER = "synthetic-data-from-scanner-stderr"


def distribution(name, version):
    return SimpleNamespace(metadata={"Name": name}, version=version)


def dependency(name, version, advisories=None):
    return {"name": name, "version": version, "vulns": [] if advisories is None else advisories}


ALPHA = dependency("first-lib", "1.1")
BETA = dependency("second-lib", "2.0")


@pytest.fixture
def run_gate(tmp_path, monkeypatch, capsys):
    def execute(scan, *, installed=None, returncode=0, invoke=True):
        if installed is None:
            installed = [
                distribution("First_Lib", "1.1"),
                distribution("second-lib", "2.0"),
                distribution("MCPToolForge", "0.1.0"),
            ]
        report_dir = tmp_path / "reports"
        monkeypatch.setattr(metadata, "distributions", lambda: installed)
        monkeypatch.setattr(sys, "argv", [str(GATE), str(report_dir)])
        monkeypatch.setenv("PIP_AUDIT_FORMAT", "columns")

        def fake_scanner(args, *, env, **kwargs):
            assert invoke, "An invalid inventory must stop before invoking the scanner"
            assert args[:4] == [sys.executable, "-I", "-m", "pip_audit"]
            assert "--strict" in args
            assert "PIP_AUDIT_FORMAT" not in env
            pins = Path(args[args.index("--requirement") + 1])
            assert pins.read_text(encoding="utf-8") == "first-lib==1.1\nsecond-lib==2.0\n"
            if isinstance(scan, Exception):
                raise scan
            stdout = scan if isinstance(scan, bytes) else json.dumps(scan).encode()
            return subprocess.CompletedProcess(args, returncode, stdout, SECRET_MARKER.encode())

        monkeypatch.setattr(subprocess, "run", fake_scanner)
        with pytest.raises(SystemExit) as result:
            runpy.run_path(str(GATE), run_name="__main__")

        report = json.loads((report_dir / "advisories.json").read_text(encoding="utf-8"))
        stdout, stderr = capsys.readouterr()
        assert SECRET_MARKER not in stdout + stderr + json.dumps(report)
        return result.value.code, report, stderr

    return execute


def test_complete_clean_audit(run_gate):
    code, report, stderr = run_gate({"dependencies": [BETA, ALPHA]})

    assert code == 0
    assert report["status"] == "passed"
    assert stderr == ""
    assert report["expected_count"] == 2
    assert [row["name"] for row in report["dependencies"]] == ["first-lib", "second-lib"]
    assert report["excluded"][0]["name"] == "mcptoolforge"
    assert report["excluded"][0]["reason"]


@pytest.mark.parametrize(
    "installed",
    [
        [],
        [distribution("MCPToolForge", "0.1.0")],
    ],
)
def test_empty_public_inventory_fails_without_scanning(run_gate, installed):
    code, report, stderr = run_gate(None, installed=installed, invoke=False)

    assert code != 0
    assert report["status"] == "failed"
    assert "inventory is empty" in stderr


@pytest.mark.parametrize(
    ("scan", "message"),
    [
        ({"dependencies": []}, "missing first-lib, second-lib"),
        ({"dependencies": [ALPHA]}, "missing second-lib"),
        ({"dependencies": [ALPHA, dependency("second-lib", "2.1")]}, "expected 2.0"),
        ({"dependencies": [ALPHA, dependency("second-lib", "invalid")]}, "invalid package name"),
        ({"dependencies": [ALPHA, {"name": "second-lib"}]}, "name and version"),
        (
            {"dependencies": [ALPHA, dependency("second-lib", "2.0") | {"vulns": None}]},
            "advisory list",
        ),
        (
            {"dependencies": [ALPHA, dependency("second-lib", "2.0", [{"description": "unsafe"}])]},
            "invalid advisory identifier",
        ),
        ({"dependencies": [ALPHA, BETA, BETA]}, "more than once"),
        ({"dependencies": [ALPHA, BETA, dependency("third", "3")]}, "unexpected dependency third"),
        (
            {"dependencies": [ALPHA, {"name": "second_lib", "skip_reason": SECRET_MARKER}]},
            "skipped second-lib",
        ),
        ({"dependencies": [ALPHA, None]}, "entries must be objects"),
        ({"dependencies": {}}, "contain a dependency list"),
        ({"error": "service unavailable"}, "contain a dependency list"),
        (b"not-json", "not valid JSON"),
        (b'{"dependencies": [', "not valid JSON"),
        (b"\xff", "not valid JSON"),
        (b'{"dependencies":[],"dependencies":[]}', "duplicate object fields"),
        (b'{"dependencies":NaN}', "invalid numeric literal"),
    ],
)
def test_incomplete_or_malformed_scan_fails_closed(run_gate, scan, message):
    code, report, stderr = run_gate(scan)

    assert code != 0
    assert report["status"] == "failed"
    assert message in stderr


@pytest.mark.parametrize(
    ("scan", "exit_code", "message"),
    [
        ({"dependencies": [ALPHA, BETA]}, 7, "execution failed (exit 7)"),
        (b"", 2, "Check scanner execution and PyPI connectivity"),
        (b'{"dependencies": [', -15, "exited -15 without a complete report"),
        (subprocess.TimeoutExpired("pip-audit", 240), 0, "scanner timed out"),
        (FileNotFoundError(SECRET_MARKER), 0, "could not be started"),
    ],
)
def test_scanner_failure_or_interruption_fails_closed(run_gate, scan, exit_code, message):
    code, report, stderr = run_gate(scan, returncode=exit_code)

    assert code != 0
    assert report["status"] == "failed"
    assert message in stderr


@pytest.mark.parametrize("scanner_exit", [0, 1])
def test_advisory_fails_even_with_complete_inventory(run_gate, scanner_exit):
    affected = dependency("second-lib", "2.0", [{"id": "TEST-ADVISORY-1"}])
    code, report, stderr = run_gate({"dependencies": [ALPHA, affected]}, returncode=scanner_exit)

    assert code != 0
    assert report["status"] == "failed"
    assert report["dependencies"][1]["advisories"] == ["TEST-ADVISORY-1"]
    assert "second-lib==2.0 (TEST-ADVISORY-1)" in stderr


def test_normalized_names_and_equivalent_versions_pass(run_gate):
    scan = {"dependencies": [dependency("FIRST.lib", "1.1.0"), dependency("Second_Lib", "2.0.0")]}
    code, report, stderr = run_gate(scan)

    assert code == 0
    assert report["status"] == "passed"
    assert stderr == ""


def test_duplicate_normalized_installed_name_fails(run_gate):
    installed = [distribution("First_Lib", "1.1"), distribution("first.lib", "1.1")]
    code, report, stderr = run_gate(None, installed=installed, invoke=False)

    assert code != 0
    assert report["status"] == "failed"
    assert "Duplicate installed distribution: first-lib" in stderr


def test_audit_of_wrong_environment_fails(run_gate):
    code, report, stderr = run_gate(
        None, installed=[distribution("First_Lib", "1.1")], invoke=False
    )

    assert code != 0
    assert report["status"] == "failed"
    assert "ToolForge is missing from the environment" in stderr
