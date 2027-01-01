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
MULTIPART = dependency("python-multipart", "0.0.36")
STARLETTE = dependency("starlette", "1.11.2")


@pytest.fixture
def run_gate(tmp_path, monkeypatch, capsys):
    def execute(
        scan,
        *,
        installed=None,
        returncode=0,
        invoke=True,
        starlette_version="1.11.2",
        multipart_version="0.0.36",
    ):
        if installed is None:
            installed = [
                distribution("First_Lib", "1.1"),
                distribution("second-lib", "2.0"),
                distribution("python_multipart", multipart_version),
                distribution("Starlette", starlette_version),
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
            assert pins.read_text(encoding="utf-8") == (
                f"first-lib==1.1\npython-multipart=={multipart_version}\n"
                f"second-lib==2.0\nstarlette=={starlette_version}\n"
            )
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
    code, report, stderr = run_gate({"dependencies": [BETA, STARLETTE, ALPHA, MULTIPART]})

    assert code == 0
    assert report["status"] == "passed"
    assert stderr == ""
    assert report["expected_count"] == 4
    assert report["policy_violations"] == []
    assert [row["name"] for row in report["dependencies"]] == [
        "first-lib",
        "python-multipart",
        "second-lib",
        "starlette",
    ]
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
        ({"dependencies": []}, "missing first-lib, python-multipart, second-lib, starlette"),
        ({"dependencies": [ALPHA, MULTIPART, STARLETTE]}, "missing second-lib"),
        ({"dependencies": [ALPHA, STARLETTE, dependency("second-lib", "2.1")]}, "expected 2.0"),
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
        ({"dependencies": [ALPHA, BETA, MULTIPART, STARLETTE]}, 7, "execution failed (exit 7)"),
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
    code, report, stderr = run_gate(
        {"dependencies": [ALPHA, affected, MULTIPART, STARLETTE]}, returncode=scanner_exit
    )

    assert code != 0
    assert report["status"] == "failed"
    assert report["dependencies"][2]["advisories"] == ["TEST-ADVISORY-1"]
    assert "second-lib==2.0 (TEST-ADVISORY-1)" in stderr


def test_normalized_names_and_equivalent_versions_pass(run_gate):
    scan = {
        "dependencies": [
            dependency("FIRST.lib", "1.1.0"),
            dependency("Python.Multipart", "0.0.36.0"),
            dependency("Second_Lib", "2.0.0"),
            dependency("STARLETTE", "1.11.2.0"),
        ],
    }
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


@pytest.mark.parametrize(
    ("version", "missing_fixes"),
    [
        (
            "1.3.1",
            [
                "GHSA-c375-xmjr-3hg8",
                "GHSA-g2cf-gvmv-xqv6",
                "GHSA-r9ph-x68w-rx5r",
                "GHSA-x93w-7jmp-whwp",
            ],
        ),
        ("1.11.0", ["GHSA-c375-xmjr-3hg8", "GHSA-r9ph-x68w-rx5r", "GHSA-x93w-7jmp-whwp"]),
        ("1.11.1", ["GHSA-c375-xmjr-3hg8", "GHSA-x93w-7jmp-whwp"]),
        ("1.11.2rc1", ["GHSA-c375-xmjr-3hg8", "GHSA-x93w-7jmp-whwp"]),
    ],
)
def test_upstream_fix_required_even_when_scanner_reports_clean(run_gate, version, missing_fixes):
    scan = {"dependencies": [ALPHA, BETA, MULTIPART, dependency("Starlette", version)]}

    code, report, stderr = run_gate(scan, starlette_version=version)

    assert code == 1
    assert report["status"] == "failed"
    assert report["scanner_exit"] == 0
    assert all(row["advisories"] == [] for row in report["dependencies"])
    assert report["policy_violations"] == [
        {
            "name": "starlette",
            "version": version,
            "minimum": "1.11.2",
            "missing_fixes": missing_fixes,
        }
    ]
    assert "Upstream advisory release policy failed" in stderr


@pytest.mark.parametrize("version", ["1.11.2", "1.12.0", "2.0.0"])
def test_release_policy_accepts_patched_and_newer_versions(run_gate, version):
    scan = {"dependencies": [ALPHA, BETA, MULTIPART, dependency("starlette", version)]}

    code, report, stderr = run_gate(scan, starlette_version=version)

    assert code == 0
    assert report["status"] == "passed"
    assert report["policy_violations"] == []
    assert not stderr


def test_newer_version_with_scanner_advisory_fails(run_gate):
    starlette = dependency("starlette", "2.0.0", [{"id": "TEST-FUTURE-ADVISORY"}])

    code, report, stderr = run_gate(
        {"dependencies": [ALPHA, BETA, MULTIPART, starlette]}, starlette_version="2.0.0"
    )

    assert code == 1
    assert report["policy_violations"] == []
    assert report["dependencies"][-1]["advisories"] == ["TEST-FUTURE-ADVISORY"]
    assert "Unresolved advisories" in stderr


def test_missing_installed_starlette_fails_before_scanning(run_gate):
    installed = [distribution("python-multipart", "0.0.36"), distribution("MCPToolForge", "0.1.0")]

    code, report, stderr = run_gate(None, installed=installed, invoke=False)

    assert code == 1
    assert "scanner_exit" not in report
    assert "Installed inventory is missing required dependency starlette" in stderr


def test_missing_starlette_scan_row_fails(run_gate):
    code, report, stderr = run_gate({"dependencies": [ALPHA, BETA, MULTIPART]})

    assert code == 1
    assert report["scanner_exit"] == 0
    assert "Scanner report is missing starlette" in stderr


@pytest.mark.parametrize(
    ("version", "missing_fixes"),
    [
        ("0.0.31", ["GHSA-2mhv-3mch-9wvq", "GHSA-qj86-fwff-p8c8", "GHSA-v2qr-c7qm-5hwr"]),
        ("0.0.35", ["GHSA-v2qr-c7qm-5hwr"]),
    ],
)
def test_multipart_release_policy_requires_all_upstream_fixes(run_gate, version, missing_fixes):
    scan = {"dependencies": [ALPHA, BETA, STARLETTE, dependency("python-multipart", version)]}

    code, report, stderr = run_gate(scan, multipart_version=version)

    assert code == 1
    assert report["scanner_exit"] == 0
    assert report["policy_violations"] == [
        {
            "name": "python-multipart",
            "version": version,
            "minimum": "0.0.36",
            "missing_fixes": missing_fixes,
        }
    ]
    assert "Upstream advisory release policy failed" in stderr
