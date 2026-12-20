"""Validated task contracts for the Research Plot workflow."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


SUPPORTED_FORMATS = ("pdf", "svg", "png", "eps")
_SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class FidelityMode(str, Enum):
    """Evidence level promised by a redraw task."""

    VISUAL = "visual"
    REFERENCE_FAITHFUL = "reference-faithful"
    DATA_FAITHFUL = "data-faithful"


@dataclass(frozen=True)
class ConstraintSpec:
    """One task-specific feature that must be checked after rendering."""

    id: str
    description: str
    required: bool = True

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ConstraintSpec":
        constraint_id = str(payload.get("id", "")).strip()
        description = str(payload.get("description", "")).strip()
        if not constraint_id or not _SLUG_PATTERN.fullmatch(constraint_id):
            raise ValueError(f"Invalid constraint id: {constraint_id!r}")
        if not description:
            raise ValueError(f"Constraint {constraint_id!r} needs a description")
        return cls(
            id=constraint_id,
            description=description,
            required=bool(payload.get("required", True)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "required": self.required,
        }


@dataclass(frozen=True)
class TaskSpec:
    """A complete, portable figure-redraw task definition."""

    name: str
    slug: str
    mode: FidelityMode
    recipe: str
    renderer: str = "render"
    reference_image: str | None = None
    data_files: tuple[str, ...] = ()
    formats: tuple[str, ...] = SUPPORTED_FORMATS
    constraints: tuple[ConstraintSpec, ...] = ()
    notes: tuple[str, ...] = ()
    review: dict[str, Any] = field(default_factory=dict)
    schema_version: int = 1

    def __post_init__(self) -> None:
        if self.schema_version != 1:
            raise ValueError(f"Unsupported task schema version: {self.schema_version}")
        if not self.name.strip():
            raise ValueError("Task name cannot be empty")
        if not _SLUG_PATTERN.fullmatch(self.slug):
            raise ValueError(f"Invalid task slug: {self.slug!r}")
        if not self.recipe.strip():
            raise ValueError("Task recipe cannot be empty")
        if not self.renderer.isidentifier():
            raise ValueError(f"Invalid renderer name: {self.renderer!r}")
        if not self.formats:
            raise ValueError("At least one output format is required")
        invalid_formats = sorted(set(self.formats) - set(SUPPORTED_FORMATS))
        if invalid_formats:
            raise ValueError(f"Unsupported output formats: {', '.join(invalid_formats)}")
        if self.mode is FidelityMode.REFERENCE_FAITHFUL and not self.reference_image:
            raise ValueError("reference-faithful tasks require reference_image")
        if self.mode is FidelityMode.DATA_FAITHFUL and not self.data_files:
            raise ValueError("data-faithful tasks require at least one data file")
        constraint_ids = [constraint.id for constraint in self.constraints]
        if len(constraint_ids) != len(set(constraint_ids)):
            raise ValueError("Constraint ids must be unique")

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TaskSpec":
        try:
            mode = FidelityMode(str(payload["mode"]))
        except KeyError as exc:
            raise ValueError("Task is missing mode") from exc
        except ValueError as exc:
            raise ValueError(f"Unknown fidelity mode: {payload.get('mode')!r}") from exc

        constraints = tuple(
            ConstraintSpec.from_dict(item)
            for item in payload.get("constraints", [])
        )
        formats = tuple(str(item).lower() for item in payload.get("formats", SUPPORTED_FORMATS))
        data_files = tuple(str(item) for item in payload.get("data_files", []))
        notes = tuple(str(item) for item in payload.get("notes", []))

        return cls(
            schema_version=int(payload.get("schema_version", 1)),
            name=str(payload.get("name", "")),
            slug=str(payload.get("slug", "")),
            mode=mode,
            reference_image=(str(payload["reference_image"]) if payload.get("reference_image") else None),
            data_files=data_files,
            recipe=str(payload.get("recipe", "")),
            renderer=str(payload.get("renderer", "render")),
            formats=formats,
            constraints=constraints,
            notes=notes,
            review=dict(payload.get("review", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "name": self.name,
            "slug": self.slug,
            "mode": self.mode.value,
            "reference_image": self.reference_image,
            "data_files": list(self.data_files),
            "recipe": self.recipe,
            "renderer": self.renderer,
            "formats": list(self.formats),
            "constraints": [constraint.to_dict() for constraint in self.constraints],
            "notes": list(self.notes),
            "review": self.review,
        }


def load_task(path: str | Path) -> TaskSpec:
    """Load and validate one UTF-8 JSON task file."""

    task_path = Path(path)
    try:
        payload = json.loads(task_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON task file {task_path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Task file must contain a JSON object: {task_path}")
    return TaskSpec.from_dict(payload)
