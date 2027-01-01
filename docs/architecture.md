# Architecture & Pipeline

MCPToolForge bridges Python functions with the Model Context Protocol (MCP), providing a clean developer API for server definition and an optional semantic intelligence layer powered by DSPy.

---

## End-to-End Pipeline

```text
@server.tool / @server.resource / @server.prompt
  -> registration and callable introspection
  -> tool, resource and prompt registries
  -> MCP adapter -> SDK stdio transport
     Tool arguments are validated before the callable runs.
  -> StaticToolMapper or DSPyToolMapper for inspection and evaluation
  -> DSPyToolAdapter for agent tool execution
```

---

## Core Components

### 1. `MCPServer` & Registry Layer
- **`MCPServer`**: Main application lifecycle coordinator. Manages tools, resources, prompts, and server transport loops.
- **Registries**: Internal maps (`tools`, `resources`, `prompts`) with fast indexed lookups and validation.
- **Middleware Pipeline**: Onion-style wrappers for request timing, error handling, text logging, and lifecycle events (`@server.on_startup`, `@server.on_shutdown`).

### 2. Schema Generation (`toolforge.schema`)
Introspects callable annotations to generate a subset of JSON Schema. The emitted schemas omit a dialect declaration. Python argument validation separately uses the callable metadata. The audited schema and runtime differences are tracked in [AUDIT.md](../AUDIT.md).

### 3. Intelligence Layer (`toolforge.intelligence`)
- **`ToolMapper`**: Base interface with `map_tool()`, `map_tools()`, and `resolve_ambiguity()`.
- **`StaticToolMapper`**: Zero-overhead deterministic baseline.
- **`DSPyToolMapper`**: Enriches tools with domains, operational categories, risk levels (`safe`, `idempotent`, `destructive`, `financial`), and improved descriptions.
- **`MapperOptimizer`**: Offline compilation engine that tunes prompts and selects few-shot demonstrations using DSPy teleprompters.
- **`ToolForgeAgent` & `DSPyToolAdapter`**: Adapter layer exposing ToolForge tools directly into DSPy agent workflows.
- **`BenchmarkRunner`**: Evaluates baseline vs DSPy side-by-side across accuracy, latency, fallback rate, and token usage.

---

## Extension Points

ToolForge is designed for easy extensibility:

1. **Custom Mappers**: Subclass `ToolMapper` to implement domain-specific tool understanding or integrate alternate AI frameworks.
2. **Custom Middlewares**: Use `@server.middleware` to intercept calls before and after tool execution (e.g., for rate limiting, auth verification, or custom metrics).
