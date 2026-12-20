"""Test the published inputs and the commands used by the gallery."""
import csv
import io
from pathlib import Path
import runpy

import numpy as np
import pytest

from research_plot.table_data import series_from
import python_plot


ROOT = Path(__file__).resolve().parents[1]
GALLERY = runpy.run_path(str(ROOT / "examples/gallery.py"))
SWEEPS = runpy.run_path(str(ROOT / "code/figure_recipes/sweeps.py"))
NAMES = tuple(GALLERY["OPTIONS"])


def test_every_builtin_template_is_in_the_gallery():
    templates = python_plot.main(["templates"])
    assert sorted(NAMES) == sorted(item["name"] for item in templates)


@pytest.mark.parametrize("name", NAMES)
def test_data_and_column_bindings(name):
    file = ROOT / "examples/data" / f"{name}.csv"
    assert file.read_text(encoding="utf-8") == GALLERY["csv_text"](name)
    rows = list(csv.reader(io.StringIO(GALLERY["csv_text"](name))))
    assert all(len(r) == len(rows[0]) for r in rows)
    args = python_plot.parser().parse_args(GALLERY["arguments"](name, file))
    spec = {k: getattr(args, k) for k in ("x", "y", "yerr", "group", "kind", "labels")}
    spec["read"] = {"header": 1}
    series, _ = series_from(file, spec)
    assert sum(len(s[1]) for s in series) == (len(rows) - 1) * len(args.y)
    assert all(np.isfinite(v).all() for _, x, y, _ in series for v in (x, y))


def test_signal_map_follows_the_two_sweeps():
    time, up, down = SWEEPS["signals"]()
    assert len(time) == 4 * 256
    f, t, db = SWEEPS["spectrogram"](up + down)
    assert db.shape == (len(f), len(t))
    assert np.min(db) >= -40 and np.max(db) == pytest.approx(0)
    # At 0.5 s, the two components are at 4 and 16 Hz.
    column = db[:, np.argmin(abs(t - 0.5))]
    for hz in (4, 16):
        band = np.abs(f - hz) < 2
        assert f[band][np.argmax(column[band])] == pytest.approx(hz, abs=0.25)
    middle = db[:, np.argmin(abs(t - 2))]
    assert f[np.argmax(middle)] == pytest.approx(10, abs=0.25)


def test_data_generation_never_replaces_an_existing_directory(tmp_path, monkeypatch):
    import sys
    monkeypatch.setattr(sys, "argv", ["gallery.py", "single", "--write-data", str(tmp_path)])
    with pytest.raises(FileExistsError):
        GALLERY["main"]()
