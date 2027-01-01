# Phase 0 progress and handoff

**Phase 0.2 R2 independent acceptance returned CONDITIONAL PASS. Hosted CI is pending.**

The audit began on `main` at `1e25a7757a086d458c780d3b766f2105b83e510e`, tree `0076f56952bb3c74a5ae745fb258f16a0c7777ff`. Phase 0.1 documents were originally workspace outputs only. Phase 0.2 brought them into the isolated `feat/toolforge-baseline-stabilization` worktree. The main checkout and its ignored local environments were preserved.

## Completed in Phase 0.2

- Qualified minimum and current dependency profiles for CPython 3.11, 3.12, 3.13 and 3.14, both core-only and with DSPy.
- Verified that core imports and static evaluation survive unavailable optional dependencies. Tests of actual DSPy behavior remain active in full profiles. Core profiles assert the dependency-error paths.
- Rejected vulnerable candidate floors and audited the patched resolutions from the actual installed package lists.
- Added locked CI matrices, Ruff, Mypy, subprocess-aware coverage gates, advisory auditing, packaging and clean-install MCP stdio verification.
- Verified each distribution in separate core and DSPy environments. Legacy and modern stdio flows exercised tools, resources and prompts, with startup and clean shutdown.
- Corrected supported-transport, CLI and DSPy API examples. [AUDIT.md](AUDIT.md) and [BASELINE.md](BASELINE.md) retain both phases’ evidence.

## Release blockers and remaining verification

- **A04, A05 and A06** remain open. Raw arguments and exception text, cross-run traces, and incomplete policy coverage block production safety claims for sensitive/privileged workflows.
- **A07 and A08** remain open where schema/runtime behavior and modern server metadata differ. The installed stdio tests are targeted conformance cases. Full protocol certification, remote transport and third-party MCP hosts require later coverage.
- Benchmarks and optimizer parity issues are tracked by A11–A13 and A15. No real-provider or production performance measurement was made.
- The matrix ran on macOS arm64. The Ubuntu workflow passed local YAML/expression validation with actionlint. Hosted CI, repository branch protection, private advisory settings and PyPI release controls are outside the local verification.
- The advisory scans are point-in-time coverage for the resolved profiles. GitHub Actions and package publication were not triggered.

## Independent acceptance and next approval

Reviewed the exact implementation commit `080fafe7ba0184241675b65831ebd9250fd25e1d`
from fresh archives and environments. All 16 locked profiles passed their tests,
coverage floors and public dependency scans. All eight fresh artifact installs
and 24 installed CLI/stdio checks passed. The 3.14.2 fresh-run coverage was
81.81% line / 73.39% branch in core and 85.61% / 76.05% with DSPy, below the
earlier reported figures and above the Phase 0.1 baselines.

The built wheel still resolves with known-affected Starlette 1.3.0 and
python-multipart 0.0.29 when the CI lock is absent. The advisory workflow
also accepts a zero-package inventory. Both are acceptance blockers. Fix the
released constraints, make the inventory gate fail closed, correct the coverage
record and submit the new revision for independent re-review. The synthetic
logging, exception, trace and authorization findings remain production release
blockers. Hosted CI was not run.

The full independent review is in `PHASE_0_2_ACCEPTANCE.md` in the review outputs.
This is a documentation-only handoff; the implementation branch tip is unchanged.


## Phase 0.2 R1 remediation

Both independent findings were reproduced against `080fafe7ba0184241675b65831ebd9250fd25e1d`.
The new wheel excludes the affected Starlette and python-multipart pins.
The advisory gate now checks complete installed inventories and rejects
empty, mismatched, skipped, malformed or failed scans. The 16 locked
profiles passed, and 20 ordinary unlocked installs passed metadata checks,
runtime smoke tests and complete advisory scans. The eight locked artifact
installations and 24 installed CLI/stdio checks passed.

Fresh Python 3.14.2 coverage remained 81.81% line / 73.39% branch for core
and 85.61% / 76.05% for DSPy. A scratch replay reproduced the previously
inflated figures by reusing an aggregate coverage file. CI now erases
coverage data before measurement. The thresholds and measured source
remain the same.

