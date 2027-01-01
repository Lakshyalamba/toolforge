import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest


def run_python(script: str, *args: str) -> None:
    result = subprocess.run(
        [sys.executable, "-I", "-c", dedent(script), *args],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("broken_module", "error_type", "error_detail"),
    [
        ("raise ValueError('Unsupported cache type disk')\n", "ValueError", "Unsupported cache"),
        (
            "import synthetic_missing_provider_dependency\n",
            "ModuleNotFoundError",
            "synthetic_missing",
        ),
    ],
)
def test_core_loads_with_broken_optional_runtime(
    tmp_path: Path, broken_module: str, error_type: str, error_detail: str
) -> None:
    (tmp_path / "dspy.py").write_text(broken_module, encoding="utf-8")
    run_python(
        """
        import sys
        from pytest import raises

        sys.path.insert(0, sys.argv[1])
        from toolforge import MCPServer, StaticToolMapper
        from pathlib import Path
        from toolforge.cli.commands import evaluate_command
        from toolforge.cli.main import main
        from toolforge.intelligence import DSPyToolMapper

        server = MCPServer("dependency-test")
        @server.tool
        def ping() -> str:
            return "pong"

        assert StaticToolMapper().map_tool(server.get_tool("ping")).mapping_source == "static"
        assert "dspy" not in sys.modules
        dataset = Path(sys.argv[1]) / "dataset.json"
        dataset.write_text(
            '[{"tool_name": "ping", "description": "Health check", '
            '"expected_domain": "utility"}]',
            encoding="utf-8",
        )
        evaluate_command(str(dataset), as_json=True)
        assert "dspy" not in sys.modules

        error_type = {"ValueError": ValueError, "ModuleNotFoundError": ModuleNotFoundError}
        with raises(error_type[sys.argv[2]], match=sys.argv[3]):
            DSPyToolMapper()

        sys.argv = ["toolforge", "--version"]
        main()
        """,
        str(tmp_path),
        error_type,
        error_detail,
    )


def test_absent_dspy_has_explicit_errors_and_static_fallback() -> None:
    run_python(
        """
        import sys
        from pytest import raises

        sys.modules["dspy"] = None
        from toolforge import MCPServer, ToolForgeConfig
        from toolforge.intelligence import (
            DSPyNotInstalledError,
            DSPyToolMapper,
            MapperOptimizer,
            MappingExample,
            ToolForgeAgent,
            is_dspy_available,
            load_optimized_program,
        )

        server = MCPServer("dependency-test")
        @server.tool
        def ping() -> str:
            return "pong"

        assert not is_dspy_available()
        assert DSPyToolMapper().map_tool(server.get_tool("ping")).mapping_source == "static"
        for operation in (
            lambda: ToolForgeAgent(server),
            server.as_dspy_tools,
            MappingExample("ping", expected_domain="utility").to_dspy_example,
            lambda: MapperOptimizer().compile(None, []),
            lambda: load_optimized_program("synthetic.json"),
            ToolForgeConfig(name="test", dspy={"enabled": True}).dspy.configure_lm,
        ):
            with raises(DSPyNotInstalledError):
                operation()
        """
    )
