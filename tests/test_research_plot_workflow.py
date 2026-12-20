from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

from research_plot.models import ConstraintSpec, FidelityMode, TaskSpec, load_task
from research_plot.cli import main as cli_main
from research_plot.project import next_run_id, resolve_project_path, write_json
from research_plot.recipe import collect_recipe_checks, load_recipe
from research_plot.runner import run_task


def test_reference_faithful_requires_reference_image():
    with pytest.raises(ValueError, match="reference_image"):
        TaskSpec(
            name="Missing reference",
            slug="missing_reference",
            mode=FidelityMode.REFERENCE_FAITHFUL,
            recipe="code/figure_recipes/missing_reference.py",
        )


def test_data_faithful_requires_data_file():
    with pytest.raises(ValueError, match="data file"):
        TaskSpec(
            name="Missing data",
            slug="missing_data",
            mode=FidelityMode.DATA_FAITHFUL,
            recipe="code/figure_recipes/missing_data.py",
        )


def test_project_path_cannot_escape_root(tmp_path: Path):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")

    with pytest.raises(ValueError, match="inside project root"):
        resolve_project_path(root, outside)


def test_next_run_id_is_monotonic(tmp_path: Path):
    parent = tmp_path / "outputs"
    (parent / "v001_20260101-000000").mkdir(parents=True)
    (parent / "unrelated").mkdir()

    assert next_run_id(parent, datetime(2026, 8, 28, 12, 30, 5)) == "v002_20260828-123005"


def _make_project(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "project"
    for directory in [
        "code/figure_recipes",
        "reference_images",
        "requests",
        "outputs",
        "workspace",
    ]:
        (root / directory).mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")

    reference_path = root / "reference_images" / "reference.png"
    Image.new("RGB", (80, 60), "white").save(reference_path)

    recipe_path = root / "code" / "figure_recipes" / "fixture.py"
    recipe_path.write_text(
        """from pathlib import Path
from PIL import Image

def render(*, output_stem: Path):
    outputs = []
    for extension in (\"pdf\", \"svg\", \"png\", \"eps\"):
        path = Path(f\"{output_stem}.{extension}\")
        if extension == \"png\":
            Image.new(\"RGB\", (100, 70), \"white\").save(path)
        else:
            path.write_text(f\"fixture {extension}\", encoding=\"utf-8\")
        outputs.append(path)
    return outputs

def validate_reference_constraints(*, task=None):
    return [{
        \"id\": \"shape_preserved\",
        \"passed\": True,
        \"details\": \"Fixture shape is present.\",
    }]
""",
        encoding="utf-8",
    )
    task = TaskSpec(
        name="Fixture",
        slug="fixture",
        mode=FidelityMode.REFERENCE_FAITHFUL,
        reference_image="reference_images/reference.png",
        recipe="code/figure_recipes/fixture.py",
        constraints=(ConstraintSpec("shape_preserved", "Fixture shape is present."),),
    )
    task_path = root / "requests" / "fixture.json"
    write_json(task_path, task.to_dict())
    return root, task_path


def test_runner_preserves_versioned_outputs_and_provenance(tmp_path: Path):
    root, task_path = _make_project(tmp_path)
    first = run_task(task_path, root=root, now=datetime(2026, 8, 28, 12, 0, 0))
    second = run_task(task_path, root=root, now=datetime(2026, 8, 28, 12, 0, 1))

    assert first.status == "passed"
    assert first.run_id == "v001_20260828-120000"
    assert second.run_id == "v002_20260828-120001"
    assert first.output_dir != second.output_dir
    assert (first.output_dir / "review_side_by_side.png").is_file()
    assert (first.output_dir / "review_overlay_approximate.png").is_file()
    provenance = json.loads((first.output_dir / "provenance.json").read_text(encoding="utf-8"))
    assert provenance["status"] == "passed"
    assert provenance["inputs"][0]["sha256"]
    assert {check["id"] for check in provenance["checks"]} >= {
        "export_pdf",
        "export_svg",
        "export_png",
        "export_eps",
        "shape_preserved",
    }


def test_registered_review_metrics_can_gate_a_run(tmp_path: Path):
    root, task_path = _make_project(tmp_path)
    payload = json.loads(task_path.read_text(encoding="utf-8"))
    payload["review"] = {
        "overlay_reference_crop": [0, 0, 80, 60],
        "overlay_redraw_crop": [0, 0, 100, 70],
        "max_grayscale_mae": 0.0,
        "max_dark_pixel_disagreement": 0.0,
    }
    write_json(task_path, payload)

    passing = run_task(task_path, root=root, now=datetime(2026, 8, 28, 12, 1, 0))
    passing_checks = {check["id"]: check for check in passing.checks}
    assert passing.status == "passed"
    assert (passing.output_dir / "review_metrics.json").is_file()
    assert passing_checks["registered_grayscale_similarity"]["passed"]
    assert passing_checks["registered_dark_pixel_similarity"]["passed"]

    Image.new("RGB", (80, 60), "black").save(root / "reference_images" / "reference.png")
    failing = run_task(task_path, root=root, now=datetime(2026, 8, 28, 12, 1, 1))
    failing_checks = {check["id"]: check for check in failing.checks}
    assert failing.status == "failed"
    assert not failing_checks["registered_grayscale_similarity"]["passed"]
    assert not failing_checks["registered_dark_pixel_similarity"]["passed"]


def test_load_task_rejects_duplicate_constraint_ids(tmp_path: Path):
    task_path = tmp_path / "task.json"
    payload = {
        "name": "Duplicate",
        "slug": "duplicate",
        "mode": "visual",
        "recipe": "code/figure_recipes/duplicate.py",
        "constraints": [
            {"id": "same", "description": "first"},
            {"id": "same", "description": "second"},
        ],
    }
    task_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="unique"):
        load_task(task_path)


def test_cli_new_supports_data_faithful_tasks(tmp_path: Path):
    root = tmp_path / "project"
    (root / "code").mkdir(parents=True)
    (root / "examples").mkdir()
    (root / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
    data_path = root / "examples" / "data.csv"
    data_path.write_text("x,y\n0,1\n", encoding="utf-8")

    exit_code = cli_main(
        [
            "--root",
            str(root),
            "new",
            "--name",
            "Data task",
            "--slug",
            "data_task",
            "--mode",
            "data-faithful",
            "--data",
            "examples/data.csv",
        ]
    )

    assert exit_code == 0
    task = load_task(root / "requests" / "data_task.json")
    assert task.mode is FidelityMode.DATA_FAITHFUL
    assert task.data_files == ("examples/data.csv",)
    assert (root / "code" / "figure_recipes" / "data_task.py").is_file()
