from importlib import import_module
from importlib.util import find_spec
from types import ModuleType

import pytest


@pytest.fixture
def dspy_runtime() -> ModuleType:
    """Skip tests of real DSPy objects only when the optional runtime is absent."""
    if find_spec("dspy") is None:
        pytest.skip("requires the optional DSPy runtime")
    return import_module("dspy")


@pytest.fixture
def anyio_backend() -> str:
    """Run the async tests on the backend used by the shipped stdio runner."""
    return "asyncio"
