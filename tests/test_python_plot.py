"""Exercise the actual CLI with isolated style history and synthetic tables."""
from pathlib import Path
import json
import shutil
import xml.etree.ElementTree as ET

from openpyxl import Workbook
import numpy as np
from PIL import Image
import pytest

import python_plot as cli
from research_plot import plot_styles as ps
from research_plot.table_data import series_from


@pytest.fixture(autouse=True)
def library(tmp_path, monkeypatch):
    lib = tmp_path / "templates"
    lib.mkdir()
    shutil.copyfile(ps.LIBRARY / "presets.json", lib/"presets.json")
    monkeypatch.setattr(ps, "LIBRARY", lib)
    monkeypatch.setattr(ps, "USER_STYLES", lib / "user")
    monkeypatch.setattr(cli, "OUTPUTS", tmp_path/"runs")


def data(tmp_path, text, filename="sample.csv"):
    path = tmp_path / filename
    path.write_text(text, encoding="utf-8")
    return str(path)


def run(*args):
    return Path(cli.main(list(args))["run"])


def test_figure_4_and_persistence(tmp_path):
    src = data(tmp_path, "T,A,B\n2,3,6\n1,4,5\n3,5,3\n")
    args = ["draw", src, "--x","@A", "--y","A","B", "--ylabel","Response"]
    first = run(*args, "--set","xlim=0,4","line=1.23","tick=8.6")
    obj = cli.manifest(first)
    assert obj["template"]=="origin-4" and obj["style"]["frame"]==.65
    assert obj["style"]["width"]/obj["style"]["height"] == pytest.approx(1.25)
    assert obj["style"]["markers"][:5]==["s","o","^","v","D"]
    assert (first/"figure.pdf").read_bytes().startswith(b"%PDF")
    svg = ET.parse(first/"figure.svg")
    assert any("stroke-width: 1.23" in node.get("style","") for node in svg.iter())
    rect = svg.find(".//{*}clipPath/{*}rect")
    assert float(rect.get("width")) == pytest.approx(54*72/25.4, abs=.001)
    with Image.open(first/"figure.png") as pic:
        assert pic.info["dpi"][0] == pytest.approx(600, abs=.1)
    second = run("redraw",str(first),"--set","frame=0.84")
    assert first!=second
    assert cli.manifest(first)==obj
    assert cli.manifest(second)["style"]["line"]==1.23
    assert ps.get_style()[1]["line"]!=1.23
    cli.main(["style","自用","--from-run",str(second),"--default"])
    assert ps.get_style()[0]=="自用"
    with pytest.raises(ValueError,match="默认模板"):
        cli.main(["style","自用","--set","line=2"])
    again = run(*args)
    assert cli.manifest(again)["style"]["frame"]==.84
    assert cli.manifest(again)["style"]["xlim"] is None
    cli.main(["style","保存范围","--from-run",str(second),"--with-view"])
    assert ps.get_style("保存范围")[1]["xlim"]==[0,4]
    cli.main(["style","origin-4","--default"])
    assert ps.get_style()[0]=="origin-4"
    assert len(list((ps.LIBRARY/"user").glob("*.json")))==3
    assert Path(src).read_text(encoding="utf8").startswith("T,A,B")
    Path(src).write_text("T,A,B\n2,9,6\n",encoding="utf8")
    with pytest.raises(ValueError,match="变化"):
        run("redraw",str(second))


