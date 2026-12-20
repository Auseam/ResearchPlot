# Example gallery · 示例图库

[English guide](../README.md) · [中文指南](../README.zh-CN.md) · [Data generator / 数据生成器](../code/research_plot/demo_tables.py)

[**Editable offline library · 下载离线编辑器**](https://github.com/Auseam/ResearchPlot/releases/download/v0.3.0/Plot-Studio-v0.3.0.zip) · [Python Plot skill · 绘图技能](../.agents/skills/python-plot/SKILL.md)

Extract and open `index.html`, or build it with `python -m python_plot studio`. The eight table examples are editable. The additional axis demo uses a linear ramp and exponential growth. The spectrogram below is a separate Python recipe.

解压打开 `index.html`，或用 `python -m python_plot studio` 本地生成。八套表格示例均可编辑，另附线性和指数函数的坐标轴演示。下方的时频图需通过 Python 脚本修改。

Run from the repository root after installing Research Plot. Each of the eight table examples uses a synthetic CSV. The script checks the file against its formula before plotting. To try your own values, use the table CLI with a separate file.

安装后请从仓库根目录运行。八个表格示例都会先核对随附的模拟 CSV 是否与生成公式一致。替换数据时请另存文件，并用表格绘图命令单独绘制。

~~~sh
python examples/gallery.py all
~~~

Generate fresh copies of the eight CSVs in a **new** directory with `python examples/gallery.py --write-data demo-tables`. This command leaves the bundled files intact.

如需重新生成八张模拟表，可以运行 `python examples/gallery.py --write-data demo-tables`。目标目录必须尚不存在，仓库里的表格会保留。

| One panel · 单图 | Multiple panels · 多联图 | Python |
| --- | --- | --- |
| [Error bars · 误差棒](#single) | [Bars · 并排柱状图](#duo) · [Stack · 上下双图](#stack) | [Time–frequency map · 时频图](#sweeps) |
| [Scatter · 分组散点](#scatter) | [Fourier sums · 三联图](#trio) · [Log axes · 四联图](#quad) | [Recipe source · 脚本](../code/figure_recipes/sweeps.py) |
| [Peaks · 峰位平移](#spectrum) | [Damping · 六联图](#six) | [Task file · 任务定义](../requests/sweeps.json) |

<a name="single"></a>

## Response curves with error bars · 带误差棒的响应曲线

[**single.csv**](data/single.csv) · [Full size / 查看原图](gallery/single.png)

Two series follow `1 − exp(−kt)` with rates 0.90 and 0.32 per second. The two error columns contain illustrative half-widths. They have no statistical interpretation.

两条曲线的速率分别为每秒 0.90 和 0.32。两列误差是人为设定的对称半宽，不代表标准差或置信区间。

~~~sh
python examples/gallery.py single
~~~

[![Two saturating curves with error bars](gallery/single.png)](gallery/single.png)

<a name="scatter"></a>

## Grouped scatter · 分组散点

[**scatter.csv**](data/scatter.csv) · [Full size / 查看原图](gallery/scatter.png)

Three groups of 65 points share the same axes. The generator uses seed `1729`. The group column controls the legend, color and marker shape.

三组各 65 个模拟点，共用坐标轴。固定种子为 `1729`，分组列决定图例、颜色和点形。

~~~sh
python examples/gallery.py scatter
~~~

[![Three clouds of points with distinct markers](gallery/scatter.png)](gallery/scatter.png)

<a name="spectrum"></a>

## Shifted peaks · 合成峰位平移

[**spectrum.csv**](data/spectrum.csv) · [Full size / 查看原图](gallery/spectrum.png)

Five Gaussian peaks form the blue curve. The orange curve moves every center 0.36 units to the right with no change to its height or width.

蓝线由五个高斯峰叠加得到。橙线将各峰中心向右平移 0.36 个单位，保留各峰的高度和宽度。

~~~sh
python examples/gallery.py spectrum
~~~

[![Two curves with identical peak shapes and different centers](gallery/spectrum.png)](gallery/spectrum.png)

<a name="duo"></a>

## Paired bar charts · 并排柱状图

[**duo.csv**](data/duo.csv) · [Full size / 查看原图](gallery/duo.png)

Each fictional batch contains 100 items. The two panels show complementary counts on identical vertical scales.

每个虚构批次有 100 个对象。两幅图共用相同的纵轴范围，每个批次的两根柱子之和为 100。

~~~sh
python examples/gallery.py duo
~~~

[![Selected and remaining counts for eight fictional batches](gallery/duo.png)](gallery/duo.png)

<a name="stack"></a>

## Function and derivative · 函数与导数

[**stack.csv**](data/stack.csv) · [Full size / 查看原图](gallery/stack.png)

The top panel shows the logistic function. The lower one shows its analytic derivative `y(1 − y)` at the same x values.

上图为 Logistic 函数，下图为同一组横坐标上的解析导数 `y(1 − y)`。斜率在零点处最大。

~~~sh
python examples/gallery.py stack
~~~

[![A sigmoid and a bell-shaped derivative](gallery/stack.png)](gallery/stack.png)

<a name="trio"></a>

## Partial Fourier sums · 傅里叶部分和

[**trio.csv**](data/trio.csv) · [Full size / 查看原图](gallery/trio.png)

Compare 1, 3 and 9 odd harmonics of a square wave. The overshoot near the jumps comes from the finite series.

从左到右分别保留 1、3、9 个奇次谐波。跳变附近的过冲来自有限项级数。

~~~sh
python examples/gallery.py trio
~~~

[![Three approximations to a square wave](gallery/trio.png)](gallery/trio.png)

<a name="quad"></a>

## Logarithmic axes · 对数横轴四联图

[**quad.csv**](data/quad.csv) · [Full size / 查看原图](gallery/quad.png)

Four dimensionless curves share a logarithmic x axis from 0.01 to 100. Low and high sum to one, as do band and notch.

四条无量纲曲线的横轴均从 0.01 到 100，按对数排列。上排两条函数之和为 1，下排也一样。

~~~sh
python examples/gallery.py quad
~~~

[![Four analytic response curves with logarithmic horizontal scales](gallery/quad.png)](gallery/quad.png)

<a name="six"></a>

## Damping sweep · 衰减速率六联图

[**six.csv**](data/six.csv) · [Full size / 查看原图](gallery/six.png)

All panels show `exp(−kt) cos(2πt)` over four seconds. Only the damping rate changes, from 0 to 1.40 per second.

在固定的 4 秒窗口内对比 `exp(−kt) cos(2πt)`。只有衰减速率发生变化，范围为每秒 0 到 1.40。

~~~sh
python examples/gallery.py six
~~~

[![Six oscillations with progressively stronger damping](gallery/six.png)](gallery/six.png)

<a name="sweeps"></a>

## Crossing frequency sweeps · 交叉扫频

[Recipe / 绘图脚本](../code/figure_recipes/sweeps.py) · [Task / 任务定义](../requests/sweeps.json)

The script generates two four-second signals at 256 samples per second. One sweeps from 2 to 18 Hz and the other from 18 to 2 Hz. Their instantaneous frequencies coincide at 10 Hz at the two-second mark. The right panel shows the short-time Fourier transform of their sum with a 160-sample Hann window. The colors represent amplitude relative to the peak, with a display floor of −40 dB.

两段模拟信号时长均为 4 秒，采样率为 256 Hz。两者反向扫过 2 到 18 Hz，在第 2 秒相遇于 10 Hz。右图为两段信号相加后的短时傅里叶变换，采用长度为 160 个采样点的 Hann 窗。色标以峰值幅度为参照，显示下限为 −40 dB。

~~~sh
python -m research_plot run sweeps
~~~

[![Synthetic frequency sweeps and their joint spectrogram](gallery/sweeps.png)](gallery/sweeps.png)
