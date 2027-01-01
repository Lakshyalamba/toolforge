# Phase 0 progress and handoff

**Phase 0.1 approved. Phase 0.2 implemented and locally verified. Independent acceptance pending.**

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

Run the commands in [docs/testing.md](docs/testing.md) from a clean checkout of the feature branch and compare the results with [BASELINE.md](BASELINE.md). Confirm the 16 profiles, documented core-only skips, both per-profile coverage floors, clear advisory results, Twine validation, and installed wheel/sdist lifecycle checks. Review [PLANS.md](PLANS.md) for the Phase 0 release gate. Obtain maintainer approval of independent acceptance before Phase 0.3, merging or publishing.
