"""Task-oriented workflow for reproducible scientific figure redraws."""

from .curves import pchip_interpolate, pchip_slopes
from .models import ConstraintSpec, FidelityMode, TaskSpec, load_task
from .runner import RunResult, run_task

__all__ = [
    "ConstraintSpec",
    "FidelityMode",
    "RunResult",
    "TaskSpec",
    "load_task",
    "pchip_interpolate",
    "pchip_slopes",
    "run_task",
]

__version__ = "0.3.0"
