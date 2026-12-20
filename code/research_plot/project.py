"""Project paths, hashes, and non-overwriting run identifiers."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


_RUN_PATTERN = re.compile(r"^v(?P<version>\d{3})_\d{8}-\d{6}$")


def discover_project_root(start: str | Path | None = None) -> Path:
    """Find the nearest parent containing the project metadata and code folder."""

    current = Path(start or Path.cwd()).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if (candidate / "pyproject.toml").is_file() and (candidate / "code").is_dir():
            return candidate
    raise FileNotFoundError(f"Could not find Research Plot project root from {current}")


def resolve_project_path(
    root: str | Path,
    value: str | Path,
    *,
    must_exist: bool = True,
) -> Path:
    """Resolve a task path while preventing escapes outside the project root."""

    project_root = Path(root).resolve()
    candidate = Path(value)
    resolved = (candidate if candidate.is_absolute() else project_root / candidate).resolve()
    try:
        resolved.relative_to(project_root)
    except ValueError as exc:
        raise ValueError(f"Path must stay inside project root: {value}") from exc
    if must_exist and not resolved.exists():
        raise FileNotFoundError(resolved)
    return resolved


def project_relative(root: str | Path, path: str | Path) -> str:
    """Return a stable POSIX-style path relative to the project root."""

    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def sha256_file(path: str | Path) -> str:
    """Hash a file without loading the whole file into memory."""

    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def next_run_id(output_parent: str | Path, now: datetime | None = None) -> str:
    """Return a monotonic version plus timestamp without overwriting old runs."""

    parent = Path(output_parent)
    versions = []
    if parent.is_dir():
        for child in parent.iterdir():
            match = _RUN_PATTERN.fullmatch(child.name)
            if child.is_dir() and match:
                versions.append(int(match.group("version")))
    version = max(versions, default=0) + 1
    timestamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    return f"v{version:03d}_{timestamp}"


def write_json(path: str | Path, payload: dict[str, Any]) -> Path:
    """Write deterministic UTF-8 JSON with a trailing newline."""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target
