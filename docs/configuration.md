# Configuration Guide

ToolForge uses standard `pyproject.toml` tables for project and intelligence configuration.

---

## Minimal Configuration

```toml
[tool.toolforge]
name = "my-mcp-server"
entrypoint = "server.py"
```

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `name` | string | required | Unique name identifying the MCP server. |
| `entrypoint` | string | `"server.py"` | Path to the Python file defining the `MCPServer` instance. |

---

## DSPy Intelligence Configuration

DSPy integration is completely optional and disabled by default. To enable semantic tool mapping, classification, and prompt optimization:

```toml
[tool.toolforge.dspy]
enabled = true                          # Default: false
model = "openai/gpt-4o-mini"             # LM provider and model identifier
temperature = 0.0                        # Generation temperature (0.0 to 2.0)
confidence_threshold = 0.6               # Minimum score before falling back (0.0 to 1.0)
compiled_program_path = "models/opt.json"# Optional path to saved compiled DSPy program

[tool.toolforge.dspy.optimization]
enabled = false                          # Reserved for future workflow control
cache_dir = ".toolforge/intelligence"    # Reserved cache setting
max_bootstrapped_demos = 2               # Number of bootstrapped few-shot examples
max_labeled_demos = 2                    # Number of human-labeled demonstrations
```

### Field Reference

| Option | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `dspy.enabled` | boolean | `false` | When `true`, enables DSPy-powered semantic tool mapping. |
| `dspy.model` | string | `None` | Language model identifier supported by the qualified DSPy runtime (e.g. `openai/gpt-4o-mini`, `anthropic/claude-3-5-sonnet`, `openrouter/...`). |
| `dspy.temperature` | float | `0.0` | Sampling temperature between `0.0` and `2.0`. |
| `dspy.confidence_threshold` | float | `0.6` | Minimum confidence score required to use semantic enrichment. Mappings scoring below fallback to `StaticToolMapper`. |
| `dspy.compiled_program_path` | string | `None` | Path to a compiled DSPy JSON state file produced by `toolforge optimize`. |
| `optimization.enabled` | boolean | `false` | Reserved configuration. The current CLI starts optimization from the explicit `optimize` command. |
| `optimization.cache_dir` | string | `".toolforge/intelligence"` | Reserved configuration. The current CLI uses the explicit `--output` path or its default output file. |
| `optimization.max_bootstrapped_demos` | integer | `2` | Maximum few-shot demonstrations to bootstrap from dataset. |
| `optimization.max_labeled_demos` | integer | `2` | Maximum labeled examples to retain in prompt context. |

---

## Secret Management

> [!IMPORTANT]
> Never put API keys, bearer tokens, or sensitive credentials inside `pyproject.toml`.

ToolForge resolves credentials from standard environment variables:
- **OpenAI**: `export OPENAI_API_KEY="sk-..."`
- **Anthropic**: `export ANTHROPIC_API_KEY="sk-ant-..."`
- **OpenRouter**: `export OPENROUTER_API_KEY="sk-or-..."`
- **Google / Gemini**: `export GEMINI_API_KEY="..."`

---

## Validation & Fallbacks

- If `dspy.enabled = true` but `dspy` is not installed, ToolForge raises `DSPyNotInstalledError` when DSPy is explicitly invoked, but continues operating deterministic features normally.
- A model is optional in project configuration. Optimization requires a configured model. A temperature outside `[0.0, 2.0]` raises a `ConfigurationError`.
- The default DSPy mapper falls back to `StaticToolMapper` on inference errors or confidence below `confidence_threshold`. A timeout requires the configured runtime to surface an error.
