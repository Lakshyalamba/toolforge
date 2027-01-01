# ToolForge repository audit and disposition

Audited `Lakshyalamba/toolforge` on `main` at `1e25a7757a086d458c780d3b766f2105b83e510e`. The checkout was clean and remained read-only. All 100 tracked files were inventoried. Review covered 51 package modules, 24 test modules, four examples, six files under `docs/`, repository documentation, project configuration, CI/release workflows and templates. The tracked binary `.DS_Store` was included in the inventory and secret scan. Existing contribution, release and run instructions were treated as repository material under review.

**Phase 0.1 release assessment.** The tested current DSPy-enabled profile is healthy for the existing suite and the tested stdio flows. The core CI profile fails, the package allows an MCP version with five advisories and a DSPy version that failed to import in a valid resolution, and application-level privacy and authorization differ across execution paths. Release approval should depend on addressing the affected gates in [PLANS.md](PLANS.md). [BASELINE.md](BASELINE.md) records command results, exact counts and environment details.

A **confirmed defect** has a measured mismatch, a verified dependency advisory, or direct code evidence against an existing contract. A **confirmed gap** describes scope that the snapshot does not provide. A **risk** has a credible code or design basis with runtime impact still unverified. Severity reflects the stated usage and exposure.

## Defects and confirmed gaps

