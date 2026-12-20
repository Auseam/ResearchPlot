"""One-command table plotting and style recall, powered by Research Plot."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import warnings
from pathlib import Path

import matplotlib
import numpy as np

from research_plot import plot_styles as ps
from research_plot import plot_editor, axis_views
from research_plot.project import next_run_id, sha256_file, write_json
from research_plot.table_data import DELIMITERS, read_table, series_from
from research_plot.table_render import render

OUTPUTS = ps.ROOT / "outputs" / "python_plot"


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest="command", required=True)
    inspect = cmd.add_parser("inspect", help="查看工作表、列和首三行")
    draw = cmd.add_parser("draw", help="按列画图")
    draw.add_argument("--template", help="标准模板名称或 JSON 文件")
    cmd.add_parser("templates", help="列出标准模板版式和文件")
    cmd.add_parser("studio", help="生成离线模板库和坐标轴示例，仅使用模拟数据")
    redraw = cmd.add_parser("redraw", help="按某版的输入与样式重新画图")
    style = cmd.add_parser("style", help="从样图或已有模板保存个人样式")
    show = cmd.add_parser("styles", help="查看默认值和可选模板")
    show.add_argument("template", nargs="?")
    for a in (draw, inspect):
        a.add_argument("source", type=Path)
        a.add_argument("--sheet")
        a.add_argument("--header", default=1, type=int)
        a.add_argument("--sep", choices=list(DELIMITERS))
        a.add_argument("--encoding", default="utf-8-sig")
    for a in (draw, redraw):
        a.add_argument("--name")
        a.add_argument("--x")
        a.add_argument("--y", nargs="+")
        a.add_argument("--yerr", nargs="+")
        a.add_argument("--labels", nargs="+")
        a.add_argument("--group")
        a.add_argument("--panels", type=int, help="每个 Y 一幅图，指定每行列数")
        a.add_argument("--axis", action="append", nargs="+", help="如 --axis 2.y 0 9 step=1.5 或 --axis x 1 100 scale=log")
        a.add_argument("--kind", choices=["scatter", "line", "both", "bar"])
        a.add_argument("--xlabel")
        y = a.add_mutually_exclusive_group()
        y.add_argument("--ylabel")
        y.add_argument("--ylabels", nargs="+")
        a.add_argument("--title")
    for a in (draw, redraw, style):
        a.add_argument("--style")
        a.add_argument("--edits", type=Path, help="编辑器保存的 HTML 副本或模板 JSON")
        a.add_argument("--set", dest="changes", nargs="+", metavar="KEY=VALUE")
    redraw.add_argument("run", type=Path)
    style.add_argument("name")
    style.add_argument("--from-run", type=Path)
    style.add_argument("--default", action="store_true")
    style.add_argument("--with-view", action="store_true")
    return p


def manifest(run):
    path = run / "plot.json" if run.is_dir() else run
    data = json.loads(ps.load(path))
    if data.get("schema") != "python-plot/1":
        raise ValueError("请指定本工具输出目录或 plot.json")
    data["style"] = {**ps.get_style("paper")[1], **data["style"]}
    return data


def save_style(a):
    if a.with_view and ((a.from_run and manifest(a.from_run)["spec"].get("views")) or
                        (a.edits and plot_editor.config(a.edits).get("views"))):
        raise ValueError("个人样式不含逐图坐标配置，请在编辑器勾选“导出模板时包含坐标设置”并使用 --template")
    if a.from_run and a.style:
        raise ValueError("选择 --from-run 或 --style 其中一个")
    if a.from_run:
        base = manifest(a.from_run)["style"].copy()
        if not a.with_view:
            for k in ps.VIEW:
                base[k] = ps.get_style("paper")[1][k]
    else:
        names, default = ps.catalog()
        base = (plot_editor.base_for(a.style,a.edits)[1] if a.edits else
                ps.get_style(a.style or (a.name if a.name in names else default))[1])
    new = ps.change(plot_editor.merge(base, a.edits), a.changes)
    current, current_style = ps.get_style()
    if a.name == current and not a.default and new != current_style:
        raise ValueError("该名称已是默认模板。另存请换名，更新默认请加 --default")
    path = ps.remember(a.name, new, a.default)
    return {"saved": str(path), "default": ps.catalog()[1], "name": a.name}


def draw(a, opts, *, out=None):
    saved = manifest(a.run) if a.command=="redraw" else None
    if not saved and a.template:
        if a.edits:
            raise ValueError("--template 与 --edits 选择一个")
        a.edits = plot_editor.template_file(a.template)
    cfg = plot_editor.config(a.edits) if a.edits else {}
    fmt = plot_editor.format_settings(cfg) if not saved else {}
    if saved:
        spec = saved["spec"]
        src = Path(saved["source"])
        if sha256_file(src) != saved["sha256"]:
            raise ValueError("输入文件已变化，请重新 inspect 并用 draw 明确选择新版数据")
        if a.y is not None and a.y != spec["y"]:
            for key in ("labels", "yerr", "ylabel", "ylabels"):
                spec.pop(key, None)
        if a.x is not None and a.x != spec["x"]:
            spec.pop("xlabel", None)
        if a.group is not None and a.group != spec.get("group"):
            spec.pop("labels", None)
        if a.ylabel is not None:
            spec.pop("ylabels", None)
        if a.ylabels is not None:
            spec.pop("ylabel", None)
    else:
        spec = {"read": opts}
        src = a.source.resolve(strict=True)
        if fmt:
            spec["kind"] = fmt["kind"]
            if fmt["count"] > 1:
                if not a.y or len(a.y) != fmt["count"]:
                    raise ValueError(f"这个模板需要 {fmt['count']} 个纵坐标列，每个面板一列")
                spec["panels"] = fmt["columns"]
    for key in ("x", "y", "yerr", "labels", "group", "kind", "xlabel", "ylabel",
                "ylabels", "title", "panels"):
        if getattr(a, key) is not None:
            spec[key] = getattr(a, key)

    if saved and not a.style:
        template, s = saved["template"], saved["style"]
        if "snapshot" in cfg:
            # Apply the saved scale to its original geometry, even on a later run.
            template, base = plot_editor.base_for(None, a.edits)
            s = {**base, **{k:s[k] for k in ps.VIEW}}
    else:
        template, s = plot_editor.base_for(a.style,a.edits)
    s = ps.change(plot_editor.merge(s, a.edits), a.changes)
    version = sha256_file(src)
    series, meta = series_from(src, spec)
    token = plot_editor.binding(version,spec)
    n = len(spec["y"]) if spec.get("panels") else 1
    axis_views.merge(spec, cfg, token, n, saved, a, series, s)
    if saved:
        if saved.get("binding") != token:
            spec.pop("text",None)
        edits = plot_editor.labels_for(cfg,token,n,len(series))
        changes = {**spec.pop("text",{}), **edits}
        # Explicit CLI titles replace only the matching fields in the saved edit.
        overrides = {"x": a.xlabel is not None, "y": a.ylabel is not None or a.ylabels is not None,
                     "legend": a.labels is not None, "title": a.title is not None}
        changes = {k:v for k,v in changes.items() if not overrides[k.split("-")[2]]}
        if changes:
            spec["text"] = changes
    if sha256_file(src) != version:
        raise ValueError("读取期间源文件变化，请核对后重试")
    name = a.name or (saved["name"] if saved else re.sub(r"[^\w-]", "_", src.stem)[:72])
    if not re.fullmatch(r"[\w-]{1,80}", name):
        raise ValueError("--name 请使用中文、字母、数字、下划线或连字符")
    if out is None:
        parent = OUTPUTS / name
        out = parent / next_run_id(parent)
    out.mkdir(parents=True, exist_ok=False)
    notes = []
    if len(spec["y"])>1 and not spec.get("panels") and not spec.get("ylabel"):
        notes.append("未指定多列共用的纵坐标标题，未推断单位")
    if spec["read"]["sheet"]:
        notes.append("Excel 按存储值绘制，不应用显示百分比或格式换算")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("once")
        panels = []
        paths, stats, layout = render(series, meta, spec, s, out, panels)
        paths.append(plot_editor.bundle(out, s, name, template, spec, layout, token, panels))
    notes += list(dict.fromkeys(str(w.message) for w in caught))
    if any(r["outside"] for panel in stats for r in panel):
        notes.append("有点在设定视图之外，见各序列 outside 计数")
    if any(r["missing"] for panel in stats for r in panel):
        notes.append("缺失值保留为断点，见各序列 missing 计数")
    record = {"schema":"python-plot/1", "name":name, "source":str(src), "sha256":version,
              "template":template, "style":s, "spec":spec, "table":meta, "binding":token,
              "layout":layout, "series":stats, "notes":notes,
              "versions":{"python":sys.version.split()[0], "matplotlib":matplotlib.__version__,
                          "numpy":np.__version__},
              "outputs":{p.name:sha256_file(p) for p in paths}}
    write_json(out / "plot.json", record)
    return {"run":str(out), "template":template, "panels":len(stats),
            "points":sum(r["points"] for panel in stats for r in panel), "notes":notes}


def _read_options(a):
    return {k: getattr(a, k, None) for k in ("sheet", "header", "sep", "encoding")}


def _draw_demo(argv, target):
    a = parser().parse_args(argv)
    return draw(a, _read_options(a), out=target)


def main(argv=None):
    a = parser().parse_args(argv)
    if a.command == "studio":
        from research_plot.studio import build
        return build(OUTPUTS / "studio", _draw_demo)
    if a.command=="templates":
        return [{"name":f.stem, "title":cfg.get("title", f.stem), **plot_editor.format_settings(cfg), "file":str(f)}
                for f in sorted(plot_editor.TEMPLATES.glob("*.json")) for cfg in [plot_editor.config(f)]]
    if a.command=="styles":
        styles, default = ps.catalog()
        name, style = ps.get_style(a.template)
        return {"default":default, "available":list(styles), "name":name, "style":style}
    if a.command=="style":
        return save_style(a)
    opts = _read_options(a)
    if a.command=="inspect":
        return read_table(a.source, preview=True, **opts)
    return draw(a, opts)


def entrypoint():
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, RuntimeError, csv.Error, LookupError) as exc:
        sys.exit(f"python-plot  {exc}")


if __name__ == "__main__":
    entrypoint()
