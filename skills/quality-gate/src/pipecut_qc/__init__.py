"""PipeCut quality gate: measurable checks for finished vertical videos."""

from __future__ import annotations

__version__ = "0.1.0"

from .checks import CheckResult, Failure
from .errors import PipeCutError
from .gate import GateResult, run_gate
from .metadata import Metadata, load_metadata
from .style import Style, load_style, style_from_dict

__all__ = [
    "CheckResult",
    "Failure",
    "GateResult",
    "Metadata",
    "PipeCutError",
    "Style",
    "__version__",
    "load_metadata",
    "load_style",
    "run_gate",
    "style_from_dict",
]
