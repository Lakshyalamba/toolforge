# ToolForge implementation plan

Ten phases numbered 0 through 9. Phase 0.1 is approved. Phase 0.2 is implemented and awaiting independent acceptance. Phase 0.3 and all later work remain proposed. A phase gate permits work to advance after review. A release gate governs shipping the affected capability. Partial implementation stays behind a compatibility-preserving default or in an unmerged change until its gate passes.

## Phase 0 — Audit and stabilization

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 0.1 Audit | Pinned read-only source | Eight documents, exact revision, executed command evidence, classified findings, compatibility matrix and explicit limits |
| 0.2 Restore baseline | Approved Phase 0.1 findings. Independent acceptance pending | Core and DSPy CI profiles run without failures. DSPy-only tests declare their dependency and core behavior has explicit assertions. Coverage includes CLI subprocesses. Installed wheel/sdist, formatting, lint, types and dependency checks pass. Keep an additive locked CI profile and document actual constraint support |
| 0.3 Close first privacy defects | 0.2, approval of diagnostic behavior | Synthetic secret markers are absent from default logs and public error bodies. Shared-agent run results contain only their own invocation records across serial and concurrent paths. Capture regression tests before enabling fixes |

**Rollback requirement** — Revert each quality/config or privacy change independently. Preserve recorded pre-change behavior and reports. If redaction/isolation cannot remain effective after rollback, keep affected telemetry or agent concurrency disabled in the release configuration.

**Release gate** — Exact commit is green across required core and DSPy checks with tracked exceptions, compatible built artifacts, and privacy regressions passing. Defer release when a gate is open.

## Phase 1 — MCP and Python SDK compatibility

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 1.1 Support matrix and protocol adapter | 0.2, real stdio fixtures | Assert legacy initialization and modern discovery, version handling, capabilities, tool/resource/prompt flows and error shapes on installed distributions against the agreed SDK bounds |
| 1.2 Schema and public SDK contract | 1.1 and approved compatibility profile | Golden schemas validate under the declared dialect/profile. Runtime and schema agree on representative arguments, nullable enums and unknown fields. Test consumer imports, typing marker adoption and migration surface |
| 1.3 Transport contract | 1.1, threat model and future 2.x identity interface | Protocol metadata and transport framing have contract tests. Stdio remains default. Streamable HTTP lifecycle design specifies auth, origin validation and revision behavior before implementation in Phase 8 |

**Rollback requirement** — Preserve the legacy stdio path and previous public schema profile during migration. Version the change and retain the tested old behavior through a documented compatibility window.

**Release gate** — Published support matrix matches wire fixtures, schema fixtures, and wheel/sdist import tests. Any breaking change has an approved migration and regression window.

## Phase 2 — Deterministic execution policy

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 2.1 Canonical invocation | 1.1–1.2 and 0.3 | Controlled MCP, agent and test paths share validated dispatch. Sync/async handling and public result/exception shapes have parity fixtures. Per-call identity and deadlines travel with each invocation |
| 2.2 Policy engine | 2.1 and approved supported-route contract | Table-driven decision tests cover allow, deny, unknown risk, invalid policy, principal mismatch and default mode. Decisions have stable reasons and block dispatch before effects |
| 2.3 Policy rollout and provenance | 2.2, approved migration | Document route scope, legacy callback adaptation, principal and metadata trust. Shadow decisions are comparable to enforcement decisions. Preserve trusted direct Python use as an explicit separate boundary |

**Rollback requirement** — Keep the previous policy evaluator selectable for approved scenarios. Deploy policy versions atomically. An evaluator fault or rollback cannot silently authorize an effectful request.

**Release gate** — Identical enforced decisions across controlled routes, deny-before-effect evidence, isolation tests and approved default-mode migration.

## Phase 3 — Human approvals and model-input defenses

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 3.1 Approval receipts and state | 2.2 | Approvals bind principal, tool, canonical arguments, expiry and decision. Denial, timeout, concurrent consumption, and changed arguments have deterministic outcomes |
| 3.2 Tool metadata and output boundaries | 2.3 | Authoritative metadata is attributable to its origin. Model-visible text and results cannot grant privileges. Synthetic poisoned-metadata and prompt-injection fixtures show no unauthorized execution |
| 3.3 Operator and SDK approval flow | 3.1–3.2 | Approval status is independently observable and remains stable through retry or process restart within the supported store contract. CLI/SDK documentation matches the fixtures |

**Rollback requirement** — Pause affected approval-required invocations when the approval service is reverted. Preserve compatible state reads and invalidate incompatible outstanding receipts without executing them.

**Release gate** — Reuse and stale approval fixtures pass, only authorized approvers can decide, failures default to a safe state, and audit records have no raw credentials.

## Phase 4 — Observability and trace isolation

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 4.1 Invocation event schema | 0.3 and 2.1 | A stable run/attempt identifier correlates validated dispatch, policy, tool and result events. Schema fixtures cover nested calls and failure paths |
| 4.2 Export and retention | 4.1 | Redacted logs/metrics/traces emit through configured sinks with bounded buffers, timeouts, and explicit drop/failure metrics. Parallel runs and sink errors preserve isolation |
| 4.3 Diagnostics and operational controls | 4.2 | Telemetry can be disabled or scoped, health signals distinguish degradation, and replay inputs are versioned and access-controlled |

