---
name: python-plot
description: Draw or revise scientific plots from CSV, TSV, TXT, DAT and Excel tables with Research Plot. Use for 选列绘图、分组、误差棒、多联图、刻度、对数轴、离线编辑 and reusable layouts. Excludes image digitization and scientific interpretation.
---

# Python Plot

Use the user's language. Work in the chosen project folder. Its `outputs/python_plot/` and `plot_styles/user/` directories hold versioned runs and personal styles. Use a Python environment with Research Plot installed. If the module is unavailable, locate the repository and install with `python -m pip install -e .` in an appropriate virtual environment, or tell the user what dependency is missing. Keep the same working directory for follow-up operations.

## Make the first figure

- When the table, columns and units are unambiguous, draw directly. Otherwise run `python -m python_plot inspect "table.csv"`. This prints a small preview, so keep it local. For workbooks use `--sheet "Data"`, for alternate headers `--header 3` or `--header 0`, and for positional columns `--x "@A" --y "@B" "@D"`. Ask only about unresolved choices. Use the specified input, including its units and row order.
- Use `python -m python_plot templates` for layouts and `python -m python_plot styles` for available styles and the current default. To offer an editable library of synthetic examples, run `python -m python_plot studio` and return its `index` path. It does not open a browser.
- A single panel can overlay several Y columns. Use `single`, `scatter` or `spectrum`. For one Y per panel, use `duo` (1 × 2), `stack` (2 × 1), `trio` (1 × 3), `quad` (2 × 2) or `six` (2 × 3). Order is left to right, then down. `--set letters=wide` selects full-width labels. `--kind line`, `scatter`, `both` or `bar` overrides the mark type. `--group Group` splits groups within a panel. Supply one symmetric `--yerr` column per Y when provided.
- Keep missing values as gaps. Do not fit, reorder, silently remove nonpositive data on log axes, or invent error bars or labels. If a log scale is incompatible with data or error extents, report the conflict.

~~~sh
python -m python_plot draw examples/data/single.csv --template single --x Time --y Fast Slow --yerr FastErr SlowErr --xlabel "Time (s)" --ylabel "Response" --name first
python -m python_plot draw examples/data/six.csv --template six --x Time --y A B C D E F --kind line --axis x 0 4 step=1 --axis 2.y -1.5 1.5 step=0.5 --name panels
~~~

## Revise, save and reuse

Keep the run directory returned by the command. Replace `RUN_DIR` and example file paths with the actual paths. Each redraw creates a new version.

~~~sh
python -m python_plot redraw "RUN_DIR" --set line=1.2 frame=0.9 label=10 xpad=4 ypad=4
python -m python_plot redraw "RUN_DIR" --edits "saved-copy.html"
python -m python_plot draw "new.csv" --x Time --y First Second --template "pair.json"
~~~

- `--axis y 0 9 step=1.5 anchor=0` sets the tick interval and reference. Select one panel with `--axis 2.y 0 9 step=1.5`. Specify positions with `--axis x 0 10 ticks=0,1.5,4,8`. Use `--axis y 0.01 100 scale=log` for positive values, or reverse the endpoints for a descending axis. Repeat `--axis` for independent axes.
- For manual edits give the run's `edit.html`. Double-click tick labels, axis text or legend entries. Save a copy (保存副本) to retain the data and edits. Pass the copy to `redraw --edits` only for the matching source and column selection. If the file has changed, inspect it and start a new draw.
- For new data, export a template (导出模板). JSON stores presentation without series names or raw values. Include axes only on request (导出模板时包含坐标设置). Check exported ranges and style names before sharing. Pass the JSON file to `draw --template`.
- Save a named style with `python -m python_plot style "Paper draft" --from-run "RUN_DIR"`, then use `--style "Paper draft"`. Only add `--default` when asked to change future plots. Use a JSON template for panel-specific axes. A named style does not fix the panel count.
- Inspect `preview.png`, notes, point counts, missing values and clipping. Provide direct links to `edit.html`, `preview.png`, `figure.pdf`, `figure.svg` and `plot.json` as appropriate. The editor contains selected data, even outside the displayed range. The manifest includes the source path. Keep both private unless sharing is explicitly intended.
