"""Render fixed-size panels with extra room measured from the actual labels."""
from __future__ import annotations

import math
import string
from contextlib import contextmanager

import matplotlib as mpl
import numpy as np
import sci_plot_framework as fw
from matplotlib import pyplot as plt, ticker, font_manager
from . import plot_editor, axis_views

MM = 72 / 25.4


@contextmanager
def publication(style):
    s = style
    with mpl.rc_context():
        fw.set_publication_style(fw.FigureStyle(font_family=s["font"], font_size=s["tick"],
                                              line_width=s["frame"], dpi=180, foreground="black"))
        installed = {f.name for f in font_manager.fontManager.ttflist}
        fonts = [s["font"], "DejaVu Sans", "Microsoft YaHei", "SimHei", "Noto Sans CJK SC"]
        mpl.rcParams.update({"font.family": list(dict.fromkeys(f for f in fonts if f in installed)),
                             "mathtext.fontset": "custom", "mathtext.rm": s["font"],
                             "mathtext.it": s["font"] + ":italic", "mathtext.bf": s["font"] + ":bold",
                             "mathtext.cal": "DejaVu Sans", "mathtext.sf": "DejaVu Sans",
                             "mathtext.tt": "DejaVu Sans Mono", "mathtext.bfit": "DejaVu Sans:italic:bold",
                             "axes.unicode_minus": True, "savefig.bbox": None, "text.usetex": False,
                             "lines.linewidth": s["line"], "lines.markersize": s["marker"],
                             "path.simplify": False, "axes.grid": False, "axes.labelsize": s["label"],
                             "legend.fontsize": s["legend"], "legend.frameon": False,
                             "axes.prop_cycle": mpl.cycler(color=s["colors"])})
        yield


def decorate(ax, s, xlabel, ylabel, title="", categories=None):
    ax.set_xlabel(xlabel or "\u00a0", labelpad=s["xpad"])
    ax.set_ylabel(ylabel or "\u00a0", labelpad=s["ypad"])
    if title:
        ax.set_title(title, fontsize=s["label"], pad=s["xpad"], y=1.0)
    full = s["box"] == "full"
    ax.spines[["right", "top"]].set_visible(full)
    all_ticks = full and s["ticks"] == "all"
    ax.tick_params(which="both", direction=s["direction"], right=all_ticks, top=all_ticks,
                   width=s["tickwidth"], labelsize=s["tick"], pad=s["tickpad"])
    ax.tick_params(which="major", length=s["ticklength"])
    ax.tick_params(which="minor", length=s["ticklength"] / 2)
    if s["ticks"] == "bottom":
        ax.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)
        ax.yaxis.get_offset_text().set_visible(False)
    ax.margins(x=s["margin"], y=s["margin"])
    for a, axis in (("x", ax.xaxis), ("y", ax.yaxis)):
        if categories and a == "x":
            if s["xscale"] == "log" or s["xstep"] or s["xlim"]:
                raise ValueError("类别轴不使用数值范围、步长或对数")
            ax.set_xticks(range(len(categories)), categories)
            if len(categories) * max(map(len, categories)) * s["tick"] * .6 > s["width"] * MM:
                ax.tick_params(axis="x", rotation=90)
            continue
        if s[a+"scale"] == "log":
            getattr(ax, "set_"+a+"scale")("log")
        if s[a+"lim"]:
            getattr(ax, "set_"+a+"lim")(*s[a+"lim"])
        if s[a+"step"]:
            lo, hi = getattr(ax, "get_"+a+"lim")()
            if abs(hi-lo)/s[a+"step"] > 100:
                raise ValueError(f"{a}step 过小，主刻度数超过 100")
            axis.set_major_locator(ticker.MultipleLocator(s[a+"step"]))
        elif s[a+"scale"] == "linear":
            axis.set_major_locator(ticker.MaxNLocator(nbins=5, min_n_ticks=3))
        if not s["minor"]:
            axis.set_minor_locator(ticker.NullLocator())
        elif s[a+"scale"] == "linear":
            axis.set_minor_locator(ticker.AutoMinorLocator(s["minor"]))
    if s["grid"]:
        ax.set_axisbelow(True)
        ax.grid(True, color="#DDDDDD", linewidth=0.4)


