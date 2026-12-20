"""Load figure recipes and collect their task-specific validation checks."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from .models import TaskSpec
from .project import resolve_project_path


def load_recipe(root: str | Path, task: TaskSpec, run_id: str) -> tuple[ModuleType, Path]:
    """Import one recipe from a project-relative file path."""

    project_root = Path(root).resolve()
    recipe_path = resolve_project_path(project_root, task.recipe)
    code_root = project_root / "code"
    if str(code_root) not in sys.path:
        sys.path.insert(0, str(code_root))

    module_name = f"research_plot_recipe_{task.slug}_{run_id.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, recipe_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not import recipe: {recipe_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, recipe_path


def render_recipe(
    module: ModuleType,
    task: TaskSpec,
    output_stem: str | Path,
) -> tuple[Path, ...]:
    """Call the recipe renderer and normalize its output paths."""

    renderer = getattr(module, task.renderer, None)
    if renderer is None or not callable(renderer):
        raise AttributeError(f"Recipe does not define callable {task.renderer!r}")

    result = renderer(output_stem=Path(output_stem))
    expected = tuple(Path(f"{output_stem}.{extension}") for extension in task.formats)
    if result is None:
        return expected
    if isinstance(result, (str, Path)):
        return (Path(result),)
    return tuple(Path(item) for item in result)


def collect_recipe_checks(module: ModuleType, task: TaskSpec) -> list[dict[str, Any]]:
    """Collect optional recipe checks and mark missing declared constraints."""

    validator = getattr(module, "validate_reference_constraints", None)
    checks: list[dict[str, Any]] = []
    if callable(validator):
        raw_checks = validator(task=task)
        if not isinstance(raw_checks, list):
            raise TypeError("validate_reference_constraints must return a list")
        for raw_check in raw_checks:
            if not isinstance(raw_check, dict) or not raw_check.get("id"):
                raise TypeError("Each recipe check must be a dictionary with an id")
            checks.append(
                {
                    "id": str(raw_check["id"]),
                    "passed": bool(raw_check.get("passed", False)),
                    "required": bool(raw_check.get("required", True)),
                    "details": str(raw_check.get("details", "")),
                    "actual": raw_check.get("actual"),
                    "expected": raw_check.get("expected"),
                }
            )

    declared = {constraint.id: constraint for constraint in task.constraints}
    emitted = {check["id"] for check in checks}
    for constraint_id, constraint in declared.items():
        if constraint_id not in emitted:
            checks.append(
                {
                    "id": constraint_id,
                    "passed": False,
                    "required": constraint.required,
                    "details": "The task declared this constraint but the recipe emitted no check.",
                    "actual": None,
                    "expected": constraint.description,
                }
            )
    return checks
