# DSPy Integration Guide

ToolForge includes an optional intelligence layer powered by [DSPy](https://github.com/stanfordnlp/dspy) to augment deterministic MCP tools with LLM-powered semantic understanding, operational risk classification, prompt optimization, and agent tool execution.

---

## Architecture: Deterministic Core with Optional Intelligence

ToolForge keeps all protocol-level operations deterministic. JSON schema generation, transport handling, and local registration never require an LLM:

```text
ToolForge registry and annotation-derived schemas
  -> MCP protocol serving over stdio
  -> StaticToolMapper for deterministic mapping
  -> DSPyToolMapper for optional enrichment and disambiguation
  -> DSPyToolAdapter and ToolForgeAgent for optional agent execution
```

---

## Core Signatures

DSPy programs in ToolForge are defined using declarative typed signatures:

1. **`ToolUnderstandingSignature`**:
   - Inputs: `tool_name`, `docstring`, `input_schema`
   - Outputs: `primary_intent`, `prerequisites`, `return_summary`
2. **`ToolClassificationSignature`**:
   - Inputs: `tool_name`, `docstring`, `input_schema`
   - Outputs: `domain` (service), `category` (operation), `risk_level` (`safe`, `idempotent`, `destructive`, `financial`, `unknown`), `rationale`
3. **`SemanticMappingSignature`**:
   - Inputs: `intent`, `candidate_tools`
   - Outputs: `selected_tool`, `confidence`, `rationale` and `extracted_arguments`

---

## Enabling DSPy

1. Install the DSPy extra:
   ```bash
   pip install "mcptoolforge[dspy]"
   ```
2. Enable in `pyproject.toml`:
   ```toml
   [tool.toolforge.dspy]
   enabled = true
   model = "openai/gpt-4o-mini"
   confidence_threshold = 0.6
   ```
3. Set your provider API key:
   ```bash
   export OPENAI_API_KEY="sk-..."
   ```

---

## Offline Optimization (Few-Shot Compilation)

ToolForge can compile mapping programs from a local dataset using DSPy teleprompters such as `BootstrapFewShot`. The optimizer requires a configured LM, which may be local or provider-backed.

```bash
toolforge optimize --dataset dataset.json --output models/compiled_mapper.json
```

To load and use the compiled artifact in production:
```toml
[tool.toolforge.dspy]
enabled = true
compiled_program_path = "models/compiled_mapper.json"
```

---

## DSPy Agent & Tool Adapter

Use the optional DSPy runtime to adapt registered tools for a ReAct agent:

```python
import dspy
from toolforge import MCPServer
from toolforge.intelligence.tools import to_dspy_tools
from toolforge.intelligence.agent import ToolForgeAgent

server = MCPServer("agent-server")


@server.tool
def search_database(query: str) -> list[str]:
    """Search records in the database."""
    return [f"Result for {query}"]


# Convert ToolForge tools to DSPy-compatible tools
dspy_tools = to_dspy_tools(server.tools)

# Execute via ToolForgeAgent
# Configure a compatible DSPy LM before calling run.
agent = ToolForgeAgent(server_or_tools=server.tools)
result = agent.run("Find records matching 'user_account'")
print("Tools used", result.tools_used)
print("Response", result.response)
```

---

## Quantitative Benchmarking

The benchmark compares semantic mapping on a small dataset. Its current scoring and reporting limitations are recorded in [AUDIT.md](../AUDIT.md).

```bash
toolforge benchmark --output-json results.json --output-csv results.csv
```

The benchmark measures:
1. **Tool Mapping Accuracy**
2. **Correct Service Identification**
3. **Correct Operation Identification**
4. **Invalid Mapping Rate**
5. **Fallback Rate**
6. **Average Wall-Clock Latency (ms)**
7. **Token & LLM API Usage**
8. **Failure Rate**
