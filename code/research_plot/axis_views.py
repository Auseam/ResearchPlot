"""Per-panel numeric axes shared by the CLI, saved offline edits and templates."""
from __future__ import annotations

import math
import re
from decimal import Decimal, ROUND_HALF_UP, localcontext

from matplotlib import ticker


def number(v):
    return type(v) in (float, int) and abs(v) <= 1e150 and math.isfinite(v)


def numeric_list(values):
    return isinstance(values, list) and all(number(v) for v in values)


def check(cfg):
    if not isinstance(cfg, dict) or set(cfg) != {
        "limits","scale","mode","step","anchor","ticks","minor","decimals","visible","grid"
    }:
        raise ValueError("坐标轴配置不完整")
    lim = cfg["limits"]
    if not numeric_list(lim) or len(lim)!=2 or lim[0]==lim[1]:
        raise ValueError("坐标起点和终点必须是不同的有限数")
    if abs(lim[1]-lim[0])<=1e-15*max(map(abs,lim)) or abs(lim[1]-lim[0])<1e-150:
        raise ValueError("显示范围过窄，请拉开起点和终点")
    log = cfg["scale"]=="log"
    if cfg["scale"] not in ("linear","log") or (log and min(lim)<1e-150):
        raise ValueError("对数轴的两端都必须为正数（不小于 1e-150）")
    if (cfg["mode"] not in ("auto","step","list") or
            type(cfg["minor"]) is not int or not 0<=cfg["minor"]<=9 or
            (cfg["decimals"] is not None and
             (type(cfg["decimals"]) is not int or not 0<=cfg["decimals"]<=10)) or
            not all(isinstance(cfg[k],bool) for k in ("visible","grid"))):
        raise ValueError("请核对刻度模式、小数位和次刻度数")
    if not number(cfg["anchor"]) or not number(cfg["step"]) or cfg["step"]<=0:
        raise ValueError("刻度步长必须为正，基准位置必须是有限数")
    if log and cfg["mode"]=="step" and (cfg["step"]%1 or not 1<=cfg["step"]<=300):
        raise ValueError("对数步长按整数量级设置")
    values = cfg["ticks"]
    if not numeric_list(values) or len(values)>100 or (cfg["mode"]=="list" and (
            not values or len(set(values))!=len(values) or min(values)<min(lim) or max(values)>max(lim))):
        raise ValueError("请指定范围内不重复的刻度位置，最多 100 个")
    return cfg


def positions(cfg):
    """Major and minor tick locations in data coordinates, regardless of direction."""
    check(cfg)
    lo, hi = sorted(cfg["limits"])
    log = cfg["scale"]=="log"
    mode, minor = cfg["mode"], cfg["minor"]
    if log and math.log10(hi)==math.log10(lo):
        raise ValueError("对数范围过窄")
    if mode=="list":
        major = sorted(cfg["ticks"])
    elif log and (mode=="step" or math.log10(hi/lo)>=1.5):
        start, stop = math.log10(lo), math.log10(hi)
        stride = int(cfg["step"]) if mode=="step" else max(1, math.ceil((stop-start)/6))
        major = [10.**i for i in range(math.ceil(start-1e-12),math.floor(stop+1e-12)+1,stride)]
    else:
        if mode=="step":
            step, anchor = cfg["step"], cfg["anchor"]
        else:
            span = (hi-lo)/5
            if span<1e-150:
                raise ValueError("范围过窄")
            unit = 10.**math.floor(math.log10(span))
            step = next(t*unit for t in (1,1.5,2,2.5,3,4,5,6,8,10) if t*unit>=span*(1-1e-12))
            anchor = 0
        first, last = (lo-anchor)/step, (hi-anchor)/step
        if not max(abs(first),abs(last))<1e14 or last-first>100:
            raise ValueError("刻度过密或基准过远，请增大步长或调整基准")
        major = []
        for i in range(math.ceil(first-1e-10),math.floor(last+1e-10)+1):
            value = anchor+i*step
            major.append(0 if abs(value)<=abs(anchor)*math.ulp(1.)*2 else float(f"{value:.15g}"))
    if not major or len(major)>100 or len(set(major))!=len(major) or (log and min(major)<=0):
        raise ValueError("范围内需有 1 到 100 个不同的主刻度")
    small = []
    if minor:
        if log:
            if math.log10(hi/lo)<=12:
                small = [i*10.**e for e in range(math.floor(math.log10(lo)),math.floor(math.log10(hi))+1)
                         for i in range(2,10) if lo<=i*10.**e<=hi and
                         not any(math.isclose(i*10.**e,v,rel_tol=1e-10) for v in major)]
        else:
            points = major if mode=="list" else [major[0]-step,*major,major[-1]+step]
            small = [a+(b-a)*i/(minor+1) for a,b in zip(points,points[1:]) for i in range(1,minor+1)
                     if lo<=a+(b-a)*i/(minor+1)<=hi]
    dec = cfg["decimals"]
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        labels = [(format(v,".12g") if dec is None else format(Decimal(float(v)),f".{dec}f")).replace("-","−")
                  for v in major]
    if len(set(labels))<len(major):
        raise ValueError("刻度文字重复，请增加小数位或改为自动")
    return major, small, labels


