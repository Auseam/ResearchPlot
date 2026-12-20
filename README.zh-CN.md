# Research Plot

[English](README.md) · **简体中文** · [示例图库](examples/README.md) · [Python 绘图脚本](code/figure_recipes/sweeps.py)

从 CSV、TSV 或 Excel 表格（`.xlsx` 或 `.xlsm`）选列出图，再用离线编辑器调整坐标轴、图例和文字。每次绘图都保留独立版本，同时导出 PDF、SVG、PNG 和一份记录输入与参数的清单。

[![两条模拟信号的频率分别上升和下降，右侧的时频图显示它们在第 2 秒交会于 10 Hz。](examples/gallery/sweeps.png)](code/figure_recipes/sweeps.py)

*两条模拟扫频信号在第 2 秒交会于 10 Hz。[运行绘图脚本](examples/README.md#sweeps)，即可复现左侧波形与右侧时频图。*

## 直接试用 Plot Studio

[**下载离线可编辑模板库（ZIP）**](https://github.com/Auseam/ResearchPlot/releases/download/v0.3.0/Plot-Studio-v0.3.0.zip) · [Codex 绘图技能](.agents/skills/python-plot/SKILL.md)

解压后打开 `index.html`，选一张图就能编辑，无需安装 Python、启动服务或登录。双击坐标标题、刻度或图例修改文字和范围，也能拖动位置。坐标轴示例左图每隔 1.5 标一次，右图使用对数轴。

- **保存副本**会把模拟数据与修改保存在 HTML 里。**导出模板**会生成不带曲线名称和数值的 JSON。勾选“导出模板时包含坐标设置”即可一并保存范围与刻度。随附的 `axes.json` 就包含这两项设置。
- **换成自己的数据**时需用 Python。离线 HTML 编辑当前图中内嵌的数据。多联图按子图顺序各选一列 Y。要沿用模板中的图型和坐标设置，请省略 `--kind` 和 `--axis`。

安装好 Python 包后，在解压得到的 `Plot-Studio` 文件夹的上一级运行下方命令，即可用两列模拟数据复现双图及其坐标设置。

~~~sh
python -m python_plot draw Plot-Studio/data/axes.csv --template Plot-Studio/templates/axes.json --x Time --y Ramp Growth
~~~

## 画第一张图

需要 Python 3.10 或更高版本。建议先激活独立虚拟环境。已经下载仓库的用户，在仓库根目录从安装命令开始即可。

~~~sh
git clone https://github.com/Auseam/ResearchPlot.git
cd ResearchPlot
python -m pip install -e .
python examples/gallery.py single
~~~

最后一条命令用 [26 个模拟点](examples/data/single.csv)画出两条带误差棒的响应曲线。终端会返回 `outputs/python_plot/gallery_single/` 下的新目录。打开 `preview.png` 检查效果，或用 `edit.html` 在本地微调。排版可选 `figure.pdf` 或 `figure.svg`。

## 用一句话调用 Python Plot

仓库已在 [Codex 项目技能目录](https://developers.openai.com/codex/skills/)中提供 [`$python-plot`](.agents/skills/python-plot/SKILL.md)。安装 Python 包后，从本仓库启动 Codex，确保它能使用同一个 Python 环境。可以直接这样说。

> $python-plot 用 examples/data/six.csv 画六联图，Time 是横轴，A 到 F 各画一条线。子图用 (a) 到 (f) 编号，只把第二幅纵轴设为 −1.5 到 1.5，间隔 0.5。给我可编辑版。

也可以直接执行第一条命令。第二条命令从公式重新生成离线模板库，并返回入口路径。模板库独立于个人样式，运行记录另存。

~~~sh
python -m python_plot draw examples/data/six.csv --template six --x Time --y A B C D E F --kind line --axis 2.y -1.5 1.5 step=0.5 --name panels
python -m python_plot studio
~~~

把 `RUN_DIR` 换成刚才的输出目录，执行 `python -m python_plot style "Paper draft" --from-run "RUN_DIR"` 保存当前工作目录中的命名样式。下次绘图加 `--style "Paper draft"` 即可。希望改为今后的默认样式时才在保存命令加 `--default`。想连同排版一起复用时选 JSON 模板。

## 选一个接近目标的版式

| [带误差棒的曲线](examples/README.md#single) | [分组散点](examples/README.md#scatter) |
| --- | --- |
| [![两条逐渐趋于平台的响应曲线，含示意误差棒](examples/gallery/single.png)](examples/README.md#single) | [![三组散点以颜色和点形区分](examples/gallery/scatter.png)](examples/README.md#scatter) |
| [曲线平移对比](examples/README.md#spectrum) | [六联图](examples/README.md#six) |
| [![五个高斯峰合成的曲线及其平移结果](examples/gallery/spectrum.png)](examples/README.md#spectrum) | [![统一坐标范围对比六种衰减速率](examples/gallery/six.png)](examples/README.md#six) |

[查看全部八套表格模板和自定义脚本 →](examples/README.md) 每个示例都提供预览、运行命令和数据或公式。图库全部采用模拟数据。

## 换成自己的表格

先用仓库中的[双系列 CSV](examples/response.csv) 试跑，再替换文件名和列名。Excel 用 `--sheet` 选工作表，第二行是表头时加 `--header 2`。

~~~sh
python -m python_plot inspect examples/response.csv
python -m python_plot draw examples/response.csv --x Time --y Control Variant --xlabel "Time (s)" --ylabel "Response (a.u.)" --name response
~~~

| 目标 | 选项或命令 |
| --- | --- |
| 两列 Y 分成左右两幅图 | `--template duo` |
| 只画散点 | `--kind scatter` |
| 每列 Y 配一列对称误差 | 表中有对应列时加 `--yerr ControlErr VariantErr` |
| 横轴显示 0 到 6，间隔为 1 | `--axis x 0 6 step=1` |
| 查看所有模板名 | 单独运行 `python -m python_plot templates` |

绘图保留表格行序，按相邻观测点连线，缺失的 Y 值会让曲线断开。使用中文标签时，请安装可用的中文字体，例如 Noto Sans CJK SC。可通过 `--set "font=Noto Sans CJK SC"` 显式指定。

## 离线编辑和复画

1. 在本地浏览器打开 `edit.html`。双击标题或刻度调整文字与坐标范围，保存副本为 `edited.html`。
2. 将下方的 `RUN_DIR` 换成绘图命令返回的目录，`edited.html` 换成所保存副本的路径。

~~~sh
python -m python_plot redraw "RUN_DIR" --edits "edited.html"
~~~

复画会生成新版本。`plot.json` 保留选列、输入校验值、样式及各输出文件的校验值。源表修改后需重新检查并绘图。编辑页内嵌绘图数据，清单可能含本机绝对路径。分享前请检查图中文字、文件内容及元数据。只分享排版时可导出样式模板。

## 用 Python 组合复杂图形

[扫频脚本](code/figure_recipes/sweeps.py) 组合了 Matplotlib 坐标轴、SciPy 变换和 Research Plot 的导出函数。[响应曲线脚本](code/figure_recipes/response.py) 展示了如何读取表格。在仓库根目录运行下列命令。

~~~sh
python -m research_plot doctor
python -m research_plot check sweeps
python -m research_plot run sweeps
python -m research_plot status
~~~

结果保存在 `outputs/sweeps/` 下的新版本目录中。任务会执行 Python 代码，请只运行可信脚本。用 `python -m research_plot new --name Example --mode visual` 创建自己的任务。

## 测试与许可

~~~sh
python -m pip install -e ".[dev]"
python -m pytest -q
~~~

原创部分可选择 [MIT](LICENSE-MIT) 或 [Apache-2.0](LICENSE-APACHE)。依赖及相关许可见[第三方说明](THIRD_PARTY.md)。
