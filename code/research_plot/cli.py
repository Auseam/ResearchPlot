"""Single public command for Research Plot tasks."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .models import FidelityMode, TaskSpec, load_task
from .project import discover_project_root, project_relative, resolve_project_path, write_json
from .runner import run_task


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    if not slug:
        raise ValueError("Name cannot form an ASCII slug; provide --slug")
    return slug


def _resolve_task_argument(root: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.suffix.lower() != ".json" and len(candidate.parts) == 1:
        candidate = Path("requests") / f"{value}.json"
    return resolve_project_path(root, candidate)


def _scaffold_recipe(path: Path, name: str) -> None:
    template = f'''{("Figure recipe for " + name)!r}

from __future__ import annotations

from pathlib import Path


def render(*, output_stem: Path):
    """Render this task after replacing the scaffold with figure code."""

    raise NotImplementedError("Implement this recipe before running the task")
'''
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(template, encoding="utf-8", newline="\n")


def command_new(args: argparse.Namespace) -> int:
    root = discover_project_root(args.root)
    reference = resolve_project_path(root, args.image) if args.image else None
    data_paths = tuple(resolve_project_path(root, item) for item in args.data)
    if args.name:
        name = args.name
    elif reference is not None:
        name = reference.stem
    elif data_paths:
        name = data_paths[0].stem
    else:
        raise ValueError("Provide --name when no reference image or data file is supplied")
    slug = args.slug or _slugify(name)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", slug):
        raise ValueError("Invalid task slug")
    recipe_path = root / "code" / "figure_recipes" / f"{slug}.py"
    request_path = root / "requests" / f"{slug}.json"
    if request_path.exists() or recipe_path.exists():
        raise FileExistsError(f"Task already exists: {slug}")

    task = TaskSpec(
        name=name,
        slug=slug,
        mode=FidelityMode(args.mode),
        reference_image=project_relative(root, reference) if reference else None,
        data_files=tuple(project_relative(root, item) for item in data_paths),
        recipe=project_relative(root, recipe_path),
        notes=("Replace the scaffold recipe with a reviewed reconstruction.",),
    )
    write_json(request_path, task.to_dict())
    _scaffold_recipe(recipe_path, name)
    print(f"Created request: {project_relative(root, request_path)}")
    print(f"Created recipe:  {project_relative(root, recipe_path)}")
    return 0


def command_run(args: argparse.Namespace) -> int:
    root = discover_project_root(args.root)
    task_path = _resolve_task_argument(root, args.task)
    result = run_task(task_path, root=root)
    print(f"Task:   {result.task.name}")
    print(f"Run:    {result.run_id}")
    print(f"Status: {result.status}")
    print(f"Output: {project_relative(root, result.output_dir)}")
    return 0 if result.status == "passed" else 2


def command_check(args: argparse.Namespace) -> int:
    root = discover_project_root(args.root)
    task_path = _resolve_task_argument(root, args.task)
    task = load_task(task_path)
    resolve_project_path(root, task.recipe)
    if task.reference_image:
        resolve_project_path(root, task.reference_image)
    for data_file in task.data_files:
        resolve_project_path(root, data_file)
    print(f"OK: {task.slug} ({task.mode.value})")
    print(f"Constraints: {len(task.constraints)}")
    return 0


def command_status(args: argparse.Namespace) -> int:
    root = discover_project_root(args.root)
    request_dir = root / "requests"
    tasks = sorted(request_dir.glob("*.json")) if request_dir.is_dir() else []
    if not tasks:
        print("No task requests found.")
        return 0
    print("SLUG\tMODE\tLATEST RUN")
    for task_path in tasks:
        task = load_task(task_path)
        output_parent = root / "outputs" / task.slug
        runs = sorted(item.name for item in output_parent.glob("v???_*") if item.is_dir()) if output_parent.is_dir() else []
        print(f"{task.slug}\t{task.mode.value}\t{runs[-1] if runs else '-'}")
    return 0


def command_doctor(args: argparse.Namespace) -> int:
    root = discover_project_root(args.root)
    required_dirs = ("requests", "code", "examples")
    missing = [name for name in required_dirs if not (root / name).is_dir()]
    print(f"Project root: {root}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Required directories: {'OK' if not missing else 'missing ' + ', '.join(missing)}")
    return 0 if not missing else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="research-plot", description="Run reproducible scientific figure redraw tasks.")
    parser.add_argument("--root", help="Project root; normally auto-detected.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    new_parser = subparsers.add_parser("new", help="Create a request and recipe scaffold.")
    new_parser.add_argument("image", nargs="?", help="Optional reference image inside the project.")
    new_parser.add_argument("--name", help="Human-readable task name.")
    new_parser.add_argument("--slug", help="ASCII task id.")
    new_parser.add_argument("--data", action="append", default=[], help="Project-relative data file; repeat as needed.")
    new_parser.add_argument(
        "--mode",
        choices=[mode.value for mode in FidelityMode],
        default=FidelityMode.VISUAL.value,
    )
    new_parser.set_defaults(handler=command_new)

    run_parser = subparsers.add_parser("run", help="Render one task without overwriting prior runs.")
    run_parser.add_argument("task", help="Task slug or requests/*.json path.")
    run_parser.set_defaults(handler=command_run)

    check_parser = subparsers.add_parser("check", help="Validate one task and its input paths.")
    check_parser.add_argument("task", help="Task slug or requests/*.json path.")
    check_parser.set_defaults(handler=command_check)

    status_parser = subparsers.add_parser("status", help="List tasks and their latest run.")
    status_parser.set_defaults(handler=command_status)

    doctor_parser = subparsers.add_parser("doctor", help="Check the project structure and runtime.")
    doctor_parser.set_defaults(handler=command_doctor)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (FileNotFoundError, FileExistsError, ValueError, AttributeError, ImportError, NotImplementedError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
