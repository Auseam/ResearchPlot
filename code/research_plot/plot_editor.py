"""Bundle the Matplotlib SVG as an offline editor and apply its passive JSON styles."""
from __future__ import annotations

import json
import hashlib
import math
import re
import warnings
from pathlib import Path

from matplotlib.transforms import offset_copy
from matplotlib.container import ErrorbarContainer

from . import plot_styles as ps

FIELDS = {"font", "label", "tick", "legend", "line", "frame", "tickwidth", "edge", "marker"}
ID = re.compile(r"^pp-[1-9]\d?-(x|y|title|legend|letter)$")
TEMPLATES = ps.ASSETS / "templates"


def template_file(name):
    file = Path(name)
    if file.suffix.lower() != ".json":
        if not re.fullmatch(r"[a-z0-9-]+", name):
            raise ValueError("请用 templates 查看模板名，或给出模板 JSON 路径")
        file = TEMPLATES / (name + ".json")
    if not file.is_file():
        raise ValueError(f"未找到模板 {name}，用 templates 查看可选项")
    return file


def format_settings(cfg):
    fmt = cfg.get("format")
    if fmt is None:
        return {}
    if not isinstance(fmt, dict) or fmt.get("kind") not in ("both","line","scatter","bar"):
        raise ValueError("不支持的图型")
    n, cols = fmt.get("count"), fmt.get("columns")
    if type(n) is not int or type(cols) is not int or not 1 <= cols <= n <= 26:
        raise ValueError("模板的面板数量或列数错误")
    return {"count":n,"columns":cols,"kind":fmt["kind"]}