See `PHASE_0_2_R1_REPORT.md` in the review outputs. Hosted CI has no run
evidence for this work. Wait for a fresh independent review before Phase 0.3.

## Phase 0.2 R1 independent acceptance

The independent review audited `1d47241a3ac61faf6225840b97bdf5c0cad58796`
from an immutable snapshot. The rebuilt wheel rejected all 12 previously
affected resolver combinations. The validated advisory gate passed all 31
regression tests and behaved as expected in ten independent synthetic
controls, an advisory lookup against public PyPI, and a forced connection
failure. All 16 locked compatibility profiles, 20 unlocked installs,
eight locked artifact installs and 24 installed CLI/stdio checks passed.
Fresh coverage matches the previous independent measurements and exceeds all
floors. Replaying the old aggregate reproduced the historical inflation.

The rebuilt wheel still allows Starlette `1.3.1`, which is in two published
upstream advisory ranges and is selected by the locked and unlocked minimum
profiles. The configured PyPI advisory service returned no findings for that
version during the review. The affected features are HTTP multipart parsing
and Windows NTFS static-file serving. The installed ToolForge checks exercised
stdio. Raise the Starlette metadata and minimum lock floor to a qualified
patched release, verify a supplementary advisory source or release check,
and resubmit the revision for independent acceptance.
[Multipart advisory](https://github.com/Kludex/starlette/security/advisories/GHSA-g2cf-gvmv-xqv6),
[Windows advisory](https://github.com/Kludex/starlette/security/advisories/GHSA-x93w-7jmp-whwp).

A04–A06 remain open for production security. Hosted CI and release controls
remain unverified. See `PHASE_0_2_R1_ACCEPTANCE.md` in the review outputs for
the evidence and reproduction commands. The R1 review did not change the
branch tip. Publication and Phase 0.3 remained on hold for approval.

## Phase 0.2 R2 remediation

R2 raises the Starlette floor to `>=1.11.2` and the python-multipart floor
to `>=0.0.36`, pins both exact floors in the minimum profile and extends
the CI advisory gate with seven vendor advisory rules. The PyPI scanner
and exact inventory check remain required. The package verifier checks
wheel and sdist metadata before the installed CLI and stdio checks.

All 16 locked profiles and 20 unlocked installs passed both advisory checks.
The original 31 advisory tests and 12 R2 cases passed. Eight clean artifact
installs, 24 installed CLI and stdio checks, and both coverage floors passed.

See `PHASE_0_2_R2_REPORT.md` in the review outputs for commands and
qualification evidence. A04–A06 remain production release blockers.
Fresh independent acceptance is required before advancing. Hosted CI
and publication remain separate approval steps.

## Phase 0.2 R2 independent acceptance

Audited `ba07dba728b17e4ffb2d9bfde9ce0405388a6688` from a fresh archive.
The security-first gate cleared Starlette 1.11.2 and python-multipart 0.0.36
against the reviewed upstream evidence. Both artifacts enforce these floors,
and 48 affected resolver combinations were rejected. The upstream policy
blocked both former R1 pins even with a complete, clean PyPI response.
All 43 advisory tests and 11 independent synthetic controls behaved as
expected. Complete advisory scans passed in the 16 locked and 20 unlocked
profiles.

The locked suite collected 255 unique cases and reproduced 3,984 passes,
96 expected core-only DSPy skips and zero failures across Python 3.11–3.14.
Coverage, quality gates, eight clean artifact installs and 24 installed CLI
and stdio checks passed locally. See `PHASE_0_2_R2_ACCEPTANCE.md` in the
review outputs for the evidence and commands.

The exact R2 commit is ready for GitHub branch publication and hosted CI
verification after explicit maintainer approval. A feature-branch push alone
does not trigger this workflow. Hosted Ubuntu CI remains unverified. Keep
package publication and Phase 0.3 on hold. A04–A06 remain production blockers
for raw arguments, internal exception text, cross-run traces and inconsistent
authorization.
