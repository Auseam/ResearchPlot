"""The offline studio ships synthetic examples and keeps private run records separate."""
import json
from pathlib import Path
import re

import pytest

import python_plot as cli
from research_plot import demo_tables, plot_editor, plot_styles, studio


@pytest.fixture(scope="module")
def library(tmp_path_factory):
    place = tmp_path_factory.mktemp("offline")
    personal = place / "personal"
    personal.mkdir()
    (personal / "000001.json").write_text("invalid user preferences", encoding="utf-8")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(cli, "OUTPUTS", place / "exports")
        patch.setattr(plot_styles, "USER_STYLES", personal)
        built = cli.main(["studio"])
        # The library must not consult personal settings or permanently mask them.
        with pytest.raises(json.JSONDecodeError):
            plot_styles.catalog()
    return Path(built["index"]).parent


def test_portable_files(library):
    index = (library / "index.html").read_text(encoding="utf-8")
    assert set(studio.LAYOUTS) == set(demo_tables.OPTIONS)
    assert len(list(library.rglob("*.html"))) == 10
    assert not list(library.rglob("plot.json"))
    for link in re.findall(r'(?:href|src)="([^"]+)"', index):
        target = (library / link).resolve()
        assert target.is_relative_to(library.resolve()) and target.is_file()
    assert index.count("<article>") == 8
    assert index.count('href="edit/') == 9


@pytest.mark.parametrize("name", [*studio.LAYOUTS, "axes"])
def test_offline_examples(library, name):
    raw = (library / "edit" / f"{name}.html").read_text(encoding="utf-8")
    assert str(library.parent) not in raw and library.parent.name not in raw
    block = raw.partition('<script id="payload" type="application/json">')[2].partition("</script>")[0]
    page = json.loads(block)
    assert "<metadata>" not in page["svg"]
    if name == "axes":
        assert page["baseViews"]["1.y"]["step"] == 1.5
        assert page["baseViews"]["2.y"]["scale"] == "log"
    else:
        csv = (library / "data" / f"{name}.csv").read_text(encoding="utf-8")
        assert csv == demo_tables.csv_text(name)
    file = library / "templates" / f"{name}.json"
    cfg = plot_editor.config(file)
    if name == "axes":
        assert cfg.pop("views") == page["baseViews"]
    assert set(cfg) == {"schema", "template", "snapshot", "values", "format"}
    assert plot_editor.format_settings(cfg)["count"] == len(page["panels"])
    _, style = plot_editor.base_for(None, file)
    assert plot_editor.merge(style, file)["colors"] == page["style"]["colors"]


def test_studio_failure_keeps_previous_version_and_style_context(tmp_path, monkeypatch):
    def stop(argv, target):
        raise RuntimeError("simulated error")

    presets = tmp_path / "styles"
    presets.mkdir()
    (presets / "001.json").write_text(
        json.dumps({"name": "custom", "style": {}, "default": True}), encoding="utf-8")
    monkeypatch.setattr(plot_styles, "USER_STYLES", presets)
    output = tmp_path / "studio"
    first = output / "v001_20000101-000000"
    first.mkdir(parents=True)
    with pytest.raises(RuntimeError, match="simulated"):
        studio.build(output, stop)
    assert list(first.iterdir()) == []
    assert plot_styles.get_style()[0] == "custom"
    assert not list(output.rglob("index.html"))
