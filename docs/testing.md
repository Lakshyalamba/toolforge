# Testing Guide

ToolForge includes a comprehensive, fast test suite covering protocol handling, registry operations, CLI commands, and the optional DSPy intelligence layer.

---

## Running Tests

### Standard Test Run
```bash
# Run all tests
pytest

# Verbose output with timing summary
pytest -v --durations=10

# Run a specific test module
pytest tests/test_dspy_mapper.py
pytest tests/test_intelligence_benchmark.py
```

---

## In-Process Server Testing with `MCPTestClient`

ToolForge provides `MCPTestClient` so you can test tools, resources, and prompts in-memory without spawning subprocesses or opening network ports:

```python
import pytest
from toolforge import MCPServer
from toolforge.testing import MCPTestClient


def test_add_tool():
    server = MCPServer("test-server")

    @server.tool
    def multiply(a: int, b: int) -> int:
        """Multiply two numbers."""
        return a * b

    client = MCPTestClient(server)

    # 1. Verify tool registration and schema
    tools = client.list_tools()
    assert any(t["name"] == "multiply" for t in tools)

    # 2. Invoke tool
    result = client.call_tool("multiply", {"a": 4, "b": 5})
    assert result == 20
```

---

## Testing the DSPy Intelligence Layer

When testing DSPy-related features, avoid making live LLM network requests in unit tests. Use mock modules or synthetic enrichers:

```python
from types import SimpleNamespace
from toolforge.intelligence.mapper import DSPyToolMapper
from toolforge.registry import Tool


def test_mapper_with_mock():
    def mock_enricher(tool_name: str, docstring: str, input_schema: dict):
        return SimpleNamespace(
            domain="database",
            category="query",
            primary_intent="Read database table rows",
            risk_level="safe",
            improved_description="Optimized query description",
            negative_examples=[],
            confidence=0.95,
        )

    mapper = DSPyToolMapper(enricher_module=mock_enricher)
    tool = Tool(fn=lambda: None, name="fetch_rows", description="Read rows")
    result = mapper.map_tool(tool)

    assert result.is_enriched is True
    assert result.semantics.domain == "database"
    assert result.semantics.risk_level.value == "safe"
```

---

## Benchmarking Tests

The quantitative evaluation framework includes dedicated tests under `tests/test_intelligence_benchmark.py`:
- Built-in 10-tool benchmark dataset integrity.
- Zero-token deterministic baseline verification.
- Side-by-side metric comparison calculations.
- Machine-readable JSON, CSV, and Markdown table serializations.
- CLI subcommand execution.

## Locked baseline checks

Use uv 0.12.23. CI uses the locked `minimum` and `current` dependency groups
on CPython 3.11.17, 3.12.15, 3.13.16 and 3.14.2. Both groups work without
DSPy. Add `--extra dspy` for the model-enabled profile. That profile uses
DSPy 3.5.1 at both ends of the qualified matrix. Model-driven tests use a
mocked runtime or mocked predictions and do not require provider credentials.

```bash
uv sync --locked --python 3.11.17 --group minimum --group ci --extra dev
uv pip check
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export COVERAGE_FILE="$(mktemp -d)/.coverage"
.venv/bin/python -m coverage erase
.venv/bin/python -m coverage run -m pytest -p anyio.pytest_plugin
.venv/bin/python -m coverage json -o coverage.json
.venv/bin/python ci/check_coverage.py core coverage.json
.venv/bin/python -I ci/audit_dependencies.py reports
```

Repeat with `--group current`, with and without `--extra dspy`. Pass `dspy`
to the coverage check when the extra is installed. The asyncio backend
matches the shipped stdio runner. Core jobs skip only tests of actual DSPy
objects or serialized DSPy state. Optional-dependency absence and broken
install behavior are tested in subprocesses in both profiles. Use a fresh
coverage data path for every run. Reporting can merge an existing aggregate
and child shards when a path is reused.

The advisory gate derives expected pins from installed metadata in the
qualified public-PyPI environment. It records the first-party
`mcptoolforge` exclusion, checks every other installed name and version
against the scanner output, and writes `reports/dependencies.txt` and
`reports/advisories.json`. Empty inventories, missing or skipped packages,
unresolved advisories and scanner failures stop the check.

`RELEASE_POLICY` in `ci/audit_dependencies.py` records first patched versions
from the Starlette and python-multipart upstream advisories. The gate requires
both packages to be present and to include every recorded fix, even when the PyPI scan is clean. A clean
policy result still requires a complete, successful PyPI scan. Review the
upstream patches when changing this table and update the package floor,
minimum lock and boundary tests together.
[Starlette security advisories](https://github.com/Kludex/starlette/security/advisories),
[python-multipart security advisories](https://github.com/Kludex/python-multipart/security/advisories).

For package verification, build from a clean checkout with the locked backend.
The artifact verifier checks that the wheel and sdist publish the same dependency
metadata and both required dependency floors before testing installed behavior.

```bash
uv sync --locked --python 3.11.17 --group current --group ci-build --extra dev
.venv/bin/python -m build --no-isolation
.venv/bin/python -m twine check --strict dist/*
bash ci/verify_artifacts.sh .venv/bin/python
```

Use an empty build destination if earlier artifacts are present. Optionally
pass the destination and `minimum` to `ci/verify_artifacts.sh` to verify the
same artifacts against the minimum resolution. The smoke test starts the
installed executable from a temporary working directory and checks tool,
resource and prompt calls, legacy initialization, modern discovery and shutdown.

When dependency bounds change, regenerate `uv.lock` with the required uv
version, repeat both audit profiles and attach the resulting package lists to
the change. The existing production blockers and hosted verification status
are tracked in [PROGRESS.md](../PROGRESS.md).
