# Research Plot

**English** · [简体中文](README.zh-CN.md) · [Example gallery](examples/README.md) · [Python recipe](code/figure_recipes/sweeps.py)

Turn a CSV, TSV or Excel table (`.xlsx` or `.xlsm`) into a figure you can revise. Pick columns, draw a first draft, then adjust the axes and labels in an offline editor. Every run gets its own folder with PDF, SVG, PNG and a record of the inputs and settings.

[![Two synthetic frequency sweeps cross at 10 Hz after two seconds. The two waveforms are on the left and a spectrogram of their sum is on the right.](examples/gallery/sweeps.png)](code/figure_recipes/sweeps.py)

*Two synthetic signals meet at 10 Hz after two seconds. [Run the recipe](examples/README.md#sweeps) to reproduce both waveforms and the time–frequency plot.*

## Draw your first figure

Use Python 3.10 or later. Run these commands in an activated virtual environment. If you already have a copy of the repository, start at the installation step in its root directory.

~~~sh
git clone https://github.com/Auseam/ResearchPlot.git
cd ResearchPlot
python -m pip install -e .
python examples/gallery.py single
~~~

The last command plots two response curves with error bars from [26 synthetic points](examples/data/single.csv). It prints a new directory under `outputs/python_plot/gallery_single/`. Open `preview.png` to check the figure or `edit.html` to refine it locally. Use `figure.pdf` or `figure.svg` for layout.

## Choose a layout

| [Error bars](examples/README.md#single) | [Grouped scatter](examples/README.md#scatter) |
| --- | --- |
| [![Two responses approaching a plateau with illustrative symmetric errors](examples/gallery/single.png)](examples/README.md#single) | [![Three generated groups distinguished by color and marker shape](examples/gallery/scatter.png)](examples/README.md#scatter) |
| [Two shifted curves](examples/README.md#spectrum) | [Six synchronized panels](examples/README.md#six) |
| [![A sum of five Gaussian peaks and a shifted copy](examples/gallery/spectrum.png)](examples/README.md#spectrum) | [![Oscillations shown at six different damping rates](examples/gallery/six.png)](examples/README.md#six) |

[Explore all eight table templates and the custom recipe →](examples/README.md) Each entry includes the data or formula, a command, and a preview. All examples use synthetic data.

## Plot a table of your own

Try the following commands with the included [two-series CSV](examples/response.csv), then substitute your file and headers. Use `--sheet` to select an Excel worksheet or `--header 2` if the column names are on the second row.

~~~sh
python -m python_plot inspect examples/response.csv
python -m python_plot draw examples/response.csv --x Time --y Control Variant --xlabel "Time (s)" --ylabel "Response (a.u.)" --name response
~~~

| Goal | Option or command |
| --- | --- |
| Put each series in a separate panel | `--template duo` for two Y columns |
| Display points without connecting lines | `--kind scatter` |
| Read one symmetric error column per series | `--yerr ControlErr VariantErr` when those columns exist |
| Set an explicit horizontal scale | `--axis x 0 6 step=1` |
| See all built-in layouts | Run `python -m python_plot templates` |

The table tool preserves row order. Lines join successive observations and missing Y values break the line. For Chinese labels, install a suitable font such as Noto Sans CJK SC. Some command help, diagnostics and editor controls are currently in Chinese.

## Edit and redraw

1. Open `edit.html` in a local browser. Double-click a label or tick to change text or scale. Save a copy as `edited.html`.
2. Substitute the directory printed by the draw command for `RUN_DIR` and the saved file path for `edited.html`.

~~~sh
python -m python_plot redraw "RUN_DIR" --edits "edited.html"
~~~

The original run stays intact. `plot.json` records the selected columns, source checksum, style and output checksums. If the source changes, inspect it again and make a new drawing. The editor embeds data and the record can include absolute paths. Review the labels, metadata and contents of any files you share. Export a style template when you only want to share formatting.

## Use Python for a custom figure

The [sweep recipe](code/figure_recipes/sweeps.py) combines Matplotlib axes, a SciPy transform and the Research Plot export helpers. The [response recipe](code/figure_recipes/response.py) reads a table. Run these commands from the repository root.

~~~sh
python -m research_plot doctor
python -m research_plot check sweeps
python -m research_plot run sweeps
python -m research_plot status
~~~

The runner puts the files in a new directory under `outputs/sweeps/`. Only run trusted recipes, since they execute Python code. To start your own, run `python -m research_plot new --name Example --mode visual`.

## Tests and license

~~~sh
python -m pip install -e ".[dev]"
python -m pytest -q
~~~

Original work is available under your choice of [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). See [third-party notices](THIRD_PARTY.md) for dependencies.
