from importlib import import_module
from types import ModuleType


def load_dspy() -> ModuleType | None:
    """Load the optional runtime, distinguishing absence from a broken install."""
    try:
        return import_module("dspy")
    except ModuleNotFoundError as exc:
        if exc.name == "dspy":
            return None
        raise