def test_workbook_and_chinese(tmp_path):
    file = tmp_path/"工作簿.xlsx"
    book = Workbook()
    sh = book.create_sheet("数据")
    for row in [["注释"],["T","甲","SD"],[200,5,1],[300,6,2],[400,9,1]]:
        sh.append(row)
    book.save(file)
    original = cli.sha256_file(file)
    assert cli.main(["inspect",str(file)])["sheets"]==["Sheet","数据"]
    with pytest.raises(ValueError,match="工作表"):
        run("draw",str(file))
    out = run("draw",str(file),"--sheet","数据","--header","2","--x","@A","--y","@B",
              "--xlabel","温度 (K)","--ylabel","响应 (μV)","--yerr","SD","--kind","scatter")
    obj = cli.manifest(out)
    assert obj["series"][0][0]["points"]==3 and obj["table"]["indices"]["yerr"]==[3]
    from matplotlib import font_manager
    if any(f.name in {"Microsoft YaHei", "SimHei", "Noto Sans CJK SC"}
           for f in font_manager.fontManager.ttflist):
        assert not any("Glyph" in w for w in obj["notes"])
    assert "温度 (K)" in ps.load(out / "figure.svg")
    assert cli.sha256_file(file)==original


def test_duplicate_header_no_sort_no_fill(tmp_path):
    p = Path(data(tmp_path, "T,A,A\n3,10,20\n\n1,20,40\n1,42,53\n"))
    with pytest.raises(ValueError,match="重名"):
        series_from(p, {"read":{"header":1}, "x":"T", "y":["A"]})
    series, _ = series_from(p, {"read":{"header":1}, "x":"T", "y":["@C"]})
    np.testing.assert_equal(series[0][1], [3,np.nan,1,1])
    np.testing.assert_equal(series[0][2], [20,np.nan,40,53])


def test_panels_and_bar(tmp_path):
    p = data(tmp_path, "x\tg\ty\tz\n1\t甲\t4\t2\n2\t甲\t5\t4\n1\t乙\t6\t6\n2\t乙\t7\t3\n", "表.tsv")
    out = run("draw",p,"--x","x","--group","g","--y","y","z","--panels","2","--style","origin-2")
    obj = cli.manifest(out)
    assert obj["layout"]["cols"]==2 and obj["layout"]["rows"]==1
    assert [[q["points"] for q in p] for p in obj["series"]]==[[2,2],[2,2]]
    svg = (out/"figure.svg").read_text(encoding="utf8")
    legends = [node for node in ET.fromstring(svg).iter() if node.get("id","").endswith("-legend")]
    assert len(legends)==1 and legends[0].get("id")=="pp-1-legend"
    assert all(group in "".join(legends[0].itertext()) for group in ("甲","乙"))
    p = data(tmp_path,"name,y,z\nα,1,3\nβ,2,4\n")
    obj = cli.manifest(run("draw",p,"--kind","bar","--x","name","--y","y","z","--style","origin-3"))
    assert obj["table"]["categories"]==["α","β"]


def test_text_input_and_limits(tmp_path):
    p = data(tmp_path, "3 2\n2 0\n1 3\n","无表头.dat")
    with pytest.raises(ValueError,match="表头"):
        run("draw",p)
    with pytest.raises(ValueError,match="对数"):
        run("draw",p,"--header","0","--set","yscale=log")
    assert cli.manifest(run("draw",p,"--header","0","--set","xlim=2,1"))["series"][0][0]["outside"]==1


def test_redraw_group_never_inherits_stale_labels(tmp_path):
    src = data(tmp_path,"T,Sample,Site,Y\n1,A,L,2\n2,A,L,3\n1,B,R,4\n2,B,R,5\n")
    first = run("draw",src,"--group","Sample","--x","T","--y","Y","--labels","A1","B1")
    second = run("redraw",str(first),"--group","Site")
    assert [c["label"] for c in cli.manifest(second)["series"][0]]==["L","R"]


def test_figure_handles_and_isolated_points(tmp_path):
    src = data(tmp_path, "T,_control,Y,Y\n1,2,3,4\n2,4,5,3\n3,5,,5\n4,6,5,7\n")
    out = run("draw",src,"--x","T","--y","_control","@C","@D")
    svg = (out/"figure.svg").read_text(encoding="utf8")
    assert all(key in svg for key in ("_control","Y (@C)","Y (@D)"))
    with pytest.raises(ValueError,match="孤立点"):
        run("draw",src,"--x","T","--y","@C","--kind","line")
    with pytest.raises(ValueError,match="多列"):
        run("draw",src)


