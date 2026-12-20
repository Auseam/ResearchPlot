"""Build the offline template library from trusted, generated examples."""
from __future__ import annotations

import csv
import html
import json
from pathlib import Path
import re
from shutil import copyfile

from . import plot_editor, plot_styles
from .demo_tables import arguments, csv_text
from .project import next_run_id

LAYOUTS = {
    "single": ("响应曲线", "Error bars", "1 × 1"),
    "scatter": ("分组散点", "Grouped scatter", "1 × 1"),
    "spectrum": ("谱线平移", "Shifted peaks", "1 × 1"),
    "duo": ("并排柱图", "Paired bars", "1 × 2"),
    "stack": ("函数与导数", "Function & derivative", "2 × 1"),
    "trio": ("傅里叶级数", "Fourier sums", "1 × 3"),
    "quad": ("对数横轴", "Logarithmic axes", "2 × 2"),
    "six": ("阻尼振荡", "Damped waves", "2 × 3"),
}


def _axis_example(path):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["Time", "Ramp", "Growth"])
        for i in range(41):
            writer.writerow([i / 4, f"{0.75 + 0.75 * i / 4:.5f}", f"{10 ** (-1.8 + 0.09 * i):.7f}"])
    return ["draw", str(path), "--template", "duo", "--name", "axes",
            "--x", "Time", "--y", "Ramp", "Growth", "--kind", "line",
            "--xlabel", "Time (s)", "--ylabels", "Linear ramp", "Exponential growth",
            "--axis", "1.y", "0", "9", "step=1.5", "anchor=0",
            "--axis", "2.y", "0.01", "100", "scale=log",
            "--set", "loc=off", "width=80", "height=63", "line=1.6", "box=left-bottom",
            "font=DejaVu Sans", "colors=#1169A3,#CA4D32", "ticks=primary", "direction=out"]


def _page_and_template(run: Path, library: Path, name: str):
    raw = (run / "edit.html").read_text(encoding="utf-8")
    start = '<script id="payload" type="application/json">'
    head, marker, rest = raw.partition(start)
    block, end, tail = rest.partition("</script>")
    if not marker or not end:
        raise ValueError("Missing editor data")
    data = json.loads(block)
    # Drop the SVG creation timestamp and generator metadata from the demo.
    data["svg"] = re.sub(r"<metadata>.*?</metadata>", "", data["svg"], flags=re.S)
    serialized = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    editor = library / "edit" / f"{name}.html"
    editor.write_text(head + marker + serialized + end + tail, encoding="utf-8", newline="\n")
    cfg = plot_editor.config(editor)
    # Only the axis demonstration explicitly opts into fixed viewing ranges.
    template = {key: cfg[key] for key in ("schema", "template", "snapshot", "values", "format")}
    if name == "axes":
        template["views"] = cfg["views"]
    (library / "templates" / f"{name}.json").write_text(
        json.dumps(template, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    copyfile(run / "preview.png", library / "previews" / f"{name}.png")


def _card(name):
    zh, en, size = LAYOUTS[name]
    return f'''<article>
      <a class="open" href="edit/{name}.html">
        <div class="thumb"><img src="previews/{name}.png" alt=""></div>
        <div class="caption"><span><b>{zh}</b><small lang="en">{html.escape(en)}</small></span>
        <span class="type">{size}</span><span class="arrow" aria-hidden="true">↗</span></div>
      </a>
      <div class="files"><code>{name}</code>
        <a href="data/{name}.csv" download aria-label="{zh} CSV">CSV</a>
        <a href="templates/{name}.json" download aria-label="{zh} JSON">JSON</a>
      </div>
    </article>'''


def build(parent: Path, draw_demo):
    """The library is portable. Provenance files stay in a separate sibling."""
    version = parent / next_run_id(parent)
    version.mkdir(parents=True, exist_ok=False)
    library = version / "Plot-Studio"
    for child in ("data", "previews", "edit", "templates"):
        (library / child).mkdir(parents=True)
    with plot_styles.bundled_only():
        for name in [*LAYOUTS, "axes"]:
            source = library / "data" / f"{name}.csv"
            if name == "axes":
                args = _axis_example(source)
            else:
                source.write_text(csv_text(name), encoding="utf-8", newline="\n")
                args = arguments(name, source)
            run = version / "runs" / name
            draw_demo(args, run)
            _page_and_template(run, library, name)
    page = (plot_styles.ASSETS / "studio.html").read_text(encoding="utf-8")
    cards = "\n".join(_card(name) for name in LAYOUTS)
    index = library / "index.html"
    index.write_text(page.replace("<!-- plots -->", cards), encoding="utf-8", newline="\n")
    return {"index": str(index), "templates": len(LAYOUTS), "axis_demo": str(library / "edit/axes.html"),
            "runs": str(version / "runs")}
