"""Audit installed public distributions and reject incomplete advisory results."""

import argparse
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterable
from importlib import metadata
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NoReturn, TypedDict

from packaging.utils import InvalidName, canonicalize_name
from packaging.version import InvalidVersion, Version

LOCAL_PROJECT = "mcptoolforge"
EXCLUSION_REASON = "First-party ToolForge code is reviewed in this checkout, not audited via PyPI."
# Release qualification requires all fixes, including for deployments using SDK HTTP features.
RELEASE_POLICY = {
    # https://github.com/Kludex/starlette/security/advisories
    "starlette": {
        "GHSA-g2cf-gvmv-xqv6": Version("1.11.0"),
        "GHSA-r9ph-x68w-rx5r": Version("1.11.1"),
        "GHSA-c375-xmjr-3hg8": Version("1.11.2"),
        "GHSA-x93w-7jmp-whwp": Version("1.11.2"),
    },
    # https://github.com/Kludex/python-multipart/security/advisories
    "python-multipart": {
        "GHSA-qj86-fwff-p8c8": Version("0.0.35"),
        "GHSA-2mhv-3mch-9wvq": Version("0.0.35"),
        "GHSA-v2qr-c7qm-5hwr": Version("0.0.36"),
    },
}


class AuditError(Exception):
    """Report an audit failure without exposing raw scanner output."""


class AuditedDependency(TypedDict):
    name: str
    version: str
    advisories: list[str]


class PolicyViolation(TypedDict):
    name: str
    version: str
    minimum: str
    missing_fixes: list[str]


def package_pin(name: object, version: object) -> tuple[str, Version]:
    if not isinstance(name, str) or not isinstance(version, str):
        raise AuditError("Dependency metadata must include a package name and version.")
    try:
        return canonicalize_name(name, validate=True), Version(version)
    except (InvalidName, InvalidVersion):
        raise AuditError(
            "Dependency metadata contains an invalid package name or version."
        ) from None


def installed_inventory(
    distributions: Iterable[metadata.Distribution],
) -> tuple[dict[str, Version], list[dict[str, str]]]:
    expected: dict[str, Version] = {}
    for dist in distributions:
        try:
            name, version = package_pin(dist.metadata["Name"], dist.version)
        except KeyError:
            raise AuditError("Installed dependency metadata is missing a package name.") from None
        if name in expected:
            raise AuditError(f"Duplicate installed distribution: {name}.")
        expected[name] = version

    project = expected.pop(LOCAL_PROJECT, None)
    if not expected:
        raise AuditError("The public dependency inventory is empty.")
    if project is None:
        raise AuditError("ToolForge is missing from the environment being audited.")

    return expected, [{"name": LOCAL_PROJECT, "version": str(project), "reason": EXCLUSION_REASON}]


def check_release_policy(expected: dict[str, Version]) -> list[PolicyViolation]:
    violations: list[PolicyViolation] = []
    for name, fixes in RELEASE_POLICY.items():
        version = expected.get(name)
        if version is None:
            raise AuditError(f"Installed inventory is missing required dependency {name}.")
        missing_fixes = sorted(advisory for advisory, patched in fixes.items() if version < patched)
        if missing_fixes:
            violations.append(
                {
                    "name": name,
                    "version": str(version),
                    "minimum": str(max(fixes.values())),
                    "missing_fixes": missing_fixes,
                }
            )
    return violations


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise AuditError("Scanner JSON contains duplicate object fields.")
        result[key] = value
    return result


def reject_constant(_: str) -> NoReturn:
    raise AuditError("Scanner JSON contains an invalid numeric literal.")