def apply(ax, key, cfg, style):
    major, minor, labels = positions(cfg)
    axis = getattr(ax,key+"axis")
    getattr(ax,"set_"+key+"scale")(cfg["scale"])
    getattr(ax,"set_"+key+"lim")(*cfg["limits"])
    axis.set_major_locator(ticker.FixedLocator(major))
    axis.set_major_formatter(ticker.FixedFormatter(labels))
    axis.set_minor_locator(ticker.FixedLocator(minor))
    axis.set_minor_formatter(ticker.NullFormatter())
    axis.get_offset_text().set_visible(False)
    show = cfg["visible"]
    both = show and style["box"]=="full" and style["ticks"]=="all"
    opts = (dict(bottom=show, labelbottom=show, top=both) if key=="x" else
            dict(left=show,labelleft=show,right=both))
    ax.tick_params(axis=key,which="both",**opts)
    ax.set_axisbelow(True)
    if cfg["grid"]:
        ax.grid(True,axis=key,color="#DDDDDD",linewidth=.4)
    else:
        ax.grid(False,axis=key)


def initial(ax, key, s):
    step = s[key+"step"]
    return dict(limits=list(map(float,getattr(ax,"get_"+key+"lim")())),
                scale=s[key+"scale"], mode="step" if step else "auto", step=step or 1,
                anchor=0, ticks=[], minor=min(9,max(0,s["minor"]-1)),
                decimals=None, visible=key=="x" or s["ticks"]!="bottom", grid=s["grid"])