@pytest.mark.parametrize("arg", ["tick=nan","colors=xxxx","xlim=1,1","linewidth=3","minor=35","ylabel=-1","markers=none"])
def test_invalid_style_does_not_change_default(arg):
    with pytest.raises(ValueError):
        cli.main(["style","X","--default","--set",arg])
    assert ps.get_style()[0]=="origin-4"


def test_offline_editor_and_style_import(tmp_path):
    src = data(tmp_path, "T,Y\n1,5\n2,6\n3,7\n")
    run1 = run("draw",src,"--style","talk","--title","</script><script>bad()</script>",
               "--set","xlim=1,5","width=110")
    html = (run1/"edit.html").read_text(encoding="utf8")
    assert "bad()</script>" not in html
    payload = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
    assert "pp-1-x" in payload["svg"] and "curve-1-0" in payload["svg"]
    cfg = {"schema":"python-plot-editor/1","template":"talk","values":{"line":1.2},
           "placements":{"pp-1-x":{"size":11,"x":2,"y":4}}, "scale":125,
           "snapshot":{k:v for k,v in payload["style"].items() if k not in ps.VIEW}}
    edit = data(tmp_path, json.dumps(cfg), "adjust.json")
    run2 = run("draw",src,"--edits",edit)
    result = cli.manifest(run2)
    assert result["template"]=="talk" and result["style"]["width"]==137.5
    assert result["style"]["line"]==1.5 and result["style"]["xlim"] is None
    assert result["style"]["placements"]["pp-1-x"]=={"size":13.75,"x":2.5,"y":5}
    assert result["sha256"]==cli.manifest(run1)["sha256"]
    cli.main(["style","edited","--edits",edit,"--default"])
    assert ps.get_style()[1]==result["style"]
    cfg["values"]["source"]="another.csv"
    bad=data(tmp_path,json.dumps(cfg),"invalid.json")
    with pytest.raises(ValueError):
        run("draw",src,"--edits",bad)


def test_legend_offset_on_different_curves(tmp_path):
    src = data(tmp_path,"T,Alpha,Beta\n1,20,21\n2,10,11\n3,5,6\n")
    cfg = {"schema":"python-plot-editor/1", "template":"origin-4","values":{},
           "placements":{"pp-1-legend":{"x":15,"y":2}}}
    edit = data(tmp_path,json.dumps(cfg),"style.json")
    out = run("draw",src,"--x","T","--y","Alpha","Beta","--edits",edit)
    obj = cli.manifest(out)
    assert any("自动位置" in note for note in obj["notes"])
    assert not obj["style"]["placements"]["pp-1-legend"]
    assert json.loads(ps.load(edit))==cfg


@pytest.mark.parametrize("name,count,cols,kind", [
    ("single",1,1,"both"), ("spectrum",1,1,"line"), ("scatter",1,1,"scatter"),
    ("duo",2,2,"both"), ("stack",2,1,"both"), ("trio",3,3,"both"),
    ("quad",4,2,"both"), ("six",6,3,"both")])
def test_standard_figures(tmp_path,name,count,cols,kind):
    src = data(tmp_path,"T,A,B,C,D,E,F\n1,1,3,5,8,7,5\n2,2,4,6,7,9,8\n")
    templates = {entry["name"]:entry for entry in cli.main(["templates"])}
    template = templates[name]
    cfg = json.loads(ps.load(template["file"]))
    assert not {"text","source","binding"} & set(cfg)
    assert not ps.VIEW & set(cfg["snapshot"])
    out = run("draw",src,"--x","T","--y",*list("ABCDEF"[:count]),
              "--template",name if cols!=1 else template["file"],"--set","dpi=90")
    obj = cli.manifest(out)
    assert (len(obj["series"]),obj["layout"]["cols"],obj["spec"]["kind"])==(count,cols,kind)
    svg = ET.parse(out/"figure.svg")
    for i in range(1,count+1):
        for key in ["x","y"]:
            assert svg.find(f".//*[@id='pp-{i}-{key}']") is not None
        label = svg.find(f".//*[@id='pp-{i}-letter']")
        if count==1:
            assert label is None
        else:
            assert "".join(label.itertext()).strip()==f"({chr(96+i)})"
    if count>1:
        with pytest.raises(ValueError,match="纵坐标列"):
            run("draw",src,"--x","T","--y","A","--template",name)


