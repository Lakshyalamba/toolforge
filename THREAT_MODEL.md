# Threat model

Phase 0.1 snapshot for `1e25a7757a086d458c780d3b766f2105b83e510e`. Ratings describe impact if the stated boundary is crossed. Evidence and test limits are in [AUDIT.md](AUDIT.md) and [BASELINE.md](BASELINE.md).

## Assets and boundaries

Protected assets include tool arguments and outputs, caller and tenant identities, the authority to execute side effects, policy and approvals, model credentials, trace integrity, datasets and DSPy artifacts, and package/release integrity. The current repo provides local stdio serving, in-process test and agent interfaces, and CLI functions that load Python files. A future HTTP or gateway deployment changes the exposure model.

| Boundary | Trusted side | Inputs crossing it |
| --- | --- | --- |
| Local stdio and wire adapter | Server operator, installed code and registered functions | Client metadata, argument values, names, resource URIs, prompt parameters |
| CLI project and artifact loading | The operator’s selected project/environment | Entrypoint path, Python module, TOML, dataset, compiled DSPy state |
| Mapper, retrieval and model provider | Registry identity and policy configuration | Names, descriptions, schemas, user intent, generated metadata and chosen arguments |
| Invocation and middleware | The approved callable and authorization logic | Validated arguments, caller context, mutable middleware context, results and errors |
| Tracing and export | Access-controlled operators and diagnostic sinks | Logs, exceptions, raw predictions, arguments, outputs, timing and correlation data |
| Build, release and future gateway | Release owners and per-tenant trust configuration | Transitive packages, CI actions, release events, upstream metadata and credentials |

## Threats, existing controls and proposed verification

| Threat and rating | Evidence and existing control | Proposed mitigation and release evidence |
| --- | --- | --- |
| Sensitive data exposed through logging/errors or trace export. High when the host handles sensitive inputs. | Confirmed raw argument logging when middleware is configured, visible exception text, and raw DSPy trace values. stderr separates transport bytes from diagnostics. | Redaction before formatting/serialization, bounded reason codes, operator-only diagnostics, recursive marker tests across success/failure/denial and every sink |
| Cross-run disclosure or confused attribution. High for shared agents serving different users. | Confirmed concurrent same-agent slices can report both runs’ tool calls. Serial trace slicing worked in the probe. | Per-run isolation with stable IDs, bounded retention and tests with barriers, nested calls and failures |
| Inconsistent authorization or silent effect without approval. High for effectful tools. | Confirmed scope gap. An optional DSPy callback can deny one route. MCP/test and the unconfigured DSPy route have no equivalent central policy. Existing middleware is an application extension point. | Deterministic policy and identity context on controlled routes, verified deny-before-effect, first-class approval and same-argument binding |
| Prompt injection or poisoned metadata changes selection or leaks context. High potential in model-driven integrations. | Design risk. Descriptions, schemas, intent and outputs can reach the model. Candidate list checks and optional confidence fallback constrain some output. Legacy risk tags are developer metadata and enrichment semantics are advisory. | Provenance, curated candidates, structured output validation, input/output redaction, trust-domain cache keys, poisoned-metadata fixtures with a mocked model |
| Running untrusted project code or importing untrusted optimized state. High if an operator trusts external inputs. | Python entry point import executes code in-process by design. Config secret-key check is narrow. Compiled mapper loader uses a JSON state path and delegates inner loading to DSPy. No unsafe deserialization exploit was established. | State the trusted-input contract, validate file identity and provenance, limit artifact format/size and test rejection of invalid state |
| Blocking or exhausting local processes. Medium in local operation, potentially high in hosted execution. | Sync calls run inline. No unified timeout, capacity or cancellation policy. Agent trace and mapper cache are unbounded. These are code-inspected risks. | Budgeted concurrency, bounded caches and trace buffers, cancellation tests and truthful handling of unstoppable sync work |
| Dependency or release compromise. High potential. | Mutable action refs and unconstrained dependencies. CI job permissions and PyPI OIDC reduce static credential exposure. Current resolved dependency scans found no known advisories. | Lock CI profiles, pin reviewed action SHAs, scan advisory/secret inputs, produce SBOM/provenance, and gate publish against the exact verified artifact |
| Remote identity, upstream confusion, or cross-tenant routing. High potential in future deployment. | Planned surface. Current runner exposes stdio only. | Transport-level authentication, Origin/Host validation where applicable, resource and audience boundaries, scoped upstream credentials and isolation fixtures. [MCP transport specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports) |

Direct trusted Python execution and OS process isolation are separate from the framework’s application-layer authorization. A provider model is outside the policy trust boundary. The proposed first privacy and isolation fixes are useful for local deployments, while the network release gates apply before exposing HTTP or multi-tenant endpoints.


## Phase 0.2 status

The qualified minimum and current locked resolutions cleared the public dependency scan. Package qualification now checks artifact installation and actual subprocess behavior. This mitigates the vulnerable dependency floor and unchecked resolution drift in the tested profiles. The logging/error disclosure, shared traces and authorization scope findings remain open. The publish workflow, remote transport and multi-tenant trust design remain outside Phase 0.2.
