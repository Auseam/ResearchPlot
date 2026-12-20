# Research Plot

从 CSV、TSV 或 Excel 表格生成科研图，导出 PDF、SVG 和 PNG。可在离线编辑器中调整坐标、图例与标签，也可用 Python 脚本复现多面板图、误差棒、插图和标注。

## 三分钟出图

在克隆后的仓库根目录使用 Python 3.10 或更高版本。建议使用独立虚拟环境。

~~~sh
python -m pip install -e ".[dev]"
python -m python_plot inspect examples/response.csv
python -m python_plot draw examples/response.csv --x Time --y Control Variant --xlabel "Time (s)" --ylabel "Response (a.u.)" --name response
~~~

命令会打印本次输出目录。每次绘图在 `outputs/python_plot/` 下新建版本，保留输入列、样式、点数和文件校验值。`figure.pdf` 和 `figure.svg` 适合排版，`preview.png` 可快速检查。示例只有两组虚构数据，连线用于展示趋势。插值不能增加实测点数。

## 调整样式

- 用 `python -m python_plot templates` 列出八个模板。绘图时加 `--template duo` 可将两列排在两个面板。`--kind scatter` 只画点，`--yerr` 指定误差列。
- 在本机打开输出目录里的 HTML 编辑器，完成调整后保存副本。再次绘图时加 `--edits 路径`。编辑器和导出的图形都可能包含原始标签与数据。
- 默认字体使用 Matplotlib 自带的 DejaVu Sans。中文标签需要已安装的中文字体，例如在已安装 Noto Sans CJK SC 的系统上传入 `--set "font=Noto Sans CJK SC"`。

## 可复现的 Python 工作流

~~~sh
python -m research_plot doctor
python -m research_plot check response
python -m research_plot run response
python -m research_plot status
python -m pytest -q
~~~

`requests/response.json` 指向合成表格与 [绘图脚本](code/figure_recipes/response.py)。命令会在 `outputs/response/` 下创建新版本，并记录输入与输出。`code/sci_plot_framework.py` 提供布局、色板、误差棒、比例尺等绘图函数。用 `python -m research_plot new --name Example --mode visual` 建立自己的脚本和任务。

仅运行自己信任的任务与 Python 脚本。表格工具可独立安装，任务命令从含 `pyproject.toml` 和 `code/` 的项目根目录运行。默认忽略输出和个人样式，公开结果前还应检查路径、元数据和图中标签。

## 许可

原创部分可选择 [MIT](LICENSE-MIT) 或 [Apache-2.0](LICENSE-APACHE)。上游代码、资源和数据按各自的[第三方说明](THIRD_PARTY.md)使用。