def test_editor_roundtrip_and_data_binding(tmp_path):
    src = data(tmp_path,"T,Sample,A,B\n1,L,1,2\n2,L,3,5\n1,R,2,4\n2,R,4,6\n")
    args = ["--x","T","--group","Sample","--y","A","B"]
    original = run("draw",src,*args,"--template","duo","--set","dpi=96","xlim=0,3")
    html = ps.load(original/"edit.html")
    raw = html.split('type="application/json">')[1].split("</script>")[0]
    doc = json.loads(raw)
    assert doc["shared"] and "entry-1-2" in doc["svg"]
    doc["state"] = {"values":{},"scale":125,"letters":"wide","text":{
        "pp-1-x":"温度 (K)", "pp-2-y":"第二组", "pp-1-legend-2":"样品 <R> & β"}}
    saved = data(tmp_path,html.replace(raw,json.dumps(doc)),"edited.html")
    one = run("redraw",str(original),"--edits",saved)
    record = cli.manifest(one)
    assert all(panel[1]["label"]=="样品 <R> & β" for panel in record["series"])
    assert "（b）" in ps.load(one/"figure.svg") and "温度 (K)" in ps.load(one/"figure.svg")
    two = run("redraw",str(one),"--edits",saved,"--xlabel","Temp","--set","loc=outside")
    new = cli.manifest(two)
    assert new["style"]["width"]==record["style"]["width"]==67.5
    assert new["style"]["xlim"]==[0,3]
    assert "pp-1-x" not in new["spec"]["text"]
    assert new["spec"]["text"]["pp-2-y"]=="第二组"
    assert not new["layout"]["shared_legend"]
    assert ps.load(two/"figure.svg").count("样品 &lt;R&gt; &amp; β")==2
    three = run("redraw",str(two),"--ylabel","common","--set","letters=off")
    assert "pp-2-y" not in cli.manifest(three)["spec"]["text"]
    assert "pp-1-letter" not in ps.load(three/"figure.svg")
    assert cli.manifest(three)["series"][1][1]["label"]=="样品 <R> & β"
    with pytest.raises(ValueError,match="不匹配"):
        run("redraw",str(one),"--edits",saved,"--y","B","A")
    fresh = run("draw",src,*args,"--edits",saved)
    assert "text" not in cli.manifest(fresh)["spec"]
    assert cli.manifest(fresh)["series"][0][1]["label"]=="R"


