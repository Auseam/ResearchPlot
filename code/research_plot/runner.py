"""Non-overwriting, provenance-preserving Research Plot task runner."""

from __future__ import annotations

import json
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from .models import FidelityMode, TaskSpec, load_task
from .project import (
    discover_project_root,
    next_run_id,
    project_relative,
    resolve_project_path,
    sha256_file,
    write_json,
)
from .recipe import collect_recipe_checks, load_recipe, render_recipe
from .review import create_review_images


EVIDENCE_STATEMENTS = {
    FidelityMode.VISUAL: "Visual and structural reconstruction only; no quantitative fidelity is claimed.",
    FidelityMode.REFERENCE_FAITHFUL: "Geometry is checked against the supplied reference image; this is not original-data recovery.",
    FidelityMode.DATA_FAITHFUL: "Rendered values are bound to the listed data files or equations.",
}


@dataclass(frozen=True)
class RunResult:
    task: TaskSpec
    run_id: str
    status: str
    output_dir: Path
    workspace_dir: Path
    outputs: tuple[Path, ...]
    checks: tuple[dict[str, Any], ...]


def _input_record(root: Path, path: Path) -> dict[str, Any]:
    return {
        "path": project_relative(root, path),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def _write_report(
    path: Path,
    *,
    task: TaskSpec,
    run_id: str,
    status: str,
    inputs: list[dict[str, Any]],
    outputs: tuple[Path, ...],
    checks: list[dict[str, Any]],
    root: Path,
) -> None:
    check_lines = []
    for check in checks:
        marker = "PASS" if check["passed"] else "FAIL"
        requirement = "required" if check.get("required", True) else "advisory"
        check_lines.append(f"| `{check['id']}` | {marker} | {requirement} | {check.get('details', '')} |")
    if not check_lines:
        check_lines.append("| `none` | PASS | advisory | No task-specific checks were declared. |")

    input_lines = [f"- `{item['path']}` (`{item['sha256']}`)" for item in inputs]
    output_lines = [f"- `{project_relative(root, item)}`" for item in outputs]
    text = f"""# Research Plot 运行报告

- 任务：{task.name}
- 运行：`{run_id}`
- 状态：**{status.upper()}**
- 模式：`{task.mode.value}`
- 证据边界：{EVIDENCE_STATEMENTS[task.mode]}

## 输入

{chr(10).join(input_lines) if input_lines else '- 无外部输入文件'}

## 输出

{chr(10).join(output_lines) if output_lines else '- 未生成正式输出'}

## 自动检查

| 检查 | 结果 | 级别 | 说明 |
| --- | --- | --- | --- |
{chr(10).join(check_lines)}

自动检查通过不改变任务的证据等级。`reference-faithful` 结果不能描述为原始数据复现。
"""
    path.write_text(text, encoding="utf-8", newline="\n")


def _failure_payload(task: TaskSpec, run_id: str, exc: BaseException) -> dict[str, Any]:
    return {
        "task": task.slug,
        "run_id": run_id,
        "status": "failed",
        "error_type": type(exc).__name__,
        "error": str(exc),
        "traceback": traceback.format_exc(),
    }


def run_task(
    task_path: str | Path,
    *,
    root: str | Path | None = None,
    now: datetime | None = None,
) -> RunResult:
    """Run one validated task and preserve outputs, reviews, and provenance."""

    project_root = discover_project_root(root or task_path)
    resolved_task_path = resolve_project_path(project_root, task_path)
    task = load_task(resolved_task_path)

    reference_path = (
        resolve_project_path(project_root, task.reference_image)
        if task.reference_image
        else None
    )
    data_paths = tuple(resolve_project_path(project_root, item) for item in task.data_files)
    recipe_path = resolve_project_path(project_root, task.recipe)

    output_parent = project_root / "outputs" / task.slug
    run_id = next_run_id(output_parent, now=now)
    output_dir = output_parent / run_id
    workspace_dir = project_root / "workspace" / task.slug / run_id
    output_dir.mkdir(parents=True, exist_ok=False)
    workspace_dir.mkdir(parents=True, exist_ok=False)

    input_paths = tuple(item for item in (reference_path, *data_paths) if item is not None)
    inputs = [_input_record(project_root, item) for item in input_paths]
    inputs.append(_input_record(project_root, recipe_path))
    inputs.append(_input_record(project_root, resolved_task_path))

    try:
        module, _ = load_recipe(project_root, task, run_id)
        output_stem = output_dir / task.slug
        rendered_outputs = render_recipe(module, task, output_stem)

        checks: list[dict[str, Any]] = []
        expected_paths = tuple(Path(f"{output_stem}.{extension}") for extension in task.formats)
        for expected_path in expected_paths:
            passed = expected_path.is_file() and expected_path.stat().st_size > 0
            checks.append(
                {
                    "id": f"export_{expected_path.suffix.lstrip('.')}",
                    "passed": passed,
                    "required": True,
                    "details": f"{expected_path.name}: {'present' if passed else 'missing or empty'}",
                    "actual": expected_path.stat().st_size if passed else 0,
                    "expected": "> 0 bytes",
                }
            )

        checks.extend(collect_recipe_checks(module, task))
        png_path = output_stem.with_suffix(".png")
        review_outputs: tuple[Path, ...] = ()
        if png_path.is_file():
            review_outputs = create_review_images(
                reference_path,
                png_path,
                output_dir,
                task.review,
            )
            metrics_path = output_dir / "review_metrics.json"
            if metrics_path.is_file():
                metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
                review_limits = (
                    (
                        "registered_grayscale_similarity",
                        "grayscale_mae",
                        "max_grayscale_mae",
                    ),
                    (
                        "registered_dark_pixel_similarity",
                        "dark_pixel_disagreement",
                        "max_dark_pixel_disagreement",
                    ),
                )
                for check_id, metric_name, limit_name in review_limits:
                    if limit_name not in task.review:
                        continue
                    actual = float(metrics[metric_name])
                    maximum = float(task.review[limit_name])
                    checks.append(
                        {
                            "id": check_id,
                            "passed": actual <= maximum,
                            "required": True,
                            "details": "Registered reference/redraw crop comparison.",
                            "actual": actual,
                            "expected": f"<= {maximum}",
                        }
                    )

        required_failed = any(not check["passed"] and check.get("required", True) for check in checks)
        status = "failed" if required_failed else "passed"
        all_outputs = tuple(dict.fromkeys((*rendered_outputs, *review_outputs)))
        provenance = {
            "schema_version": 1,
            "task": task.to_dict(),
            "run_id": run_id,
            "status": status,
            "evidence_statement": EVIDENCE_STATEMENTS[task.mode],
            "inputs": inputs,
            "outputs": [
                {
                    "path": project_relative(project_root, item),
                    "sha256": sha256_file(item),
                    "bytes": item.stat().st_size,
                }
                for item in all_outputs
                if item.is_file()
            ],
            "checks": checks,
        }
        write_json(output_dir / "provenance.json", provenance)
        write_json(workspace_dir / "run.json", provenance)
        _write_report(
            output_dir / "RUN_REPORT.md",
            task=task,
            run_id=run_id,
            status=status,
            inputs=inputs,
            outputs=all_outputs,
            checks=checks,
            root=project_root,
        )
        return RunResult(
            task=task,
            run_id=run_id,
            status=status,
            output_dir=output_dir,
            workspace_dir=workspace_dir,
            outputs=all_outputs,
            checks=tuple(checks),
        )
    except BaseException as exc:
        failure = _failure_payload(task, run_id, exc)
        write_json(output_dir / "failure.json", failure)
        write_json(workspace_dir / "failure.json", failure)
        raise
