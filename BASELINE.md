# ToolForge measured baseline

## Phase 0.1 measurements

| Field | Value |
| --- | --- |
| Audit date | 2027-01-01 local time |
| Repository and branch | `Lakshyalamba/toolforge`, `main` |
| Commit | `1e25a7757a086d458c780d3b766f2105b83e510e` |
| Commit Time/subject | 2026-09-07 14:04:17 +05:30. Add matrix PR workflow for linting, typing, tests and build |
| Git tree | `0076f56952bb3c74a5ae745fb258f16a0c7777ff` |
| Working tree | Clean at start and end. Local `refs/remotes/origin/main` matched the audit commit. Remote branch state was outside the baseline |
| Host | macOS 27.0.1, arm64. The GitHub workflow uses Ubuntu |
| Distribution | `mcptoolforge==0.1.0`. Python import and executable are `toolforge` |

The checkout was inspected with read-only Git commands. Runtime checks used a `git archive` snapshot in the audit workspace and separate venvs. Commands below use `$LAB` for the audit workspace’s lab directory and run from the snapshot unless stated. Test subprocesses used a clean environment with a disposable HOME, no inherited provider credentials, and only the AnyIO Pytest plugin loaded explicitly. Network-enabled operations were restricted to fetching public build/runtime dependencies and querying public advisory data. Model behavior was exercised with mocks and synthetic cases.

## Dependency installation and compatibility

| Install profile | Python | Resolved distributions including ToolForge | Install and `uv pip check` |
| --- | --- | ---: | --- |
| Editable `.[dev,dspy]` | 3.11.17 | 75 | Pass |
| Editable `.[dev,dspy]` | 3.12.15 | 71 | Pass |
| Editable `.[dev,dspy]` | 3.13.16 | 71 | Pass |
| Editable `.[dev,dspy]` plus audit/build tools | 3.14.2 | 93 | Pass |
| Editable `.[dev]` | 3.11.17 | 65 | Pass |
| Editable `.[dev]` plus Coverage.py | 3.14.2 | 62 | Pass |
| Editable `.[dev]` with `mcp==2.0.0` | 3.14.2 | 61 | Pass |
| Editable `.[dev,dspy]` with `dspy-ai==2.5.0` | 3.11.17 | 121 | Pass |
| Wheel / sdist, separate environments | 3.14.2 | 29 each | Pass |
| Wheel with DSPy extra | 3.14.2 | 43 | Pass |

Current public resolution selected `mcp==2.4.1`, `anyio==4.17.0`, and `dspy-ai==3.5.1` with DSPy present. Audit tooling included uv 0.12.23, Ruff 0.17.8, Mypy 2.5.0, Pytest 9.2.0, Coverage.py 7.18.1, build 1.6.1, Hatchling 1.33.0, Twine 7.0.0, pip-audit 2.10.1 and jsonschema 4.26.0. The pre-existing checkout venv was read for version context only. It contained MCP 2.0.0, AnyIO 4.14.2 and DSPy 3.3.1. Those differences demonstrate resolution drift despite a fixed ToolForge version. A dry-run with both declared core floors, `mcp==2.0.0 anyio==4.0.0`, exited 1. Both examined MCP pins require AnyIO >=4.10 on Python 3.14 and >=4.9 on earlier supported Python versions. `anyio>=4.0` is a lower declaration, while MCP sets the effective floor in these profiles.

Commands used included `uv venv … --python …`, `uv pip install --python … --index-url https://pypi.org/simple -e '.[dev,dspy]'`, `uv pip install … -e '.[dev]'`, and `uv pip check --python …`. The default sandbox could not resolve the public index and blocked initialization of the external uv cache. An approved public-index run populated a workspace cache for subsequent offline operations.

## Existing test suite

Pytest collected **206 tests** across **24 modules**. This includes **3 integration tests** under `tests/integration/` and **203 other tests** across 21 modules. That second group includes subprocess CLI checks and in-process adapter coverage as well as unit tests. The 3 repository integration tests exercise SDK client/server streams in memory. The real stdio subprocess smoke below is additional audit evidence.

