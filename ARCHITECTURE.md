# Architecture assessment

Baseline at `1e25a7757a086d458c780d3b766f2105b83e510e`. The design decisions below are proposals for review and sequencing.

## Existing boundaries

```text
Trusted project module / dataclasses / decorators
  -> tool, resource and prompt registries
  -> Tool.input_schema (annotation-derived each time)
  -> MCPServerRunner -> low-level MCP SDK + stdio -> MCPAdapter
                                              -> resource and prompt handlers
                                              -> optional middleware -> validated tool callable
                                              -> execute_tool when middleware is absent

MCPTestClient -> independent in-process invocation and result normalization
CLI           -> trusted module import -> inspect/list/run or intelligence commands
CLI/SDK       -> StaticToolMapper or DSPyToolMapper -> evaluation / optimizer / benchmark
ToolForgeAgent -> DSPy ReAct -> DSPyToolAdapter -> separate validation and tool call
                                                -> optional callback and shared trace
```

- Registry and decorators derive metadata and parameter descriptors from Python signatures. The registry produces a fresh input schema. Execution uses parameter validators and direct keyword calls. Resources and prompts have separate registration and result shaping. The root package exports the existing server, project, mapper, middleware and prompt/resource interfaces.
- The SDK handles wire versions and low-level request dispatch. ToolForge constructs legacy initialization options and uses the SDK bridge for modern stdio. The runner registers six methods and always advertises tools, resources, and prompts. The wire adapter currently sends a name, description, and input schema for each tool. Returns and exception mapping differ by feature.
- The MCP adapter calls sync functions inline and awaits async tool functions. Middleware can change arguments or short-circuit, and runs before final validation. Test and DSPy adapters own distinct invocation/serialization paths. DSPy uses thread/loop bridging for async callables and a shared trace for one agent instance.
- Intelligence is largely off the serving path. Static mapping passes through metadata. DSPy can enrich metadata and disambiguate bounded candidate lists. CLI commands own model configuration, dataset loading, artifact save/load and report emission. Classification and agent execution are distinct interfaces.
- The dependency and release layer is Hatchling, Pytest, Ruff, Mypy and GitHub Actions. CI covers editable-install tests and package building. Release Please automates release creation and a published release triggers OIDC-based PyPI publishing.

## Proposed decisions and compatibility constraints

| Decision | Rationale and constraints | Validate before adoption |
| --- | --- | --- |
| Keep SDK transport and protocol ownership at a narrow adapter boundary | Preserve stdio and legacy-compatible clients. Explicitly qualify the SDK bridge in the support matrix. Add Streamable HTTP after identity and policy contracts are ready. | Client-process fixtures across supported SDK endpoints and wire revisions, metadata/version alignment, stdout discipline and cancellation semantics |
| Establish a canonical invocation contract for platform-controlled routes | Carry caller context, canonical tool ID, validated/defaulted arguments, deadline, run/trace IDs and policy decision before dispatch. Preserve direct trusted Python call semantics and public entry point signatures. Keep response serialization in adapters. | Equivalent outcomes across controlled MCP, agent and test routes, including policy denial, middleware short circuit, errors, async and cancellation |
| Version the schema and runtime contract | Define the supported dialect/profile, normalize defaults and enum behavior, and expose schema and runtime validation agreement. Maintain compatibility for legacy consumers through tested adapters/profile selection. | Cross-dialect shape fixtures, canonical schema snapshots, serialization checks, argument agreement and migration tests |
| Scope trace state by request/run | Distinguish correlation, execution evidence and developer diagnostics. Snapshot redacted values, bound buffer size and lifespan, and avoid shared result slicing. Preserve public serialization through a documented transition if fields change. | Parallel and nested calls, exceptions and cancellations, sensitive marker tests, and receipts tied to the correct invocation |
| Keep intelligence advisory | Curate authoritative identities and policy metadata separately from generated descriptions and rankings. Model/provider decisions may nominate tools within authorized candidates. They do not grant permissions. | Provenance checks, policy-independent negative tests, offline fallbacks, held-out scoring and rejection fixtures |
| Make replay effect-suppressed by default | Replay redacted inputs and recorded outcomes or approved mocks. A real effectful rerun requires a new authorization decision and explicit opt-in. | Replay with side-effect counters, integrity/identity checks, approvals and idempotency tests |
| Keep gateway and dashboard downstream of stable core contracts | A gateway enforces per-tenant/per-upstream capability boundaries. A dashboard consumes authorization-scoped observability and cannot invoke tools from its read surface. | Impersonation, name collision, telemetry isolation, health and rollback tests |

The first implementation slice should repair the baseline and address narrowly scoped findings. The shared execution contract, approval workflow, retrieval system, gateway, and dashboard remain later work. See [PLANS.md](PLANS.md).


## Phase 0.2 decisions

- Shared optional-dependency loading distinguishes a missing top-level DSPy module from transitive or initialization failures. Core imports retain static mapping without loading DSPy. Public agent exports load their module on access to preserve the original classes and signatures. Normal static CLI evaluation uses an already configured in-process DSPy LM only when one exists.
- Packaging keeps the existing `dev` and `dspy` extras. Runtime bounds protect against the rejected dependency floors, and the uv lock records two audited CI resolutions without requiring DSPy in the core profile.
- Qualification tests use the runner’s asyncio backend and run real JSON-RPC subprocesses from outside the source checkout. The same wire tests run against wheel and sdist installations. CI builds to an isolated test environment and performs no release operation.
