"""Eight examples for the public table CLI, built from formulas only.

Run from the repository root after installing the project. With no option the
program checks the distributed CSVs against the formulas before drawing.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import python_plot
from research_plot.demo_tables import OPTIONS, arguments, csv_text

DATA = Path(__file__).resolve().parent / "data"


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