def binding(digest, spec):
    # Edits describe the selected data and their ordering, never a replacement data source.
    fields = ("read","x","y","group","yerr")
    count = len(spec["y"]) if spec.get("panels") else 1
    key = json.dumps([digest, count, {k:spec.get(k) for k in fields}],sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest()


def labels_for(cfg, token, n, total):
    text = cfg.get("text", {})
    if not text:
        return {}
    if token != cfg.get("binding"):
        raise ValueError("编辑副本与当前数据或列选择不匹配。换数据请用 draw，只继承格式")
    if not isinstance(text,dict):
        raise ValueError("文字配置错误")
    for key, value in text.items():
        match = re.fullmatch(r"pp-([1-9]\d?)-(?:x|y|title|legend-([1-9]\d*))",key)
        if (not match or int(match[1])>n or int(match[2] or 1)>total//n or
                not isinstance(value,str) or len(value)>220 or any(ord(c)<32 for c in value)):
            raise ValueError(f"无效的标注 {key}")
    if cfg.get("shared") is True:
        # A single visible legend represents the same series in every panel.
        text = {**{f"pp-{j}-legend-{k.rsplit('-',1)[1]}":v for k,v in text.items()
                   if k.startswith("pp-1-legend-") for j in range(2,n+1)}, **text}
    return text


def validate_places(raw):
    if not isinstance(raw, dict) or len(raw)>130:
        raise ValueError("位置参数错误")
    for key, entry in raw.items():
        if not ID.fullmatch(key) or not isinstance(entry, dict) or set(entry)-{"x","y","size"}:
            raise ValueError(f"未知排版对象 {key}")
        for name, v in entry.items():
            if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>600:
                raise ValueError("位移应在 ±600 pt 内")
            if name=="size" and not 3 <= v <= 72:
                raise ValueError("对象字号应在 3 到 72 pt 内")
    return raw


def config(file):
    text = ps.load(file)
    if Path(file).suffix.lower() in {".html", ".htm"}:
        # Read only the embedded, passive state. Never run scripts from the document.
        block = text.partition('<script id="payload" type="application/json">')[2].partition("</script>")[0]
        data = json.loads(block)
        if not isinstance(data,dict) or not isinstance(data.get("style"),dict):
            raise ValueError("没有找到编辑器样式")
        base = data["style"]
        state = data.get("state") or {"values":{}, "placements":base.get("placements",{})}
        if not isinstance(state,dict):
            raise ValueError("页面状态不正确")
        cfg = {**state, "schema":"python-plot-editor/1", "template":data.get("template"),
               "views":{**data.get("baseViews",{}), **state.get("views",{})},
               "binding":data.get("binding"), "format":data.get("format"), "shared":data.get("shared"),
               "snapshot":{k:v for k,v in base.items() if k not in ps.VIEW and k!="placements"}}
    else:
        cfg = json.loads(text)
    if not isinstance(cfg,dict) or cfg.get("schema")!="python-plot-editor/1" or not isinstance(cfg.get("values"),dict):
        raise ValueError("请选择编辑器下载的模板 JSON")
    return cfg


def base_for(template, file):
    if template or not file:
        return ps.get_style(template)
    cfg = config(file)
    name = cfg.get("template")
    if not isinstance(name, str):
        raise ValueError("编辑器模板缺少底版名")
    if "snapshot" not in cfg:
        return ps.get_style(name)
    base = ps.get_style("paper")[1]
    snap = cfg["snapshot"]
    if not isinstance(snap,dict) or set(snap) != set(base)-ps.VIEW:
        raise ValueError("模板快照与当前版本不匹配")
    pairs = []
    for k, v in snap.items():
        if isinstance(base[k],list):
            if not isinstance(v,list) or not all(isinstance(t,str) for t in v):
                raise ValueError("模板颜色或符号错误")
            v = ",".join(v)
        elif isinstance(v,bool):
            v = str(v).lower()
        pairs.append(f"{k}={v}")
    return name, ps.change(base,pairs)


def merge(style, file):
    if not file:
        return style
    cfg = config(file)
    values = cfg["values"]
    if set(values)-FIELDS or any(type(v) not in (str,float,int) for v in values.values()):
        raise ValueError("模板包含不可用的属性")
    result = ps.change(style, [f"{k}={v}" for k,v in values.items()])
    if "letters" in cfg:
        result = ps.change(result, [f"letters={cfg['letters']}"])
    places = validate_places(cfg.get("placements", {}))
    scale = cfg.get("scale",100)
    if type(scale) not in (int,float) or not 50 <= scale <= 200:
        raise ValueError("成图比例应为 50 至 200")
    if scale != 100:
        for k in ("width","height","line","edge","frame","marker","label","tick","legend",
                  "tickwidth","ticklength","xpad","ypad","tickpad","outer","cap","error"):
            result[k] *= scale/100
        places = validate_places({k:{field:v*scale/100 for field,v in p.items()} for k,p in places.items()})
    if places or "placements" in result:
        result["placements"] = places
    return result


def identify(ax, j, s):
    for name, obj in (("x",ax.xaxis.label), ("y",ax.yaxis.label), ("title",ax.title),
                      ("legend",ax.get_legend())):
        if obj is None:
            continue
        gid = f"pp-{j+1}-{name}"
        obj.set_gid(gid)
        if name=="legend":
            for i, text in enumerate(obj.get_texts(), 1):
                text.set_gid(f"entry-{j+1}-{i}")
        opts = s.get("placements",{}).get(gid,{})
        if "size" in opts:
            if name=="legend":
                for t in obj.get_texts():
                    t.set_fontsize(opts["size"])
            else:
                obj.set_fontsize(opts["size"])
    for side, spine in ax.spines.items():
        spine.set_gid(f"frame-{j+1}-{side}")
    for line in ax.lines:
        if line.get_linestyle() not in ("None","none","") or line.get_marker() in s["markers"]:
            line.set_gid(f"curve-{j+1}-{list(ax.lines).index(line)}")
    for i,patch in enumerate(ax.patches):
        patch.set_gid(f"data-bar-{j+1}-{i}")
    for i,container in enumerate(ax.containers):
        if isinstance(container, ErrorbarContainer):
            for k,artist in enumerate(container.get_children()):
                artist.set_gid(f"data-error-{j+1}-{i}-{k}")


def move(fig, s):
    places = validate_places(s.get("placements", {}))
    if not places:
        return
    fig.canvas.draw()
    for obj in fig.findobj():
        key = obj.get_gid()
        if key not in places:
            continue
        p = places[key]
        x, y = p.get("x",0), -p.get("y",0)
        if key.endswith("-legend"):
            bounds = obj.get_window_extent(fig.canvas.get_renderer())
            ax = obj.axes
            # A new data source may move an automatic legend to the opposite corner.
            # Do not carry a relative nudge across a frame or over the new curves.
            proposed = bounds.translated(x*fig.dpi/72, y*fig.dpi/72)
            if s["loc"]=="auto" and (x or y):
                frame = ax.bbox
                crosses = frame.overlaps(proposed) and not (
                    frame.contains(*proposed.min) and frame.contains(*proposed.max))
                paths = (line.get_transform().transform_path(line.get_path()) for line in ax.lines)
                covers = any(p.intersects_bbox(proposed, filled=False)
                             or proposed.count_contains(p.vertices) for p in paths)
                if crosses or covers or any(rect.get_window_extent().overlaps(proposed) for rect in ax.patches):
                    warnings.warn(f"{key} 位移会遮挡图框或数据，本次保留自动位置。固定手动位置可显式指定 loc")
                    places[key] = {k:v for k,v in p.items() if k=="size"}
                    continue
            corner = ax.transAxes.inverted().transform(
                (bounds.x0 + x*fig.dpi/72, bounds.y1 + y*fig.dpi/72))
            obj.borderaxespad = 0
            obj.set_loc("upper left")
            obj.set_bbox_to_anchor(corner)
        else:
            if key.endswith("-letter") and "size" in p:
                obj.set_fontsize(p["size"])
            obj.set_transform(offset_copy(obj.get_transform(), fig, x=x, y=y, units="points"))


def bundle(out, s, name, template, spec, layout, token, panels):
    source = (out/"figure.svg").read_text(encoding="utf8")
    payload = {"name":name, "template":template, "svg":source[source.index("<svg "):],
               "panels":panels, "baseViews":spec.get("views",{}),
               "style":s, "state":None, "binding":token, "shared":layout["shared_legend"],
               "format":{"kind":spec["kind"], "columns":layout["cols"],
                         "count":len(spec["y"]) if spec.get("panels") else 1}}
    editor = ps.ASSETS / "editor"
    html = (editor/"index.html").read_text(encoding="utf8")
    html = html.replace("/*STYLE*/", (editor/"editor.css").read_text(encoding="utf8"))
    html = html.replace("/*AXES*/", (editor/"axes.js").read_text(encoding="utf8"))
    html = html.replace("/*EDITOR*/", (editor/"editor.js").read_text(encoding="utf8"))
    html = html.replace("__PAYLOAD__", json.dumps(payload,ensure_ascii=False,allow_nan=False).replace("<",r"\u003c"))
    dest = out/"edit.html"
    dest.write_text(html,encoding="utf8")
    return dest
