"""Named, append-only scientific figure styles. Physical units: frame mm, strokes/text pt."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import json
import math
import re
from pathlib import Path

from matplotlib.colors import is_color_like
from matplotlib.font_manager import findfont, FontProperties
from matplotlib.legend import Legend
from matplotlib.markers import MarkerStyle

ROOT = Path.cwd()
ASSETS = Path(__file__).resolve().parent / "assets"
LIBRARY = ASSETS / "plot_styles"
USER_STYLES = ROOT / "plot_styles" / "user"
VIEW = {"xlim", "ylim", "xstep", "ystep", "xscale", "yscale"}
CHOICES = {"direction": ["in", "out", "inout"], "box": ["full", "left-bottom"],
           "ticks": ["primary", "all", "bottom"], "fill": ["white", "solid", "none"],
           "loc": ["auto", "off", "outside", *Legend.codes],
           "letters": ["plain", "paren", "wide", "upper", "off"], "legendkey": ["full", "symbol"],
           "dash": ["solid", "dashed", "dotted", "dashdot"],
           "xscale": ["linear", "log"], "yscale": ["linear", "log"]}


def load(path):
    return Path(path).read_text(encoding="utf-8-sig")


_bundled_only = ContextVar("bundled_only", default=False)


@contextmanager
def bundled_only():
    """Keep synthetic demos independent of personal style files and defaults."""
    token = _bundled_only.set(True)
    try:
        yield
    finally:
        _bundled_only.reset(token)


def catalog():
    presets = json.loads(load(LIBRARY / "presets.json"))
    styles = {}
    for name, settings in presets.items():
        base = settings.get("base", "paper")
        merged = {**styles.get(base, {}), **settings}
        merged.pop("base", None)
        styles[name] = merged
    default = "origin-4"
    if _bundled_only.get():
        return styles, default
    for f in sorted(USER_STYLES.glob("*.json")):
        record = json.loads(load(f))
        styles[record["name"]] = {**styles["paper"], **record["style"]}
        if record["default"]:
            default = record["name"]
    return styles, default


def get_style(name=None):
    styles, default = catalog()
    name = name or default
    if name not in styles:
        raise ValueError(f"未知模板 {name}。可用模板 {', '.join(styles)}")
    return name, styles[name].copy()


def change(style, pairs):
    s = style.copy()
    if any(p.startswith("colors=") for p in pairs or []):
        s.update(lines=[], edges=[])
    for pair in pairs or []:
        key, eq, val = pair.partition("=")
        if not eq or key not in s or key == "placements":
            raise ValueError(f"未知参数 {pair}。可用参数 {', '.join(s)}")
        if key in CHOICES or key == "font":
            s[key] = val
        elif key == "grid":
            if val not in ("true", "false"):
                raise ValueError("grid 用 true 或 false")
            s[key] = val == "true"
        elif key in ("markers", "colors", "edges", "lines"):
            s[key] = val.split(",") if val else []
        elif key in ("xlim", "ylim"):
            s[key] = None if val == "auto" else [float(t) for t in val.split(",")]
        elif key in ("dpi", "minor"):
            s[key] = int(val)
        elif key in ("xstep", "ystep") and val == "auto":
            s[key] = None
        else:
            s[key] = float(val)
    for k, allowed in CHOICES.items():
        if s[k] not in allowed:
            raise ValueError(f"{k} 可选 {allowed}")
    for k, val in s.items():
        if type(val) in (int, float):
            if not math.isfinite(val) or val < 0 or (val > 2400 and k not in VIEW):
                raise ValueError(f"{k} 数值超出范围")
            if not val and k not in ("minor", "tickpad", "xpad", "ypad", "margin", "outer",
                                      "hgap", "vgap", "legendgap", "cap", "edge"):
                raise ValueError(f"{k} 需要正数")
    if not 72 <= s["dpi"] <= 1200 or s["minor"] > 20 or s["margin"] > 1:
        raise ValueError("请检查 dpi、minor 或 margin")
    if not 10 <= min(s["width"], s["height"]) or max(s["width"], s["height"]) > 500:
        raise ValueError("图框宽高以 mm 计，支持 10 到 500")
    for axis in "xy":
        lim = s[axis+"lim"]
        if lim is not None and (len(lim) != 2 or not all(map(math.isfinite, lim)) or lim[0] == lim[1]):
            raise ValueError(f"{axis}lim 需要两个不同的有限数")
        if s[axis+"scale"] == "log" and ((lim and min(lim) <= 0) or s[axis+"step"]):
            raise ValueError("对数轴需要正数范围，不能设置线性步长")
    if not s["colors"] or not s["markers"]:
        raise ValueError("至少需要一个颜色和符号")
    if not all(is_color_like(c) for c in s["colors"] + s["edges"] + s["lines"]):
        raise ValueError("请核对颜色")
    for marker in s["markers"]:
        if not len(MarkerStyle(marker).get_path().vertices):
            raise ValueError("符号不能为空，纯线请用 --kind line")
    findfont(FontProperties(family=[s["font"]]), fallback_to_default=False)
    return s


def remember(name, style, default):
    if not re.fullmatch(r"[\w .-]{1,64}", name) or not name.strip():
        raise ValueError("模板名请用汉字、字母、数字、空格、下划线、点或连字符")
    if name in json.loads(load(LIBRARY / "presets.json")):
        if style != get_style(name)[1]:
            raise ValueError("修改内置模板后请用新名字保存，例如 我的论文")
    record = {"name": name, "default": default, "style": change(style, [])}
    dest = USER_STYLES
    dest.mkdir(parents=True, exist_ok=True)
    number = 1 + max((int(p.stem) for p in dest.glob("*.json") if p.stem.isdigit()), default=0)
    target = dest / f"{number:06d}.json"
    with target.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
    return target
