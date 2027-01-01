# ToolForge goals

ToolForge should let Python developers define tools and safely expose them to MCP clients and agents. A production release should make the execution decision predictable, isolate request data, and make performance and safety claims measurable against a reproducible baseline.

## Product outcomes

| Outcome | Evidence of success |
| --- | --- |
| Reliable Python and MCP integration | A published Python/SDK/protocol/transport support matrix, installed-wheel fixtures, an explicit schema contract, and verifiable backwards compatibility |
| Deterministic authorization and human approval | Identical decisions across platform-controlled invocation routes, deny or approval before side effects, stable decision reasons, and bounded approval lifecycles |
| Resistance to model-driven misuse | Provenance-aware discovery, untrusted tool text and output, validation of selected tool and arguments, and negative fixtures with synthetic data |
| Effective tool retrieval and DSPy optimization | A deterministic baseline, optional hybrid retrieval and DSPy, held-out comparisons on shared tasks, and documented fallback behavior |
| Reliable execution and replay | Bounded execution, coherent cancellation semantics, request-local traces, and replay that suppresses effects by default |
| Operational observability | Correlated redacted events, stable error categories, coverage and benchmark artifacts, and operator-visible health indicators |
| Multi-server composition | Defined identity and policy boundaries, namespaces, upstream isolation, and an interoperable remote transport |
| Sustainable open-source releases | Reproducible CI environments, verified artifacts and provenance, actionable docs, vulnerability reporting and review, and separately authorized releases |

The developer dashboard is an optional consumer of the stable, redacted observability surface. It does not determine execution decisions. The shipping dependency set and deterministic test path should remain usable without a model provider or a dashboard.

## Phase 0.1 completion criteria

- Identify the exact checkout and inventory source, tests, examples, docs, workflows, and packaging at that revision.
- Capture test collection and outcomes for the available Python and DSPy profiles, distinguish line and branch measures, and record Ruff, Mypy, and clean-install results.
- Assess actual MCP behavior and boundaries, runtime/JSON Schema agreement, concurrency, safety controls, log exposure, dependency reproducibility, and benchmark validity with source references and synthetic evidence.
- Deliver all eight documents as review artifacts and leave the production checkout untouched. Record evidence boundaries and a proposed Phase 0.2 scope in [PROGRESS.md](PROGRESS.md).


## Phase 0.2 completion criteria

- Verify the four supported Python versions against locked minimum and current dependency profiles, both with and without DSPy.
- Require CI to surface code quality, subprocess-aware coverage, dependency advisories, wheel/sdist verification and installed MCP stdio smoke.
- Keep the Phase 0.3 privacy and runtime blockers visible. Independent acceptance must be approved before proceeding.