**Rollback requirement** — Roll back exporters and dashboard readers independently. Maintain the previous event schema reader during the compatibility period and stop exporting if a redaction check fails.

**Release gate** — Request isolation, redaction, retention limits and exporter-failure tests pass under parallel synthetic traffic.

## Phase 5 — Retrieval and optional DSPy optimization

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 5.1 Deterministic retrieval baseline | 2.3 and 3.2 | Stable top-k candidate ordering and tie behavior, no cross-scope candidate data, and reproducible fixtures without DSPy |
| 5.2 Hybrid retrieval | 5.1, approved provider and cache contracts | Semantic and lexical contributions are measurable on held-out fixtures. Missing embeddings and stale catalogs fall back predictably. Candidate ACL and provenance tests pass |
| 5.3 DSPy optimization | 5.1, 6.1 scoring contract | Compile/load artifacts with documented versioning and provenance. Missing DSPy or failed inference follows the declared fallback. Keep train/validation/test evidence distinct |

**Rollback requirement** — Restore deterministic retrieval with a configuration switch, and invalidate incompatible caches and optimized states without deleting canonical tool metadata.

**Release gate** — Approved quality/latency thresholds are met on the frozen evaluation suite, safety fixtures pass, and core installs work without provider access.

## Phase 6 — Reproducible evaluation

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 6.1 Repair score and report semantics | 0.2 and benchmark audit | Distinguish classification, selection and task completion, define failure/fallback/invalid denominators, and compare JSON/CSV/Markdown against known fixtures |
| 6.2 Version the benchmark harness | 6.1, available redacted events from 4.1 | Version datasets and case splits. Record code and environment identity, mapper/model, seed, cache mode, repetitions, latency distributions, and provider usage provenance |
| 6.3 Add release regression checks | 6.2 and supported task fixtures | CI repeats offline fixture runs and compares against committed tolerances. Provider-enabled or local-model comparisons have separate opt-in, run metadata and costs |

**Rollback requirement** — Keep previous metric/report versions readable. Freeze comparisons for a failed benchmark revision and publish corrected methodology before using new numbers.

**Release gate** — Metric definitions and denominators reproduce from fixtures. Selected quality claims have valid held-out and uncertainty evidence. No new real-provider result is required in the default CI path.

## Phase 7 — Agent execution and safe replay

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 7.1 Execution limits and failure semantics | 2.2 and 4.1 | Deadlines, cancellation, bounded concurrency, idempotency and retry rules are testable across supported execution modes. Terminal outcomes reflect whether an effect may already have occurred |
| 7.2 Replay and execution receipts | 7.1, 3.1, 4.2 | Default replay uses recorded results or mocks with zero side effects. Real reruns get fresh authorization and require explicit operator action. Receipts bind tool version and execution context |
| 7.3 Agent regression suite | 7.1–7.2 and 6.2 | Simulated rollout and interrupted runs preserve state consistency. Verify step limits, provider failures, duplicate requests and trace isolation across repeated fixtures |

**Rollback requirement** — Disable replay dispatch, preserve immutable receipts, and reconcile outstanding effects before reverting persistence or retry semantics.

**Release gate** — No-effect replay, cancellation, duplicate protection and controlled recovery tests pass on the supported agent matrix.

## Phase 8 — Remote transport, gateway and optional dashboard

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 8.1 Streamable HTTP | 1.3, 2.3 and 4.2 | Loopback and prerelease conformance fixtures cover protocol version and capabilities, auth and Origin/Host handling, request budgets, and clean shutdown |
| 8.2 Multi-server gateway | 8.1 and 3.2 | Identity, tool namespaces, upstream capability discovery, authorization and credentials are scoped per upstream/tenant. Fault and collision fixtures exercise partial availability and isolation |
| 8.3 Optional developer dashboard | 4.2 and approved read model | Read-only permission model and redacted trace views pass isolation and pagination fixtures. Optional dependency and operation do not affect headless runners |

**Rollback requirement** — Drain remote requests and disable affected routes or upstreams using configuration. Retain stdio and turn the dashboard off independently. Preserve policy enforcement and telemetry boundaries during rollback.

**Release gate** — Remote conformance and isolation tests pass, security review approves deployment defaults, and the operational rollback is exercised in a nonproduction environment.

## Phase 9 — Open-source release and maintenance

| Subphase | Dependencies | Verifiable acceptance criteria |
| --- | --- | --- |
| 9.1 Documentation and migration | Supported slices of 1–8 | Fresh-environment quick starts execute. Scope, trust assumptions, supported versions, incident contact, and per-feature migrations are explicit |
| 9.2 Supply-chain and release controls | 0.2, approved release process, verified features | Signed or attested artifacts, SBOM, hashes, locked CI, dependency/secret checks, explicit workflow permissions, and exact-tag CI artifact verification |
| 9.3 Release candidate and rollback exercise | 9.1–9.2 | Install and operate the exact candidate wheel/sdist in clean supported environments. Rehearse disable, rollback, or yank procedures in a dry run and assign ownership of exceptions |

**Rollback requirement** — Retain a previous verified artifact and documented local recovery procedure. Use versioned remediation or separately authorized yank/deployment action if a published artifact is defective.

**Release gate** — Maintainer sign-off on all applicable prior gates, exact artifact verification, documented security dispositions and separate authorization for any publish or deployment.