def test_axis_editor_roundtrip(tmp_path):
    from research_plot.axis_views import positions
    src = data(tmp_path,"T,A,B\n1,0,2\n2,1.5,3\n3,3,10\n4,6,100\n")
    args = ["--x","T","--y","A","B"]
    first = run("draw",src,*args,"--template","duo","--set","dpi=96",
                "--axis","1.y","0","9","step=1.5","--axis","2.y","100","1","scale=log",
                "--axis","x","1","4","ticks=1,1.5,3,4")
    orig = cli.manifest(first)
    html = ps.load(first/"edit.html")
    raw = html.split('type="application/json">')[1].split("</script>")[0]
    doc = json.loads(raw)
    assert doc["panels"][0]["curves"][0]["rows"][1]==[2,1.5,None]
    views = orig["spec"]["views"]
    one,two = views["1.y"],views["2.y"]
    assert positions(one)[0]==[0,1.5,3,4.5,6,7.5,9]
    assert positions(two)[0]==[1,10,100]
    assert positions(views["2.x"])[0]==[1,1.5,3,4]
    assert "7.5" in ps.load(first/"figure.svg")
    assert two["limits"]==[100,1]
    update = {**one,"limits":[1,5],"anchor":.25,"minor":2,"grid":True,"decimals":2}
    doc["state"] = {"values":{},"views":{"1.y":update}}
    edit=data(tmp_path,html.replace(raw,json.dumps(doc)),"saved.html")
    out=run("redraw",str(first),"--edits",edit)
    rec=cli.manifest(out)
    assert rec["series"][0][0]["outside"]==2 and rec["series"][1][0]["outside"]==0
    assert rec["spec"]["views"]["2.y"]==two
    assert "1.75" in ps.load(out/"figure.svg")
    assert rec["sha256"]==orig["sha256"]
    auto=cli.manifest(run("redraw",str(out),"--set","ylim=auto","grid=false","minor=0"))
    assert auto["spec"]["views"]["2.y"]["scale"]=="log"
    assert not auto["spec"]["views"]["1.y"]["grid"] and auto["spec"]["views"]["1.y"]["minor"]==0
    assert "views" not in cli.manifest(run("draw",src,*args,"--edits",edit))["spec"]
    with pytest.raises(ValueError,match="不匹配"):
        run("redraw",str(first),"--edits",edit,"--y","B","A")
    with pytest.raises(ValueError,match="逐图坐标"):
        cli.main(["style","demo","--with-view","--from-run",str(out)])
    j = json.loads(ps.load(ps.ASSETS/"templates"/"duo.json"))
    j["views"] = {"1.y":update}
    template=data(tmp_path,json.dumps(j),"custom.json")
    saved=cli.manifest(run("draw",src,*args,"--template",template,"--set","dpi=96"))
    assert saved["spec"]["views"]==j["views"]


def test_axis_plan_precision_and_guardrails():
    from research_plot.axis_views import positions
    cfg=dict(limits=[-.1,.5],mode="step",scale="linear",anchor=.3,step=.1,minor=1,
             visible=True,grid=False,decimals=None,ticks=[])
    major,minor,labels=positions(cfg)
    assert major[1]==0 and labels[1]=="0" and len(minor)==6
    assert positions({**cfg,"limits":[1,2],"ticks":[1.25,1.75],"mode":"list","decimals":1})[2]==["1.3","1.8"]
    for invalid in [dict(limits=[1,1]),dict(limits=[1,1.0000000000000002]),dict(scale="log"),
                    dict(step=.0001),dict(mode="list",ticks=[.2,.2]),dict(mode="list",ticks=[1]),
                    dict(step=float("inf")),dict(minor=10),dict(decimals=0)]:
        with pytest.raises(ValueError):
            positions({**cfg,**invalid})


def test_axes_no_silent_loss_of_points_or_error_bars(tmp_path):
    src=data(tmp_path,"T,Y,E\n1,0.5,0.7\n2,3,1\n3,,\n4,4,1\n")
    args=["draw",src,"--x","T","--y","Y","--yerr","E","--set","dpi=96"]
    with pytest.raises(ValueError,match="跨零"):
        run(*args,"--axis","y","0.1","10","scale=log")
    with pytest.raises(ValueError,match="类别"):
        run(*args,"--kind","bar","--axis","x","1","4")
    out=run(*args,"--axis","y","0","4.5","step=1.5")
    doc=json.loads(ps.load(out/"edit.html").split('type="application/json">')[1].split("</script>")[0])
    assert doc["panels"][0]["curves"][0]["rows"]==[[1,.5,.7],[2,3,1],None,[4,4,1]]
    assert "data-error-1-" in doc["svg"]

def test_new_style_creates_nested_user_directory(tmp_path, monkeypatch):
    target = tmp_path / "clean" / "plot_styles" / "user"
    monkeypatch.setattr(ps, "USER_STYLES", target)
    cli.main(["style", "custom"])
    assert json.loads(ps.load(target / "000001.json"))["name"] == "custom"