def plotting_data(curves, style, kind):
    """Only the bound series. A null preserves a gap without serializing NaN."""
    import numpy as np
    from matplotlib.colors import to_hex
    from matplotlib.markers import MarkerStyle

    def marker_path(symbol):
        marker = MarkerStyle(symbol)
        path = marker.get_path().transformed(marker.get_transform())
        parts = []
        for points, op in path.iter_segments(simplify=False, curves=True):
            cmd = {1:"M",2:"L",3:"Q",4:"C",79:"Z"}[op]
            coords = (v if i%2==0 else -v for i,v in enumerate(points))
            parts.append(cmd+(" ".join(f"{v:.8g}" for v in coords) if op!=79 else ""))
        return " ".join(parts)

    data = []
    for i, (_,x,y,err) in enumerate(curves):
        def pick(k, fallback=None):
            seq = style[k] or style[fallback]
            return seq[i%len(seq)]
        rows = [None if not valid else [float(x[j]),float(y[j]),float(err[j]) if err is not None else None]
                for j, valid in enumerate(np.isfinite(x)&np.isfinite(y))]
        symbol = pick("markers")
        dash = style["dash"]
        if kind=="line":
            cycle = [dash]+[d for d in ("solid","dashed","dashdot","dotted") if d!=dash]
            dash = cycle[(i//len(style["lines"] or style["colors"]))%len(cycle)]
        data.append(dict(rows=rows, color=to_hex(pick("lines","colors")), dash=dash,
                         face=to_hex(pick("colors")) if style["fill"]=="solid" or kind=="bar" else style["fill"],
                         edge=to_hex(pick("edges","colors")),
                         marker=marker_path(symbol) if kind in ("both","scatter") else "",
                         factor={"s":.86,"^":1.16,"v":1.16,"<":1.16,">":1.16,"D":.8}.get(symbol,1)))
    return data


def command_views(args, views, n, style):
    for values in args or []:
        selector = re.fullmatch(r"(?:(\d+)\.)?([xy])",values[0])
        if not selector or len(values)<3 or (selector[1] and not 1<=int(selector[1])<=n):
            raise ValueError("用 --axis 2.y 0 9 step=1.5 指定第二幅纵轴，也可用 x 或 y 指定全部")
        k = selector[2]
        options = {}
        for pair in values[3:]:
            name,eq,value = pair.partition("=")
            if not eq or name not in {"scale","step","ticks","anchor","minor","decimals","grid","visible"}:
                raise ValueError(f"无效的坐标轴选项 {pair}")
            options[name] = value
        if "ticks" in options and "step" in options:
            raise ValueError("固定间隔与指定位置只能选一个")
        if any(options.get(field,"true") not in ("true","false") for field in ("grid","visible")):
            raise ValueError("grid、visible 需填写 true 或 false")
        if "anchor" in options and ("step" not in options or options.get("scale")=="log"):
            raise ValueError("基准位置需要线性轴和固定间隔")
        config = dict(limits=[float(v) for v in values[1:3]],
                      scale=options.get("scale","linear"), anchor=float(options.get("anchor",0)),
                      step=float(options.get("step",1)),ticks=[float(v) for v in options["ticks"].split(",")] if "ticks" in options else [],
                      mode="step" if "step" in options else "list" if "ticks" in options else "auto",
                      minor=int(options.get("minor",min(9,max(0,style["minor"]-1)))),
                      decimals=int(options["decimals"]) if "decimals" in options else None,
                      grid=options.get("grid",str(style["grid"]).lower())=="true",
                      visible=options.get("visible","true")=="true")
        positions(config)
        for i in ([int(selector[1])] if selector[1] else range(1,n+1)):
            views[f"{i}.{k}"] = config.copy()


def auto_limits(series, key, view, style, bar):
    import numpy as np
    low, high = (0,0) if bar else (math.inf,-math.inf)
    for _,x,y,err in series:
        valid = np.isfinite(x)&np.isfinite(y)
        v = x[valid] if key=="x" else y[valid]
        e = err[valid] if key=="y" and err is not None else 0
        low,high = min(low,float(np.min(v-e))),max(high,float(np.max(v+e)))
    log = view["scale"]=="log"
    if log:
        if low<=0:
            raise ValueError("非正值或误差棒跨零，不能取对数")
        low,high=math.log10(low),math.log10(high)
    pad = ((.5 if log else abs(low)*.1 or 1) if low==high else (high-low)*style["margin"])
    return [10**(low-pad),10**(high+pad)] if log else [low-pad,high+pad]


def merge(spec, cfg, token, n, saved, args, series, style):
    current = spec.pop("views", {}) if saved and saved.get("binding")==token else {}
    if not isinstance(current,dict):
        raise ValueError("原图坐标轴配置错误")
    incoming = cfg.get("views",{})
    if not isinstance(incoming,dict):
        raise ValueError("无效的坐标轴配置")
    if "binding" in cfg:
        if not saved:
            incoming = {}  # A saved HTML is specific to its data, unlike an opt-in template.
        elif incoming and token!=cfg.get("binding"):
            raise ValueError("编辑副本与数据不匹配，无法应用坐标范围")
    views = {**current, **incoming}
    for name,view in list(views.items()):
        m = re.fullmatch(r"([1-9]\d?)\.([xy])",name)
        if not m or int(m[1])>n:
            raise ValueError("未知子图坐标轴")
        positions(view)
        k = m[2]
        auto = False
        for change in args.changes or []:
            field, _, value = change.partition("=")
            if field=="grid":
                view["grid"]=style["grid"]
            if field=="minor":
                view["minor"]=min(9,max(0,style["minor"]-1))
            if field not in (k+"lim",k+"scale",k+"step"):
                continue
            if field==k+"lim" and value=="auto":
                auto = True
                continue
            if field==k+"lim":
                auto = False
                view["limits"] = [float(t) for t in value.split(",")]
            elif field==k+"scale":
                if value!=view["scale"]:
                    view.update(scale=value,mode="auto",ticks=[],step=1,anchor=0)
            else:
                view.update(mode="auto" if value=="auto" else "step",step=1 if value=="auto" else float(value))
        if auto:
            view["limits"]=auto_limits(series[int(m[1])-1::n],k,view,style,spec["kind"]=="bar")
        positions(view)
    command_views(args.axis,views,n,style)
    spec.pop("views",None)
    if views:
        spec["views"] = views