def paint(ax, curves, spec, s, categories, *, show_legend=True):
    kind = spec["kind"]
    if categories and s["yscale"] == "log":
        raise ValueError("普通柱状图使用线性纵轴")
    report, handles = [], []
    for i, (label, x, y, err) in enumerate(curves):
        valid = np.isfinite(x) & np.isfinite(y)
        low = y if err is None else y - err
        if ((s["xscale"] == "log" and np.any(x[valid] <= 0)) or
                (s["yscale"] == "log" and np.any(low[valid] <= 0))):
            raise ValueError(f"{label} 含非正数或误差棒跨零，无法取对数")
        face = s["colors"][i % len(s["colors"])]
        def pick(key):
            return s[key][i % len(s[key])] if s[key] else face
        line, edge = pick("lines"), pick("edges")
        if kind == "bar":
            w = .8 / len(curves)
            pos = x + (i-(len(curves)-1)/2)*w
            handle = ax.bar(pos, y, width=w, color=face, edgecolor=edge, linewidth=s["edge"], label=label)
        else:
            pos = x
            marker = pick("markers") if kind != "line" else None
            factor = {"s": .86, "^": 1.16, "v": 1.16, "<": 1.16, ">": 1.16, "D": .8}.get(marker, 1)
            adjacent = valid[:-1] & valid[1:]
            if kind == "line" and np.any(valid & ~np.r_[False, adjacent] & ~np.r_[adjacent, False]):
                raise ValueError(f"{label} 有孤立点，建议使用散点或点线图")
            dash = s["dash"]
            if kind == "line":
                cycle = [dash] + [d for d in ("solid","dashed","dashdot","dotted") if d != dash]
                dash = cycle[(i // len(s["lines"] or s["colors"])) % len(cycle)]
            handle, = ax.plot(x, y, color=line, linestyle="none" if kind == "scatter" else dash,
                    marker=marker, markerfacecolor=face if s["fill"] == "solid" else s["fill"],
                    markeredgecolor=edge, markeredgewidth=s["edge"], markersize=s["marker"]*factor,
                    label=label, zorder=3)
        handles.append(handle)
        if err is not None:
            ax.errorbar(pos[valid], y[valid], yerr=err[valid], fmt="none", color=edge,
                        capsize=s["cap"], elinewidth=s["error"], capthick=s["error"], zorder=2)
        inside = valid.copy()
        for data, axis in ((x, "x"), (y, "y")):
            if s[axis+"lim"]:
                a, b = sorted(s[axis+"lim"])
                inside &= (data >= a) & (data <= b)
        report.append(dict(label=label, points=int(valid.sum()), missing=int((~valid).sum()),
                           outside=int((valid & ~inside).sum())))
    if show_legend and s["loc"] != "off" and (s["loc"] != "auto" or len(curves)>1 or spec.get("labels")):
        loc = s["loc"]
        kw = dict(loc="upper left", bbox_to_anchor=(1.01, 1)) if loc=="outside" else dict(
            loc="best" if loc=="auto" else loc)
        symbols = kind == "scatter" or (kind == "both" and s.get("legendkey","full") == "symbol")
        legend = ax.legend(handles, [c[0] for c in curves], **kw, frameon=False,
                           handlelength=.85 if symbols else 1.35, labelspacing=s["legendgap"],
                           handletextpad=.46, borderaxespad=.25, borderpad=.22)
        if symbols:
            for entry in legend.get_lines():
                entry.set_linestyle("none")
    return report


def pack(fig, axes, s, cols):
    """Calculate shared gutters in points, leaving axis dimensions unchanged."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    if s["loc"] == "auto":
        for ax in axes:
            legend = ax.get_legend()
            if legend is None:
                continue
            box = legend.get_window_extent(renderer).padded(s["marker"] * fig.dpi / 144)
            paths = [line.get_transform().transform_path(line.get_path()) for line in ax.lines]
            if (any(p.intersects_bbox(box, filled=False) or box.count_contains(p.vertices) for p in paths)
                    or any(r.get_window_extent(renderer).overlaps(box) for r in ax.patches)):
                legend.set_loc("upper left")
                legend.set_bbox_to_anchor((1.01, 1))
        fig.canvas.draw()
    pt = 72 / fig.dpi
    w, h = s["width"]*MM, s["height"]*MM
    rows = math.ceil(len(axes)/cols)
    left = right = top = bottom = s["frame"]/2
    letters = len(axes)>1 and s["letters"] != "off"
    for ax in axes:
        b, t = ax.bbox, ax.get_tightbbox(renderer)
        left, right = max(left, (b.x0-t.x0)*pt), max(right, (t.x1-b.x1)*pt)
        top, bottom = max(top, (t.y1-b.y1)*pt), max(bottom, (b.y0-t.y0)*pt)
    if len(axes)>1:
        left, top = max(left, (4.75 if s["letters"]=="wide" else 3.8)*s["label"]), max(top, .62*s["label"])
    dx = w + max(w*s["hgap"], left+right+2)
    dy = h + max(h*s["vgap"], top+bottom+2)
    pad = s["outer"]
    W, H = left+w+(cols-1)*dx+right+pad*2, top+h+(rows-1)*dy+bottom+pad*2
    if W*H*(s["dpi"]/72)**2 > 90_000_000:
        raise ValueError("位图过大，请调低 dpi 或减少面板数")
    fig.set_size_inches(W/72, H/72)
    for j, ax in enumerate(axes):
        x, y = pad+left+j%cols*dx, H-pad-top-h-j//cols*dy
        ax.set_position([x/W, y/H, w/W, h/H])
        if letters:
            ch = string.ascii_lowercase[j]
            tag = {"paren":f"({ch})", "plain":ch, "wide":f"（{ch}）", "upper":f"({ch.upper()})"}[s["letters"]]
            fig.text((x-left)/W, (y+h)/H, tag,
                     fontsize=s["label"], va="center", ha="left", gid=f"pp-{j+1}-letter")
    return {"canvas_mm": [round(W/MM, 3), round(H/MM, 3)], "rows": rows, "cols": cols,
            "gap_mm": [round((dx-w)/MM, 3), round((dy-h)/MM, 3)]}


def render(series, meta, spec, s, out, panels=None):
    n = len(spec["y"]) if spec.get("panels") else 1
    cols = min(n, spec.get("panels") or 1)
    if not 1 <= n <= 26 or cols < 1 or spec.get("panels") == 0:
        raise ValueError("请使用正的面板列数，最多 26 个面板")
    if spec.get("ylabels") and len(spec["ylabels"]) != n:
        raise ValueError("--ylabels 需与面板数一致")
    if n > 1 and spec.get("title"):
        raise ValueError("多面板图请将总标题放在图注中")
    with publication(s):
        fig = plt.figure(figsize=(s["width"]/25.4, s["height"]/25.4))
        try:
            axes, stats = [], []
            changes = spec.get("text",{})
            legend_names = [{k.split("-")[-1]:v for k,v in changes.items()
                             if k.startswith(f"pp-{j+1}-legend-")} for j in range(n)]
            shared = (spec.get("group") and not spec.get("labels") and s["loc"]=="auto"
                      and all(names==legend_names[0] for names in legend_names))
            for j in range(n):
                ax = fig.add_axes([0, 0, 1, 1])
                axes.append(ax)
                curves = series[j::n]
                prefix = f"pp-{j+1}-"
                curves = [(changes.get(prefix+f"legend-{i}",c[0]) or "\u00a0",*c[1:])
                          for i,c in enumerate(curves,1)]
                if n > 1:
                    ylabel = meta["ylabels"][j]
                else:
                    ylabel = meta["ylabel"]
                if spec.get("ylabels"):
                    ylabel = spec["ylabels"][j]
                local = s.copy()
                views = {k:spec.get("views",{}).get(f"{j+1}.{k}") for k in "xy"}
                for k,view in views.items():
                    if not view:
                        continue
                    if k=="x" and meta["categories"]:
                        raise ValueError("类别横轴不支持数值范围和刻度")
                    local[k+"scale"], local[k+"lim"], local[k+"step"] = view["scale"],view["limits"],None
                stats.append(paint(ax, curves, spec, local, meta["categories"],
                                   show_legend=not shared or j == 0))
                decorate(ax, local, changes.get(prefix+"x",spec.get("xlabel",meta["xlabel"])),
                         changes.get(prefix+"y",spec.get("ylabel",ylabel)),
                         changes.get(prefix+"title",spec.get("title")),meta["categories"])
                for k,view in views.items():
                    if view:
                        axis_views.apply(ax,k,view,local)
                if panels is not None:
                    panels.append({**{k:views[k] or axis_views.initial(ax,k,local) for k in "xy"},
                                   "curves":axis_views.plotting_data(curves,local,spec["kind"])})
                for role, artist in (("x",ax.xaxis.label),("y",ax.yaxis.label),("title",ax.title)):
                    if prefix+role in changes:
                        artist.set_parse_math(False)
                if ax.get_legend():
                    for i,t in enumerate(ax.get_legend().get_texts(),1):
                        if prefix+f"legend-{i}" in changes:
                            t.set_parse_math(False)
                plot_editor.identify(ax, j, s)
            layout = pack(fig, axes, s, cols)
            layout["shared_legend"] = bool(n>1 and shared and axes[0].get_legend() is not None)
            plot_editor.move(fig, s)
            fig.canvas.draw()
            clipped = []
            for ax in axes:
                box = ax.get_tightbbox(fig.canvas.get_renderer())
                if min(box.x0, box.y0, fig.bbox.x1-box.x1, fig.bbox.y1-box.y1)<-1:
                    clipped.append(axes.index(ax)+1)
            if s.get("placements"):
                mpl.rcParams.update({"savefig.bbox":"tight", "savefig.pad_inches":s["outer"]/72})
                tight = fig.get_tightbbox(fig.canvas.get_renderer())
                layout["canvas_mm"] = [round(25.4*(v+2*s["outer"]/72),3) for v in (tight.width,tight.height)]
                if math.prod(layout["canvas_mm"])*(s["dpi"]/25.4)**2 > 90_000_000:
                    raise ValueError("移动后位图过大，请减小位移或 dpi")
            elif clipped:
                raise ValueError(f"面板 {clipped} 有文字越界，请增加 outer 或缩短标签")
            stem = out / "figure"
            paths = fw.save_figure(fig, stem, formats=("png","pdf","svg"), dpi=s["dpi"])
            fw.assert_exported_files(stem)
            fig.savefig(out/"preview.png", dpi=min(240, max(96, 1500/fig.get_figwidth())))
            return paths+[out/"preview.png"], stats, layout
        finally:
            plt.close(fig)
