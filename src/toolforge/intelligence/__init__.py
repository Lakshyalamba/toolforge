from typing import TYPE_CHECKING

from toolforge.config import DSPyConfig, DSPyOptimizationConfig
from toolforge.intelligence._dspy import load_dspy
from toolforge.intelligence.benchmark import (
    BenchmarkComparison,
    BenchmarkMetrics,
    BenchmarkRunner,
    get_default_benchmark_dataset,
)
from toolforge.intelligence.dataset import MappingDataset, MappingExample
from toolforge.intelligence.errors import (
    DatasetValidationError,
    DSPyNotInstalledError,
    IntelligenceError,
    OptimizationError,
    ToolMappingError,
)
from toolforge.intelligence.evaluator import EvaluationDetail, EvaluationResult, MappingEvaluator
from toolforge.intelligence.mapper import (
    DSPyToolMapper,
    StaticToolMapper,
    ToolMapper,
)
from toolforge.intelligence.metrics import (
    category_match,
    domain_match,
    risk_match,
    semantic_mapping_metric,
    tool_selection_match,
)
from toolforge.intelligence.models import (
    ParameterSemantics,
    ToolMappingResult,
    ToolRiskLevel,
    ToolSemantics,
)
from toolforge.intelligence.optimizer import (
    MapperOptimizer,
    load_optimized_program,
    save_optimized_program,
)
from toolforge.intelligence.tools import (
    DSPyToolAdapter,
    ToolInvocationRecord,
    ToolTrace,
    to_dspy_tool,
    to_dspy_tools,
)

if TYPE_CHECKING:
    from toolforge.intelligence.agent import AgentResult, ToolForgeAgent


def __getattr__(name: str):
    if name in {"AgentResult", "ToolForgeAgent"}:
        from toolforge.intelligence import agent

        return getattr(agent, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))


def is_dspy_available() -> bool:
    """Return False when DSPy is absent and surface a broken installation."""
    return load_dspy() is not None


__all__ = [
    "AgentResult",
    "BenchmarkComparison",
    "BenchmarkMetrics",
    "BenchmarkRunner",
    "DSPyConfig",
    "DSPyNotInstalledError",
    "DSPyOptimizationConfig",
    "DSPyToolAdapter",
    "DSPyToolMapper",
    "DatasetValidationError",
    "EvaluationDetail",
    "EvaluationResult",
    "IntelligenceError",
    "MapperOptimizer",
    "MappingDataset",
    "MappingEvaluator",
    "MappingExample",
    "OptimizationError",
    "ParameterSemantics",
    "StaticToolMapper",
    "ToolForgeAgent",
    "ToolInvocationRecord",
    "ToolMapper",
    "ToolMappingError",
    "ToolMappingResult",
    "ToolRiskLevel",
    "ToolSemantics",
    "ToolTrace",
    "category_match",
    "domain_match",
    "get_default_benchmark_dataset",
    "is_dspy_available",
    "load_optimized_program",
    "risk_match",
    "save_optimized_program",
    "semantic_mapping_metric",
    "to_dspy_tool",
    "to_dspy_tools",
    "tool_selection_match",
]