| ID | Priority / status | Finding and evidence | Disposition |
| --- | --- | --- | --- |
| A01 | High, confirmed defect | The workflow’s core-plus-dev job installs `.[dev]` then runs unfiltered Pytest (`.github/workflows/ci.yml`, core job). On 3.11.17 and 3.14.2 the result was 192 pass, 12 fail and 2 skip. Most failed tests require DSPy. The CLI missing-dataset assertion also conflicts with its DSPy-first check. The deterministic package smoke passed. | 0.2. Isolate dependency-specific tests and add explicit core fallback assertions. Keep a full, visible matrix. |
| A02 | High, confirmed dependency exposure | The allowed floor `mcp>=2.0.0` admits five known advisories. `pip-audit` flagged all five at 2.0.0. The same advisory source was clear for the tested 2.4.1 resolution. See below for SDK feature scope. | 0.2. Approve and test a patched 2.x floor, record supported ceilings and add an advisory gate. |
| A03 | High, confirmed compatibility defect | `dspy-ai==2.5.0` resolved successfully with `litellm==1.116.0`. Pytest stopped with 20 collection errors because DSPy initializes a disk cache type the resolved LiteLLM rejects. Eager intelligence imports propagate the non-`ImportError` into core modules (`src/toolforge/__init__.py:17`, `intelligence/__init__.py`, `intelligence/modules.py`). | 0.2. Test the supported bounds, constrain the supported profile with approval and keep core import independent from a broken optional provider. |
| A04 | High, confirmed sensitive-data exposure | Both built-in logging middleware variants interpolate raw argument dictionaries at INFO (`middleware/logging.py:11,23`). The runner installs an INFO stderr handler on import (`mcp/server.py:14–19`). The probe observed a synthetic argument in configured logging. `execution.py:25` and `mcp/adapter.py:153–183` propagate raw exception text into logs and MCP tool errors. Resource and prompt paths have comparable source-level error formatting. | 0.3. Use safe default logging and error envelopes. Check output contract and document any behavior migration. |
| A05 | High, confirmed concurrent isolation defect | A `ToolForgeAgent` binds one `ToolTrace` into adapters and takes list slices by length before each run (`intelligence/agent.py:88–94,114–140`, `intelligence/tools.py:54–86`). With two synchronous runs forced to overlap, both results contained both calls. Serial slicing passed. Arguments and results remain in ordinary records. | 0.3. Isolate runs and test concurrency/serialization. Move retention, event schema and export controls to Phase 4. |
| A06 | High for effectful tools, confirmed scope gap | The DSPy callback is optional and enforces a decision only inside its adapter (`intelligence/tools.py:128–182`). MCP dispatch and `MCPTestClient` have separate invocation logic, and direct Python `Tool.__call__` calls `fn`. A safe synthetic tool was denied by a configured DSPy gate and accepted by the other tested paths. A gate error also returns text with the original exception. | Phase 2. Define controlled invocation routes and preserve trusted direct Python behavior. Add deterministic authorization and shared context before Phase 3 approval workflows. |
| A07 | Medium, confirmed schema/runtime mismatch | Both Draft 7 and 2020-12 accepted the audited generated schema structurally. `schema.py:40–62,87–101,108–131` omits `$schema` and root `additionalProperties`. Nullable enum values can be blocked by the emitted `enum`; `validation.py:100–134,150–172` accepts enum names and rejects extra keys and integral JSON floats for annotated integers. Probe results matched the code. The docs assert Draft 7; current MCP defaults to 2020-12. | 1.2. Adopt an explicit profiled contract and version any behavior change. [Current MCP tools schema rules](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), [JSON Schema validation](https://json-schema.org/draft/2020-12/json-schema-validation) |
| A08 | Medium, confirmed protocol/documentation gap | Stdio is the only wired transport (`config.py:202–213`, `server.py:44–51`, `mcp/server.py:89–96`, empty transport package). README and architecture docs advertise SSE. Both tested SDKs serve modern and legacy wire flows. Modern server identity uses an empty version while legacy reports 0.1.0. ToolForge still constructs legacy `InitializationOptions`, but the tested SDK bridge handles modern requests. | 0.2 documentation and smoke fixtures. 1.1 aligns metadata and documents revision support. HTTP belongs in 8.1. [MCP transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports), [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) |
| A09 | Medium, confirmed CLI and API documentation defects | README and `docs/getting-started.md` use a positional file for `run`; parser requires `--file` (`cli/main.py:56–62`). The DSPy guide uses `ToolForgeAgent(tools=…)` and fields `selected_tool` / `output`; actual constructor uses `server_or_tools` and public result fields include `response`, `tool_calls` and `tools_used` (`intelligence/agent.py:34–80`). | 0.2. Test and correct documentation against installed packages. Preserve public signatures unless migration is approved. |
| A10 | Medium, confirmed quality and reproducibility gaps | `pyproject.toml:1–43` uses unbounded floors for direct/extras/dev dependencies, unpinned Hatchling, and no committed lock or constraints. MCP’s transitive AnyIO floor also exceeds the direct AnyIO declaration in both examined MCP pins. CI floats tools and transitive versions. CI has format/lint/Mypy, tests, build and Twine, with no coverage, vulnerability or secret gate. The publish workflow builds separately on a published release, uses mutable action refs and lacks an explicit verified-artifact handoff. Dependabot and PyPI OIDC are present. | 0.2. Lock the CI profiles, add coverage/audit gates, test allowed versions explicitly. Phase 9 covers provenance and verified promotion. |
| A11 | Medium, confirmed benchmark correctness defects | `intelligence/benchmark/runner.py:96–194` calls `map_tool` only and labels a composite semantic score “mapping accuracy.” Intent-only input scored 0.5 without selection, static pass-through counted as fallback, and 10 swallowed mock inference errors reported a 0% failure rate. The core CLI still named a “DSPy-Enhanced” arm that used static fallback. `benchmark/models.py:142–158,208–223` uses DSPy totals as Markdown token/call deltas when the baseline is nonzero. | 6.1. Define task-specific metrics and opportunity-based denominators, explicitly record disabled/failed model outcome and reconcile all exporters. |
| A12 | Medium, confirmed optimizer/config inconsistencies | `cli/commands.py:513–542` evaluates on the train set when no nonempty validation set is available, constructs the evaluator without using configured `metric_threshold`, and prints `None` in the final config hint when it actually used `optimized_mapper.json`. `intelligence/optimizer.py:42–94` accepts `valset` but does not send it to compilation. Config accepts `optimization.enabled` and `cache_dir` with no CLI enforcement/use as described. The docs imply a DSPy model is required on startup; `config.py:100–106,153–170` permits omission. | 0.2 document verified behavior. Phase 5/6 define the optimizer and evaluation contract before changing semantics. |
| A13 | Medium, confirmed evaluation parity gap | `MappingEvaluator._get_prediction` calls a DSPy mapper’s private enricher directly when available (`intelligence/evaluator.py:72–103`). This skips threshold, cache and fallback semantics of `map_tool`. The evaluator and benchmark also use different defaults and accuracy denominators. `map` and `evaluate` disagree when DSPy is explicitly enabled but absent, verified with a synthetic project. | 0.2 document profile behavior. Phase 6 aligns public evaluation with the intended mapper contract and separates raw predictor scoring. |
| A14 | Low to medium, confirmed documentation/packaging gaps | `docs/architecture.md` shows a linear enrichment-to-MCP path, says “structured logging”, advertises a `toolforge.generators` extension point absent from the package, and includes an unsupported static timing estimate. In practice the MCP adapter uses original registry metadata and built-in logs are free text. `CONTRIBUTING.md` suggests generators and `Tool.semantics`, a model field found on `ToolMappingResult` instead. The wheel does not contain `py.typed`. `SECURITY.md` includes a placeholder contact fallback. | 0.2 documentation corrections. 1.2 assess typed-distribution contract. Phase 9 verifies private reporting and release docs. |

### Allowed MCP minimum advisory results

All five entries were reported by PyPI for `mcp==2.0.0`. Published advisory data lists **2.2.0** as the patched 2.x release for each. The audit did not reproduce any vulnerability against a running target. The current ToolForge runner serves stdio and the production paths inspected here do not implement an HTTP MCP client or remote authentication. The flagged packages remain relevant to consumers who use those SDK surfaces and to future gateway/HTTP plans.

| CVE | SDK area | Advisory |
| --- | --- | --- |
| CVE-2026-59951 | Streamable HTTP server resource exhaustion | [GHSA-84m7-p3x7-pcfv](https://github.com/advisories/GHSA-84m7-p3x7-pcfv) |
| CVE-2026-116685 | Remote HTTP client redirect handling | [GHSA-5h93-6whr-6q8j](https://github.com/advisories/GHSA-5h93-6whr-6q8j) |
| CVE-2026-116684 | Server bearer-token resource validation | [GHSA-w4fh-qvv9-3v23](https://github.com/advisories/GHSA-w4fh-qvv9-3v23) |
| CVE-2026-116686 | Remote schema reference handling on the client | [GHSA-rwrf-2pqf-9j8j](https://github.com/advisories/GHSA-rwrf-2pqf-9j8j) |
| CVE-2026-115563 | OAuth client credential routing | [GHSA-qx49-fqc8-xw99](https://github.com/advisories/GHSA-qx49-fqc8-xw99) |

## Design risks to investigate

- **Execution and lifecycle parity.** `mcp/adapter.py`, `execution.py`, `testing/client.py` and `intelligence/tools.py` duplicate invocation and error/serialization logic. Sync handlers run inline and the DSPy async bridge waits synchronously on a worker when called inside an active loop. Startup hooks run before the runner’s shutdown-protected block. Investigate slow-handler isolation, cancellation and partial startup cleanup against a defined contract. Existing tests exercise happy-path sequential hooks and separate middleware shapes.
- **Registry, signatures and wire shape.** `registry.py:128–156` stores signature kinds while execution uses keyword-only dispatch. Positional-only, variadic, dynamic defaults, mixed enums, advanced typing, result shape and entire-list schema failure need explicit support/negative cases. Core APIs expose underlying mutable tags/metadata/parameters. Tool or catalog mutation during serving has no documented concurrency contract. Dict tool output is rendered with Python `str()` in the text block and with separate structured content. Full schema/output/cursor/cancellation conformance was not tested.
- **Model-trust and cache boundaries.** `dspy_mapper.py:78–129,165–214` caches by tool name, docstring and schema. Cache entries lack model/policy provenance and limit, and can store a transient fallback; simultaneous identical requests can race. Enrichment confidence can default to 1.0 when missing or nonnumeric. The built-in gate consults declared metadata/tags and model classifications are advisory. Input text and metadata are sent to the provider by design. Treat them as untrusted and test malformed predictions and tenant/run scoping before sharing provider-backed components.
- **Trusted project loading.** `project.py:25–98,109–139` executes an operator-selected Python entry point. The working directory/configuration and module are part of the trust boundary, including for inspection and mapping commands. Top-level DSPy config key checks are narrow and do not enforce general secret hygiene. `optimizer.py:148–173` passes state to DSPy; the audit established no unsafe deserialization behavior. Document accepted artifact provenance and test parsing bounds and state validation.
- **Benchmark validity.** The default 10 examples are hand-authored classification cases, with nominal aliases and broad substring matching (`intelligence/metrics.py:35–58`). A fixed description-length bonus is a proxy, not a content quality check. The static mapper supplies no semantic labels, so its 0.0 default score is structurally unsurprising. The runner measures one sequential sample pass and derives LLM call/token counts from global LM history deltas. This can mix concurrent activity, miss cache distinctions and hide usage when histories are truncated. The repo lacks frozen splits, controlled cold/warm runs, repeated trials, model and dataset provenance, uncertainty and effectful agent-task evidence. No quality or performance uplift is established.
- **Release governance and tracked metadata.** Workflow jobs use sensible CI read versus publish/OIDC separation and weekly Dependabot. Private advisory setting, branch protection, hosted historical checks and PyPI environment settings were outside the local audit. Remove tracked desktop metadata and confirm release ownership in an approved maintenance phase.

## Recommended Phase 0.2 scope

1. Get the existing core and DSPy test profiles green on the agreed Python matrix. Report subprocess-aware line and branch coverage and enforce new privacy/compatibility checks as they are added.
2. Qualify a patched MCP 2.x minimum and supported DSPy versions in clean environments. Add a reproducible CI dependency profile and public dependency advisory checks. Confirm the bounds and any compatibility migration with the maintainer.
3. Add installed wheel/sdist and real stdio fixture gates. Capture baseline regressions for raw arguments/errors and concurrent trace attribution. Correct current state, CLI and transport documentation without expanding the product surface.
4. Keep the privacy behavior changes in 0.3 unless the maintainer explicitly approves pulling the narrowly scoped fixes into 0.2. Phase 2 and later own the shared execution and policy features.

Release readiness still depends on core CI repair, supported dependency bounds, privacy/isolation fixes and validation of exact workflow runs on the intended platform. See [PROGRESS.md](PROGRESS.md) for verification boundaries and approval status.


## Phase 0.2 disposition

| Finding | Status |
| --- | --- |
| A01 | Core profiles pass with explicit DSPy-runtime skips. Original tests of real DSPy continue to run in the full profiles. Mocked benchmark coverage runs on both profiles. |
| A02 | Replaced the allowed MCP 2.0 floor with 2.2.0. Resolved public profiles were also qualified with AnyIO 4.14.2 and HTTPX2/HTTPCore2 2.12.0 or later tested pins. The original five advisories are absent from all qualified scans. |
| A03 | Core and static CLI paths no longer require importing DSPy at startup. The extra now resolves the canonical DSPy package at 3.5.1 or a compatible 3.5 patch. A broken or missing transitive install raises its original error when DSPy is explicitly used. |
| A04–A06 | Open. Raw diagnostics, cross-run trace mixing, and execution-route policy gaps retain their release implications. |
| A07–A08 | Open. Real stdio regression tests and transport documentation shipped. Schema agreement, modern server metadata, full conformance and remote transport remain later work. |
| A09 | Corrected the quick start invocation and agent constructor/results documentation. |
| A10 | CI profile locks, audited dependencies, separate line/branch gates and clean package smoke tests are implemented. Hosted CI, provenance, secret-gate rollout and exact-artifact release promotion remain open. |
| A11–A14 | Benchmark/optimizer semantics, typed packaging and security contact settings remain open. Current implementation and limitations are documented, and the provider-free benchmark fixture runs in core CI. |
| A15 | New observation. A dataset row can omit `description`, but static evaluation supplies the resulting empty description as an explicit Tool description, causing registration to reject it. Reproduced while testing static evaluation. Track input normalization with A13 in Phase 6. |

The first Phase 0.2 floor candidates were rejected. AnyIO 4.9/4.10 were affected by CVE-2026-63374 and CVE-2026-64847, fixed in 4.14.2. HTTPX2 2.6 and HTTPCore2 2.6 were affected by CVE-2026-84378 through CVE-2026-84382 across the two packages. The HTTPX2 2.12.0 profile resolved HTTPCore2 2.12.0 and cleared the scan. DSPy 3.5.0 installed orjson 3.13.0 and the advisory scan flagged CVE-2026-111182, CVE-2026-111186, CVE-2026-111189 and CVE-2026-120506. The advisory feed listed no patched orjson release for those reports. DSPy 3.5.1 omits orjson and avoids that dependency. The remote/TLS SDK findings are applicable when those upstream transport features are used. ToolForge’s tested stdio traffic does not call those remote paths. These are dependency advisory findings, and no vulnerability exploit was exercised. [AnyIO advisory](https://github.com/advisories/GHSA-82r6-8w77-94w6), [HTTPX2 advisory](https://github.com/advisories/GHSA-8xx6-hgc6-gc2m), [orjson advisory](https://github.com/advisories/GHSA-gxwc-9pfr-x84p)


## Phase 0.2 R1 disposition

- **AC-01 was reproduced and remediated locally.** The prior wheel accepted
  Starlette 1.3.0 and python-multipart 0.0.29 in an ordinary resolver dry run.
  MCP 2.x already installs these libraries. Published metadata now requires
  Starlette >=1.3.1 and python-multipart >=0.0.31 to close the observed
  transitive lower-bound gaps. The rebuilt wheel rejected each affected pin
  with MCP 2.2.0 and 2.4.1, with and without DSPy. The qualified minimum
  profile exercises the new floors. The current profile retains 1.11.2 and
  0.0.37. [Starlette CVE-2026-54283](https://github.com/advisories/GHSA-82w8-qh3p-5jfq), [python-multipart CVE-2026-53538](https://github.com/advisories/GHSA-6jv3-5f52-599m), [CVE-2026-53539](https://github.com/advisories/GHSA-5rvq-cxj2-64vf), [CVE-2026-53540](https://github.com/advisories/GHSA-v9pg-7xvm-68hf)
- **AC-02 was reproduced and remediated locally.** The prior auditor exited 0
  for an empty input. `ci/audit_dependencies.py` now requires a nonempty
  installed inventory and a complete matching scan with zero skips or known
  advisories. It separates scanner stderr from sanitized evidence and fails
  on scanner execution, network and format errors. Thirty-one adversarial
  test cases plus real advisory and connection-failure controls exercised
  the gate.
- The 16 locked and 20 ordinary unlocked profile scans each included every
  expected public package and found zero known advisories. These are
  point-in-time findings about the measured installations.
- **A04–A06 remain open.** Raw argument logging, exception exposure, trace
  contamination and inconsistent authorization remain production release
  blockers. The implementation changes in R1 are limited to dependency
  metadata and validation tooling. Fresh independent acceptance is pending.

## Phase 0.2 R2 disposition

The R1 wheel was reproduced accepting Starlette 1.3.1 even though the
maintainer's advisories identify it as affected. The PyPI audit returned
no findings for that version during independent acceptance. R2 raises
the published Starlette floor to `>=1.11.2` and pins the minimum profile
to 1.11.2. The same upstream review found three published advisories that
cover the previous python-multipart minimum of 0.0.31. R2 raises its floor
to `>=0.0.36` and pins 0.0.36 in the minimum profile.

| Starlette advisory | Affected versions | First patched |
| --- | --- | --- |
| [GHSA-g2cf-gvmv-xqv6](https://github.com/Kludex/starlette/security/advisories/GHSA-g2cf-gvmv-xqv6) | `>=0.12.5,<1.11.0` | `1.11.0` |
| [GHSA-r9ph-x68w-rx5r](https://github.com/Kludex/starlette/security/advisories/GHSA-r9ph-x68w-rx5r) | `>=0.1.3,<1.11.1` | `1.11.1` |
| [GHSA-c375-xmjr-3hg8](https://github.com/Kludex/starlette/security/advisories/GHSA-c375-xmjr-3hg8) | `>=0.8.5,<1.11.2` | `1.11.2` |
| [GHSA-x93w-7jmp-whwp](https://github.com/Kludex/starlette/security/advisories/GHSA-x93w-7jmp-whwp) | `>=0.1.8,<1.11.2` | `1.11.2` |

| python-multipart advisory | Affected versions | First patched |
| --- | --- | --- |
| [GHSA-qj86-fwff-p8c8](https://github.com/Kludex/python-multipart/security/advisories/GHSA-qj86-fwff-p8c8) | `<0.0.35` | `0.0.35` |
| [GHSA-2mhv-3mch-9wvq](https://github.com/Kludex/python-multipart/security/advisories/GHSA-2mhv-3mch-9wvq) | `>=0.0.7,<0.0.35` | `0.0.35` |
| [GHSA-v2qr-c7qm-5hwr](https://github.com/Kludex/python-multipart/security/advisories/GHSA-v2qr-c7qm-5hwr) | `<0.0.36` | `0.0.36` |

The versioned release policy applies the upstream patched versions to the
installed inventory independently of PyPI. The gate requires a complete clean
scan as well as a clean policy result. A live PyPI control returned no
findings for either R1 pin. The release policy rejected both. These are
dependency findings for HTTP features in the SDK's dependency stack.
ToolForge's qualified runner uses stdio. A04–A06 still block production
safety claims for sensitive or privileged workflows.