`python -m pytest -p anyio.pytest_plugin -o addopts='' -ra --tb=short --junitxml=…` was run with `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. Covered runs used the same test selection.

| Python | DSPy profile | Collected | Passed | Failed | Skipped | Exit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3.11.17 | 3.5.1 | 206 | 206 | 0 | 0 | 0 |
| 3.12.15 | 3.5.1 | 206 | 206 | 0 | 0 | 0 |
| 3.13.16 | 3.5.1 | 206 | 206 | 0 | 0 | 0 |
| 3.14.2 | 3.5.1 | 206 | 206 | 0 | 0 | 0 |
| 3.11.17 | Absent | 206 | 192 | 12 | 2 | 1 |
| 3.14.2 | Absent | 206 | 192 | 12 | 2 | 1 |
| 3.14.2 | Absent, MCP 2.0.0, integration only | 3 | 3 | 0 | 0 | 0 |
| 3.11.17 | 2.5.0 minimum, LiteLLM 1.116.0 | Collection aborted | 0 | 0 | 0 | 2 |

The DSPy minimum profile had 20 module collection errors before test execution. DSPy selected the disk cache type rejected by LiteLLM 1.116.0. The other profiles executed their tests. All 3 repository integration tests passed in each main profile. The DSPy-free breakdown for the 203 other tests is 189 passed, 12 failed and 2 skipped. The skips are the dependency-aware conversion tests in `test_intelligence_agent.py`. The failing tests on both Python versions were:

| Module | Failing tests with DSPy absent |
| --- | --- |
| `test_cli_intelligence.py` | `test_cli_optimize_missing_dataset` |
| `test_intelligence_agent.py` | `test_toolforge_agent_initialization_and_run`, `test_toolforge_agent_error_handling`, `test_toolforge_agent_with_safety_gate` |
| `test_intelligence_benchmark.py` | `test_benchmark_runner_dspy_with_mock` |
| `test_intelligence_dataset.py` | `test_mapping_example_to_dspy_example` |
| `test_intelligence_optimizer.py` | `test_save_and_load_optimized_program`, `test_load_program_not_found`, `test_dspy_tool_mapper_from_compiled`, `test_dspy_tool_mapper_from_config`, `test_mapper_optimizer_empty_trainset`, `test_mapper_optimizer_invalid_student` |

The CLI optimize command checks for DSPy before opening the dataset, so the no-DSPy test’s expected missing-dataset message does not match the dependency error. The other 11 failures exercise DSPy-dependent behavior without the extra. The deterministic installed-wheel smoke passed.

## Coverage and code quality

Coverage includes all 51 package source files. Pytest subprocesses were measured in a second run by configuring Coverage.py with `branch = True`, `parallel = True`, `patch = subprocess`, and an absolute `source` pointing to `src/toolforge`. Then `coverage run -m pytest …`, `coverage combine` and `coverage json` measured the parent and child data. A parent-only run is shown to make the effect of CLI instrumentation explicit.

| Python 3.14.2 profile | Lines | Branches | Coverage.py combined |
| --- | --- | --- | --- |
| DSPy, including child processes | 2,545 / 3,022 = **84.22%** | 661 / 890 = **74.27%** | 81.95% |
| Core, including child processes | 2,456 / 3,022 = **81.27%** | 640 / 890 = **71.91%** | 79.14% |
| DSPy, parent only | 2,249 / 3,022 = 74.42% | 567 / 890 = 63.71% | 71.98% |
| Core, parent only | 2,165 / 3,022 = 71.64% | 547 / 890 = 61.46% | 69.33% |

The core coverage run includes failures. It is useful as an observation against the same snapshot. `cli/main.py` registered 0% combined in the DSPy parent-only run and 86.9% after collecting subprocesses.

| Command | Exit | Observed result |
| --- | ---: | --- |
| `ruff format --check --no-cache .` | 0 | 92 files already formatted |
| `ruff check --no-cache .` | 0 | All checks passed |
| `mypy --cache-dir … src/toolforge` | 0 | No issues found in 51 source files under repo settings |
| `python -m build --outdir …` | 0 | Standard isolated build made sdist and wheel from sdist after enabling public package access |
| `python -m build --installer uv --outdir …` | 0 | Offline isolated build using cached build packages |
| `python -m build --no-isolation --outdir …` | 0 | Separate pinned local build succeeded |
| `python -m twine check --strict <wheel> <sdist>` | 0 | Both PASSED |
| `uv pip install --python … <wheel-or-sdist>` | 0 | Fresh wheel and sdist environments resolved and installed |
| `uv pip install --python … '<wheel>[dspy]'` | 0 | Fresh DSPy runtime environment resolved and installed |
| `python -I -c 'import toolforge …'` and `toolforge --version` | 0 | All 3 artifact environments imported from site-packages and reported 0.1.0 |

Mypy evaluates the project’s configured tolerance for missing imports and untyped definitions. Passing is measured against that configuration.

The 3 build paths produced byte-identical local artifacts with the same Hatchling version:

| Artifact | SHA-256 |
| --- | --- |
| `mcptoolforge-0.1.0-py3-none-any.whl` | `b4831e3e9a28616ff75c8430996d1de6f1cd4cced4a302cdcb021b258e072697` |
| `mcptoolforge-0.1.0.tar.gz` | `f13a10c1154cdb7d7cb5496aac5691feed0c0ecbf448b8771d9c9c7e1452dba6` |

The wheel contained 51 package files and no `py.typed`. The sdist contained the tests, docs and build configuration. These hashes establish limited local build repeatability. The committed project has no lock, resolved hashes, or pin for Hatchling.

## Installed CLI and wire behavior

| Probe | Observed result |
| --- | --- |
| `toolforge --help`, `--version` | Exit 0. Eight subcommands, version 0.1.0 |
| `init demo`, repeating it, `init demo --force` | Exits 0, 1 and 0 respectively. Writes only in the synthetic fixture folder |
| `list --file demo/server.py`, `inspect add --file demo/server.py` | Exit 0. Registered tool and tool detail output |
| `map --file demo/server.py --json`, `evaluate --dataset dataset.json --file demo/server.py --json` | Exit 0. Static mapping and evaluation JSON with DSPy absent |
| `optimize --dataset dataset.json --file demo/server.py` with no DSPy | Exit 1 with installation guidance |
| `map --json` with project DSPy enabled, no LM configured | Exit 0 with a static result in both tested wheel profiles. With DSPy installed, the warning reported no LM and fallback. No inference ran |
| `evaluate --dataset dataset.json` in the same project with DSPy absent | Exit 1. Explicitly enabled DSPy is missing. This differs from the `map` command’s fallback |
| `benchmark --dataset dataset.json --file demo/server.py --output-json … --output-csv …` | Exit 0, emits both artifacts and presents a DSPy-labelled fallback even with no extra |
| `list --file missing.py` | Exit 1 with entry-point diagnostic |
| `run server.py` as shown in README versus the parser’s `run --file FILE` | Positional invocation exits 2. Flag-based launch passes real stdio resource/prompt probes |
| `python examples/test_server.py` from installed core | Exit 0. Tool, resource, prompt and test-client lifecycle fixture passed |

A line-oriented JSON-RPC driver started each tracked example in an actual subprocess and kept input open until replies arrived. The basic example ran directly because its server is function-local. The resource and prompt examples ran through the installed CLI. On both MCP 2.0.0 and 2.4.1, legacy `2025-11-25` handshake, discovery and feature calls passed for all three categories. Modern `2026-07-28` discovery and calls with request metadata also passed on both SDK pins. Stdout carried valid JSON-RPC, and all six feature subprocesses per SDK closed with exit 0. Legacy reported server version `0.1.0`, modern reported an empty string. Standalone initialization probes echoed `2024-11-05`, `2025-03-26`, `2025-06-18`, and `2025-11-25`; an unknown legacy version returned `2025-11-25`. A modern unknown version got `-32022`. Full conformance, HTTP/SSE interop, third-party hosts and Linux/Windows were outside the verified matrix. [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [MCP legacy lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)

## Security and behavioral probes

- `pip-audit -s pypi --no-deps --disable-pip -r <public pin list> -f json` excluded the local ToolForge distribution from public queries. The scans exited 0 with no known vulnerabilities for the 28 core runtime, 42 DSPy runtime, 92 full developer/audit, and 120 DSPy minimum profile dependencies. The 60-package profile at the declared MCP minimum returned exit 1 and five advisories for MCP 2.0.0. See [AUDIT.md](AUDIT.md) for IDs, fixed versions and applicability.
- A local Git-blob signature scan covered 100 HEAD blobs and 121 unique history-only blobs from 79 commits reachable through local refs. It found zero matches for the configured common credential shapes and private-key headers. The scan reported locations and counts only. It did not inspect ignored data, unreachable objects, remote-only history, or credential validity.
- Synthetic logging and tool failure markers appeared in the log/serialized MCP error as applicable. The guarded DSPy call was denied, while unguarded DSPy, MCP and the test client accepted the same harmless tool.
- Two simultaneous calls through one real `ToolForgeAgent.run` instance used mocked ReAct logic and real tool adapters. Both returned traces with both synthetic calls. Serial calls on the same instance each returned only their own record.
- The sample input schema passed both Draft 7 and 2020-12 metaschema checks. Both schema validators agreed across the sample input cases, while runtime intentionally or accidentally differed for nullable enums, enum names, extra arguments and mathematically integral floats. The emitted schema omitted `$schema`.
- The 10-case default benchmark and synthetic case drivers confirmed score and report discrepancies. A failing mocked enricher led to 100% fallback and a reported 0% failure rate. An intent-only static example scored 0.5 without selection. The CSV and Markdown delta calculations disagreed with nonzero baseline usage. These are correctness checks; no provider quality, cost or performance comparison was measured.

## Inventory and detailed evidence

The checkout-to-archive byte comparison matched all 100 tracked paths. The eight paths outside source, tests, docs, examples and GitHub configuration are `pyproject.toml`, `.gitignore`, `.DS_Store`, `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` and `LICENSE`. The GitHub directory contains three workflows, Dependabot configuration and three issue/PR templates.

| Source group | Package files | Covered lines | Covered branches |
| --- | ---: | ---: | ---: |
| Public API, registry and execution | 10 | 599/668 | 228/270 |
| Transport and adapters | 4 | 206/256 | 50/74 |
| Prompts and resources | 8 | 193/216 | 47/60 |
| Middleware and in-process test client | 7 | 232/308 | 48/84 |
| CLI | 3 | 350/454 | 99/142 |
| DSPy, mapper and evaluation | 19 | 965/1120 | 189/260 |

Coverage is from the DSPy-enabled run with subprocesses.

| Pytest module | Collected |
| --- | ---: |
| `tests/integration/test_mcp_prompts.py` | 1 |
| `tests/integration/test_mcp_resources.py` | 1 |
| `tests/integration/test_mcp_server.py` | 1 |
| `tests/test_cli.py` | 8 |
| `tests/test_cli_intelligence.py` | 5 |
| `tests/test_dspy_mapper.py` | 13 |
| `tests/test_foundation.py` | 14 |
| `tests/test_import.py` | 1 |
| `tests/test_intelligence_agent.py` | 16 |
| `tests/test_intelligence_benchmark.py` | 7 |
| `tests/test_intelligence_dataset.py` | 14 |
| `tests/test_intelligence_metrics.py` | 9 |
| `tests/test_intelligence_models.py` | 6 |
| `tests/test_intelligence_optimizer.py` | 11 |
| `tests/test_mcp.py` | 3 |
| `tests/test_metadata.py` | 12 |
| `tests/test_middleware.py` | 10 |
| `tests/test_project.py` | 21 |
| `tests/test_prompts.py` | 8 |
| `tests/test_resources.py` | 7 |
| `tests/test_schema.py` | 11 |
| `tests/test_static_mapper.py` | 4 |
| `tests/test_testing.py` | 9 |
| `tests/test_validation.py` | 14 |

### Resolved runtime inventories

Core installed wheel runtime. The list excludes the local ToolForge artifact.

```text
annotated-types==0.9.0
anyio==4.17.0
attrs==26.2.0
cffi==2.1.1
click==8.5.1
cryptography==51.0.1
h11==0.16.0
httpcore2==2.18.4
httpx2==2.18.4
idna==3.22
jsonschema==4.26.0
jsonschema-specifications==2025.9.1
mcp==2.4.1
mcp-types==2.4.1
opentelemetry-api==1.46.2
pycparser==3.13
pydantic==2.14.4
pydantic-core==2.50.5
pyjwt==2.15.1
python-multipart==0.0.37
referencing==0.37.0
rpds-py==2026.12.2
sse-starlette==5.0.1
starlette==1.11.2
truststore==0.10.5
typing-extensions==4.16.0
typing-inspection==0.4.5
uvicorn==0.58.0
```

Additional dependencies from the wheel installed with DSPy. Shared dependencies used the same pins.

```text
cachetools==8.0.5
certifi==2026.11.20
charset-normalizer==3.5.3
cloudpickle==3.1.3
diskcache==5.6.4
dspy-ai==3.5.1
dspy==3.5.1
gepa==0.1.4
json-repair==0.64.11
pyyaml==6.0.5
regex==2026.12.32
requests==2.34.2
tqdm==4.70.2
urllib3==2.8.1
```

## Phase 0.2 qualification

Feature branch `feat/toolforge-baseline-stabilization`, based on commit
`1e25a7757a086d458c780d3b766f2105b83e510e`, tree
`0076f56952bb3c74a5ae745fb258f16a0c7777ff`. The local checks ran on
macOS arm64. The Ubuntu workflow was validated locally with actionlint 1.7.12.

| Locked profile | AnyIO | MCP SDK | HTTPX2 / HTTPCore2 | DSPy when selected |
| --- | --- | --- | --- | --- |
| Minimum | 4.14.2 | 2.2.0 | 2.12.0 / 2.12.0 | 3.5.1 |
| Current | 4.17.0 | 2.4.1 | 2.18.4 / 2.18.4 | 3.5.1 |

Both profiles use the canonical DSPy distribution. LiteLLM and orjson
were absent from the qualified resolutions. The committed `uv.lock`
contains exact dependency pins and hashes. The installed profile audit
queries omitted the local ToolForge distribution and included all publicly
resolved runtime, development and audit dependencies.

| CPython | Resolution | Mode | Pass | Fail | Skip | Line | Branch | Public packages audited |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.11.17 | minimum | Core | 200 | 0 | 12 | 82.08% | 73.61% | 83 |
| 3.11.17 | minimum | DSPy | 212 | 0 | 0 | 85.97% | 76.50% | 92 |
| 3.11.17 | current | Core | 200 | 0 | 12 | 82.08% | 73.61% | 83 |
| 3.11.17 | current | DSPy | 212 | 0 | 0 | 85.97% | 76.50% | 92 |
| 3.12.15 | minimum | Core | 200 | 0 | 12 | 82.08% | 73.61% | 79 |
| 3.12.15 | minimum | DSPy | 212 | 0 | 0 | 85.97% | 76.50% | 88 |
| 3.12.15 | current | Core | 200 | 0 | 12 | 82.08% | 73.61% | 79 |
| 3.12.15 | current | DSPy | 212 | 0 | 0 | 85.97% | 76.50% | 88 |
| 3.13.16 | minimum | Core | 200 | 0 | 12 | 82.08% | 73.61% | 79 |
| 3.13.16 | minimum | DSPy | 212 | 0 | 0 | 85.97% | 76.50% | 88 |
| 3.13.16 | current | Core | 200 | 0 | 12 | 82.08% | 73.61% | 79 |
| 3.13.16 | current | DSPy | 212 | 0 | 0 | 85.97% | 76.50% | 88 |
| 3.14.2 | minimum | Core | 200 | 0 | 12 | 82.00% | 73.61% | 79 |
| 3.14.2 | minimum | DSPy | 212 | 0 | 0 | 85.91% | 76.50% | 88 |
| 3.14.2 | current | Core | 200 | 0 | 12 | 82.00% | 73.61% | 79 |
| 3.14.2 | current | DSPy | 212 | 0 | 0 | 85.91% | 76.50% | 88 |

These profiles all exited 0 for test, dependency metadata, coverage and
public advisory checks. The 12 honest core skips cover converting tools,
agents or examples to real DSPy objects, and reading or compiling DSPy state.
Two previously failing cases now execute in core. The benchmark mock supplies
both adapter modules, and CLI optimization asserts the dependency diagnostic
when DSPy is absent. The other ten require DSPy and were tested in each full
profile. The suite includes six new test cases covering absence, broken
initialization, CLI startup and both stdio protocol lifecycles.

The independent coverage floors are 81.27% line and 71.91% branch for
core, and 84.22% line and 74.27% branch for DSPy. Every profile exceeded
both applicable floors. The minimum AnyIO pin emits a Pytest 10
deprecation warning under the locked Pytest 9 line.

Ruff, Mypy, lock freshness, actionlint, shell syntax and strict Twine
validation passed. A locked Hatchling build produced a wheel and sdist.
Each artifact was installed in separate core and DSPy environments at
both resolutions on CPython 3.11.17. Eight clean installs and 24 installed
smoke cases passed. CI evidence is local; hosted CI has not run for this
work. See [docs/testing.md](docs/testing.md) for acceptance commands and
[PROGRESS.md](PROGRESS.md) for release blockers.

## Phase 0.2 R1 qualification

The Phase 0.2 coverage reported above is historical. The clean independent
and R1 runs are the comparable measurements. CPython 3.14.2 core measured
2,473/3,023 lines (81.81%) and 662/902 branches (73.39%). DSPy measured
2,588/3,023 lines (85.61%) and 686/902 branches (76.05%). Reversing
collection order reproduced the same totals. Combining a fresh snapshot
into a copy of the older aggregate recreated the higher historical
figures exactly. The earlier runner reused the same coverage data path.
The R1 procedure uses fresh data paths and CI runs `coverage erase`
before collecting the parent and subprocess data. Coverage floors and
source configuration did not change.

| Resolution | AnyIO | MCP / types | HTTPX2 / HTTPCore2 | Starlette | python-multipart | DSPy, when enabled |
| --- | --- | --- | --- | --- | --- | --- |
| Minimum | 4.14.2 | 2.2.0 / 2.2.0 | 2.12.0 / 2.12.0 | 1.3.1 | 0.0.31 | 3.5.1 |
| Current | 4.17.0 | 2.4.1 / 2.4.1 | 2.18.4 / 2.18.4 | 1.11.2 | 0.0.37 | 3.5.1 |

All rows collected 243 tests. Zero tests failed. The existing twelve
core-only skips still require real DSPy. The 31 new gate cases pass on
every row.

| CPython | Resolution | Mode | Passed | Skips | Line | Branch | Audited public packages |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3.11.17 | current | core | 231 | 12 | 81.88% | 73.39% | 83 |
| 3.11.17 | current | dspy | 243 | 0 | 85.67% | 76.05% | 92 |
| 3.11.17 | minimum | core | 231 | 12 | 81.88% | 73.39% | 83 |
| 3.11.17 | minimum | dspy | 243 | 0 | 85.67% | 76.05% | 92 |
| 3.12.15 | current | core | 231 | 12 | 81.88% | 73.39% | 79 |
| 3.12.15 | current | dspy | 243 | 0 | 85.67% | 76.05% | 88 |
| 3.12.15 | minimum | core | 231 | 12 | 81.88% | 73.39% | 79 |
| 3.12.15 | minimum | dspy | 243 | 0 | 85.67% | 76.05% | 88 |
| 3.13.16 | current | core | 231 | 12 | 81.88% | 73.39% | 79 |
| 3.13.16 | current | dspy | 243 | 0 | 85.67% | 76.05% | 88 |
| 3.13.16 | minimum | core | 231 | 12 | 81.88% | 73.39% | 79 |
| 3.13.16 | minimum | dspy | 243 | 0 | 85.67% | 76.05% | 88 |
| 3.14.2 | current | core | 231 | 12 | 81.81% | 73.39% | 79 |
| 3.14.2 | current | dspy | 243 | 0 | 85.61% | 76.05% | 88 |
| 3.14.2 | minimum | core | 231 | 12 | 81.81% | 73.39% | 79 |
| 3.14.2 | minimum | dspy | 243 | 0 | 85.61% | 76.05% | 88 |

All 16 locked advisory scans matched every expected public dependency.
The eight default wheel installs and eight explicit minimum-boundary wheel
installs exercised the four CPython versions both with and without DSPy,
without the CI lock. Four additional default sdist installs covered the
3.11 and 3.14 endpoints in both modes. All 20 passed package metadata,
CLI, in-process tool and dependency checks. Default resolution selected
the current direct pins above. Each unlocked core scan audited 28 public
packages and each unlocked DSPy scan audited 41. No known advisories or
unexpected skips were reported. The previous Starlette 1.3.0 and
python-multipart 0.0.29 pins were rejected independently in the rebuilt
wheel at both MCP points and in both modes.

Ruff, Mypy, actionlint, lock freshness, strict Twine, eight isolated
artifact installs and 24 installed CLI and stdio cases passed locally.
The adverse package control and connection-failure control returned nonzero.
Hosted GitHub Actions execution remains unverified.

## Phase 0.2 R2 qualification

R2 supersedes the Starlette and python-multipart minima in the previous qualification.

| Resolution | AnyIO | MCP / types | HTTPX2 / HTTPCore2 | Starlette | python-multipart | DSPy, when enabled |
| --- | --- | --- | --- | --- | --- | --- |
| Minimum | 4.14.2 | 2.2.0 / 2.2.0 | 2.12.0 / 2.12.0 | 1.11.2 | 0.0.36 | 3.5.1 |
| Current | 4.17.0 | 2.4.1 / 2.4.1 | 2.18.4 / 2.18.4 | 1.11.2 | 0.0.37 | 3.5.1 |

The package verifier checks both distributions for equivalent requirements
and the Starlette and python-multipart floors. The CI advisory check requires
both a clean upstream policy result and a complete clean PyPI scan. See
[AUDIT.md](AUDIT.md) for the upstream advisory ranges.

The 16 locked profiles each collected 255 tests across CPython 3.11.17,
3.12.15, 3.13.16 and 3.14.2. Each core profile passed 243 and skipped the
same 12 DSPy-specific cases. Each DSPy profile passed all 255. All profiles
passed both advisory checks. Exact line and branch counts match R1. The
3.14.2 profiles measured 81.81% line and 73.39% branch coverage in core,
and 85.61% line and 76.05% branch coverage with DSPy. The original 31
advisory cases and 12 R2 cases passed. Ordinary unlocked wheel and sdist
checks passed all 20 profiles. The separate artifact suite passed all eight
clean installations and 24 installed CLI and stdio checks. Hosted CI
remains unverified.
