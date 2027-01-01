#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

# Run from the project root. The caller supplies the locked test interpreter.
test_python=${1:?Usage: bash ci/verify_artifacts.sh TEST_PYTHON [DIST_DIR] [RESOLUTION]}
dist=${2:-dist}
resolution=${3:-current}
wheels=("$dist"/*.whl)
sdists=("$dist"/*.tar.gz)
if (( ${#wheels[@]} != 1 || ${#sdists[@]} != 1 )); then
    echo "Expected exactly one wheel and one source distribution in $dist" >&2
    exit 1
fi

scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
uv export --locked --only-group ci-build --no-hashes --no-annotate \
    --output-file "$scratch/build-constraints.txt" > /dev/null

for profile in core dspy; do
    export_args=(--locked --no-emit-project --group "$resolution")
    if [[ "$profile" == dspy ]]; then
        export_args+=(--extra dspy)
    fi
    uv export "${export_args[@]}" --output-file "$scratch/$profile.txt" > /dev/null

    for artifact in "${wheels[0]}" "${sdists[0]}"; do
        name=$(basename "$artifact")
        venv="$scratch/$profile-$name"
        uv venv --python "$test_python" "$venv"
        python="$venv/bin/python"
        uv pip sync --require-hashes --python "$python" "$scratch/$profile.txt"
        uv pip install --no-deps --python "$python" --build-constraints "$scratch/build-constraints.txt" \
            "$artifact"
        uv pip check --python "$python"
        "$python" -I - "$profile" <<'PY'
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path
import sys

import toolforge

assert Path(toolforge.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
print("Installed ToolForge", version("mcptoolforge"), sys.argv[1])
assert (find_spec("dspy") is not None) == (sys.argv[1] == "dspy")
if sys.argv[1] == "dspy":
    from toolforge.intelligence import ToolForgeAgent

    server = toolforge.MCPServer("artifact-dspy")
    @server.tool
    def echo(value: str) -> str:
        return value

    agent = ToolForgeAgent(server)
    assert agent.dspy_tools[0](value="synthetic") == "synthetic"
PY
        TOOLFORGE_TEST_PYTHON="$python" "$test_python" -m pytest tests/integration/test_stdio.py
    done
done
