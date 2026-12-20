"""Eight examples for the public table CLI, built from formulas only.

Run from the repository root after installing the project. With no option the
program checks the distributed CSVs against the formulas before drawing.
"""
from __future__ import annotations

import argparse
import csv
import io
import math
from pathlib import Path
import random

import python_plot

DATA = Path(__file__).resolve().parent / "data"
SEED = 1729
BLUE, RED, TEAL = "#2658A7", "#DA5039", "#008579"


def table(name):
    """Return column names and the exact synthetic observations in each table."""
    if name == "single":
        rows = []
        for i in range(13):
            t = i / 2
            a, b = (1 - math.exp(-k * t) for k in (0.9, 0.32))
            rows.append((t, a, b, 0.024 + 0.013 * a, 0.022 + 0.017 * b))
        return ("Time", "Fast", "Slow", "FastErr", "SlowErr"), rows
    if name == "scatter":
        # A local generator keeps results independent of example execution order.
        rng = random.Random(SEED)
        rows = []
        for label, x0, y0, slope in (("A", -1.8, 0.9, 0.55), ("B", 0.1, -1.35, -0.4),
                                      ("C", 1.8, 1.2, 0.65)):
            for _ in range(65):
                x = rng.gauss(0, 0.53)
                rows.append((label, x0 + x, y0 + slope * x + rng.gauss(0, 0.34)))
        return ("Group", "X", "Y"), rows
    if name == "spectrum":
        # The peaks are analytic Gaussians. No experimental reference is used.
        peaks = [(1.3, 0.16, 0.48), (3.6, 0.37, 1), (4.2, 0.15, 0.37),
                 (6.5, 0.22, 0.73), (8.1, 0.43, 0.27)]
        def mixture(x, shift):
            return sum(h * math.exp(-0.5 * ((x - mu - shift) / w) ** 2)
                       for mu, w, h in peaks)
        return ("X", "Original", "Shifted"), [
            (i / 50, mixture(i / 50, 0), mixture(i / 50, 0.36)) for i in range(501)]
    if name == "duo":
        # Eight toy counts and their complementary counts out of 100.
        return ("Batch", "Selected", "Remaining"), [
            (label, n, 100 - n) for label, n in zip("ABCDEFGH", (26, 49, 37, 68, 82, 65, 53, 74))]
    if name == "stack":
        rows = []
        for i in range(161):
            x = i / 10 - 8
            y = 1 / (1 + math.exp(-x))
            rows.append((x, y, y * (1 - y)))
        return ("X", "Fraction", "Slope"), rows
    if name == "trio":
        def partial(x, n):
            return 4 / math.pi * sum(math.sin(k * x) / k for k in range(1, 2 * n, 2))
        return ("Phase", "One", "Three", "Nine"), [
            (math.pi * i / 120, *(partial(math.pi * i / 120, n) for n in (1, 3, 9)))
            for i in range(-120, 121)]
    if name == "quad":
        # A family of responses sampled at strictly positive x for the log axis.
        rows = []
        for i in range(161):
            x = 10 ** (i / 40 - 2)
            low = 1 / (1 + x * x)
            band = 2 * x * low
            rows.append((x, low, 1 - low, band, 1 - band))
        return ("Ratio", "Low", "High", "Band", "Notch"), rows
    if name == "six":
        rates = (0, 0.10, 0.25, 0.50, 0.85, 1.40)
        return ("Time", "A", "B", "C", "D", "E", "F"), [
            (t, *(math.exp(-k * t) * math.cos(2 * math.pi * t) for k in rates))
            for t in (i / 60 for i in range(241))]
    raise ValueError(f"Unknown template: {name}")