def validate_scan(raw: bytes, expected: dict[str, Version]) -> list[AuditedDependency]:
    try:
        report = json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise AuditError("Scanner output is not valid JSON.") from None
    if not isinstance(report, dict) or not isinstance(report.get("dependencies"), list):
        raise AuditError("Scanner JSON must contain a dependency list.")

    audited: dict[str, AuditedDependency] = {}
    for row in report["dependencies"]:
        if not isinstance(row, dict):
            raise AuditError("Scanner dependency entries must be objects.")
        if "skip_reason" in row:
            # Scanner skip reasons may include URLs. Use only the validated name in diagnostics.
            try:
                skipped_name = canonicalize_name(row["name"], validate=True)
            except (KeyError, TypeError, InvalidName):
                raise AuditError("The scanner returned a malformed skipped dependency.") from None
            raise AuditError(f"The scanner skipped {skipped_name}.")
        name, version = package_pin(row.get("name"), row.get("version"))
        if name in audited:
            raise AuditError(f"The scanner reported {name} more than once.")
        if name not in expected:
            raise AuditError(f"The scanner reported unexpected dependency {name}.")
        if version != expected[name]:
            raise AuditError(f"The scanner audited {name}=={version}, expected {expected[name]}.")

        vulns = row.get("vulns")
        if not isinstance(vulns, list):
            raise AuditError(f"The scanner did not supply an advisory list for {name}.")
        ids = set()
        for vuln in vulns:
            advisory_id = vuln.get("id") if isinstance(vuln, dict) else None
            if not isinstance(advisory_id, str) or not re.fullmatch(
                r"[A-Za-z0-9_.-]{1,100}", advisory_id
            ):
                raise AuditError(f"The scanner supplied an invalid advisory identifier for {name}.")
            ids.add(advisory_id)
        audited[name] = {"name": name, "version": str(version), "advisories": sorted(ids)}

    if missing := expected.keys() - audited.keys():
        raise AuditError(f"Scanner report is missing {', '.join(sorted(missing))}.")
    return [audited[name] for name in sorted(audited)]


def run_scanner(pins: Path, cache: Path) -> subprocess.CompletedProcess[bytes]:
    # Preserve proxy and CA settings. Use explicit scanner flags.
    env = {name: value for name, value in os.environ.items() if not name.startswith("PIP_AUDIT_")}
    return subprocess.run(
        [
            sys.executable,
            "-I",
            "-m",
            "pip_audit",
            "--strict",
            "--no-deps",
            "--disable-pip",
            "--timeout=15",
            "--progress-spinner=off",
            "--vulnerability-service=pypi",
            "--format=json",
            "--desc=off",
            "--aliases=off",
            "--cache-dir",
            str(cache),
            "--requirement",
            str(pins),
        ],
        env=env,
        capture_output=True,
        timeout=240,
        check=False,
    )


def audit(report_dir: Path, distributions: Iterable[metadata.Distribution]) -> int:
    report_dir.mkdir(parents=True, exist_ok=True)
    report: dict[str, object] = {
        "status": "failed",
        "service": "pypi",
        "expected_count": 0,
        "excluded": [],
        "dependencies": [],
        "policy_violations": [],
    }
    pins = report_dir / "dependencies.txt"
    pins.write_text("", encoding="utf-8")
    try:
        expected, exclusions = installed_inventory(distributions)
        report.update(expected_count=len(expected), excluded=exclusions)
        violations = check_release_policy(expected)
        report["policy_violations"] = violations
        pins.write_text(
            "".join(f"{name}=={expected[name]}\n" for name in sorted(expected)), encoding="utf-8"
        )
        with TemporaryDirectory(prefix="toolforge-advisories-") as scratch:
            try:
                scan = run_scanner(pins, Path(scratch))
            except subprocess.TimeoutExpired:
                raise AuditError("The advisory scanner timed out.") from None
            except OSError:
                raise AuditError("The advisory scanner could not be started.") from None

        report["scanner_exit"] = scan.returncode
        try:
            audited = validate_scan(scan.stdout, expected)
        except AuditError as exc:
            if scan.returncode:
                raise AuditError(
                    f"Scanner exited {scan.returncode} without a complete report: {exc} "
                    "Check scanner execution and PyPI connectivity."
                ) from None
            raise

        report["dependencies"] = audited
        affected = [
            f"{row['name']}=={row['version']} ({', '.join(row['advisories'])})"
            for row in audited
            if row["advisories"]
        ]
        if affected:
            raise AuditError(f"Unresolved advisories: {', '.join(affected)}.")
        if scan.returncode:
            raise AuditError(f"Scanner execution failed (exit {scan.returncode}).")
        if violations:
            details = [
                f"{row['name']}=={row['version']} requires >= {row['minimum']} "
                f"({', '.join(row['missing_fixes'])})"
                for row in violations
            ]
            raise AuditError(f"Upstream advisory release policy failed: {', '.join(details)}.")

        report["status"] = "passed"
        print(
            f"Audited all {len(expected)} expected public dependencies. "
            "Both the release policy and PyPI scan passed."
        )
    except AuditError as exc:
        report["error"] = str(exc)
        print(f"Dependency advisory gate failed: {exc}", file=sys.stderr)

    (report_dir / "advisories.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return int(report["status"] != "passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path)
    raise SystemExit(audit(parser.parse_args().report_dir, metadata.distributions()))