# Each entry goes through the same public CLI as a user's own data.
OPTIONS = {
    "single": ["--x", "Time", "--y", "Fast", "Slow", "--yerr", "FastErr", "SlowErr",
               "--xlabel", "Time (s)", "--ylabel", "Response", "--axis", "y", "-0.1", "1.1",
               "step=0.2", "anchor=0", "--axis", "x", "-0.2", "6.2", "step=1", "anchor=0"],
    "scatter": ["--x", "X", "--y", "Y", "--group", "Group", "--xlabel", "Coordinate x",
                "--ylabel", "Coordinate y", "--labels", "A", "B", "C"],
    "spectrum": ["--x", "X", "--y", "Original", "Shifted", "--xlabel", "Position (a.u.)",
                 "--ylabel", "Amplitude (a.u.)", "--axis", "x", "0", "10", "step=2"],
    "duo": ["--x", "Batch", "--y", "Selected", "Remaining", "--kind", "bar",
            "--xlabel", "Batch", "--axis", "y", "0", "100", "step=25"],
    "stack": ["--x", "X", "--y", "Fraction", "Slope", "--kind", "line", "--xlabel", "x",
              "--ylabels", "Logistic function", "Derivative", "--axis", "x", "-8", "8", "step=4"],
    "trio": ["--x", "Phase", "--y", "One", "Three", "Nine", "--kind", "line",
             "--xlabel", "Phase (rad)", "--ylabels", "1 term", "3 terms", "9 terms",
             "--axis", "y", "-1.5", "1.5", "step=0.5"],
    "quad": ["--x", "Ratio", "--y", "Low", "High", "Band", "Notch", "--kind", "line",
             "--xlabel", "Frequency ratio", "--axis", "x", "0.01", "100", "scale=log",
             "--axis", "y", "-0.05", "1.05", "step=0.25", "anchor=0"],
    "six": ["--x", "Time", "--y", "A", "B", "C", "D", "E", "F", "--kind", "line",
            "--xlabel", "Time (s)", "--ylabels", "k = 0", "k = 0.10", "k = 0.25",
            "k = 0.50", "k = 0.85", "k = 1.40", "--axis", "x", "0", "4", "step=1",
            "--axis", "y", "-1.1", "1.1", "step=0.5", "anchor=0"],
}


def csv_text(name):
    columns, observations = table(name)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(columns)
    for row in observations:
        writer.writerow(f"{(0.0 if abs(v) < 5e-8 else v):.7f}" if isinstance(v, float) else v for v in row)
    return stream.getvalue()


def arguments(name, source):
    accent = {"duo": TEAL, "trio": "#B64132", "stack": "#6443A1", "six": "#086D7D"}
    colors = ",".join((accent.get(name, BLUE), RED, TEAL))
    style = ["font=DejaVu Sans", "box=left-bottom", "ticks=primary", "direction=out",
             "minor=0", "frame=0.9", "ticklength=3.4", "tickwidth=0.8", "label=10",
             "tick=8.5", "legend=8.5", "line=1.45", "marker=4.5", "markers=o,s,^",
             "edge=0.95", "error=0.9", "cap=2.0", "dpi=300", f"colors={colors}",
             "edges=", "lines=", "letters=paren", "loc=off"]
    if name in ("single", "scatter", "spectrum"):
        style += ["width=105", "height=70", "loc=lower right" if name == "single" else "loc=upper right"]
    if name == "spectrum":
        style += ["line=1.25"]
    if name == "scatter":
        style += ["fill=solid", "marker=3.8", "edge=0.35", "loc=lower right"]
    if name == "duo":
        style += ["edge=0.5", "width=82", "height=59", "label=10.5", "tick=8"]
    if name == "stack":
        style += ["width=107", "height=46"]
    if name in ("trio", "six"):
        style += ["width=59", "height=48", "line=1.2", "hgap=0.38"]
    if name == "quad":
        style += ["width=78", "height=51"]
    return ["draw", str(source), "--template", name, "--name", f"gallery_{name}",
            *OPTIONS[name], "--set", *style]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", default="all", choices=["all", *OPTIONS])
    parser.add_argument("--write-data", type=Path, metavar="NEW_DIR",
                        help="Write fresh CSVs to a new directory instead of drawing")
    opts = parser.parse_args()
    names = list(OPTIONS) if opts.name == "all" else [opts.name]
    if opts.write_data:
        opts.write_data.mkdir(parents=True, exist_ok=False)
    for name in names:
        if opts.write_data:
            path = opts.write_data / (name + ".csv")
            with path.open("x", encoding="utf-8", newline="") as stream:
                stream.write(csv_text(name))
            print(path)
            continue
        source = DATA / (name + ".csv")
        if source.read_text(encoding="utf-8") != csv_text(name):
            raise ValueError(f"Example data changed: {source.name}. Use python-plot draw for your own file.")
        run = python_plot.main(arguments(name, source))
        print(f"{name} | {run['points']} points | {run['run']}")
        for note in run["notes"]:
            print(f"  {note}")


if __name__ == "__main__":
    main()
