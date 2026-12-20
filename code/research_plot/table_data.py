"""Read explicit table columns without sorting, filling gaps or evaluating formulas."""
from __future__ import annotations

import csv
import math
import re
from contextlib import contextmanager
from itertools import islice
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string, get_column_letter

DELIMITERS = {"comma": ",", "tab": "\t", "semicolon": ";", "space": " "}
MISSING = {"", "na", "n/a", "nan", "--", "null"}


def clean(value):
    return "" if value is None else str(value).strip()


@contextmanager
def table_rows(path: Path, *, sheet=None, header=1, sep=None, encoding="utf-8-sig"):
    if header < 0:
        raise ValueError("--header 取表头所在行，从 1 开始。无表头用 0")
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        if sep:
            raise ValueError("Excel 无需设置分隔符")
        book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            if sheet is None and len(book.worksheets) == 1:
                sheet = book.worksheets[0].title
            if sheet not in [ws.title for ws in book.worksheets]:
                raise ValueError(f"请用 --sheet 选工作表。可用工作表 {book.sheetnames}")
            # Formula strings must not be interpreted as empty or evaluated.
            ws = book[sheet]
            yield ws.iter_rows(min_row=max(1, header), values_only=True), sheet, None
        finally:
            book.close()
    elif path.suffix.lower() in {".csv", ".tsv", ".txt", ".dat"}:
        if sheet is not None:
            raise ValueError("--sheet 仅用于工作簿")
        with path.open(encoding=encoding, newline="") as source:
            for _ in range(max(0, header - 1)):
                next(source, None)
            if not sep:
                pos = source.tell()
                first = source.readline()
                source.seek(pos)
                sep = max(("tab", "comma", "semicolon"), key=lambda k: first.count(DELIMITERS[k]))
                if DELIMITERS[sep] not in first:
                    sep = "space"
            rows = ((line.split() for line in source) if sep == "space" else
                    csv.reader(source, delimiter=DELIMITERS[sep], strict=True))
            yield rows, None, sep
    else:
        raise ValueError("支持 .csv .tsv .txt .dat .xlsx .xlsm")


def read_table(path, *, preview=False, **options):
    header = options.get("header", 1)
    if preview and path.suffix.lower() in {".xlsx", ".xlsm"} and not options.get("sheet"):
        book = load_workbook(path, read_only=True, keep_links=False)
        try:
            if len(book.worksheets) > 1:
                return {"sheets": [ws.title for ws in book.worksheets]}
        finally:
            book.close()
    with table_rows(path, **options) as (rows, sheet, sep):
        first = list(next(rows, []))
        if not first:
            raise ValueError("表头或第一行为空，请检查 --header")
        names = [clean(v) for v in first] if header else [
            get_column_letter(i + 1) for i in range(len(first))]
        data = [] if header else [first]
        for num, row in enumerate(islice(rows, 3) if preview else rows, start=max(header, 1) + 1):
            if not row:
                row = [None] * len(names)
            if len(row) != len(names):
                raise ValueError(f"第 {num} 行列数与首行不符，请核对分隔符和表头")
            data.append(row)
    if preview:
        return {"sheet": sheet, "sep": sep, "columns": {
            "@" + get_column_letter(i+1): name for i, name in enumerate(names)},
            "preview": [[clean(v)[:100] for v in row] for row in data[:3]]}
    if not data:
        raise ValueError("表内无数据")
    if header and all(looks_numeric(v) for v in names):
        raise ValueError("表头像数据。无表头请用 --header 0，数字表头请改用明确的文字表头")
    return names, data, sheet, sep


def looks_numeric(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def resolve(names, key):
    if re.fullmatch(r"@[A-Za-z]{1,3}", key):
        col = column_index_from_string(key[1:]) - 1
        if col < len(names):
            return col
    elif names.count(key) == 1:
        return names.index(key)
    raise ValueError(f"列 {key!r} 不存在或重名，请核对表头或用 @A、@B 等列号")


def number(raw, row, name):
    value = clean(raw)
    if value.lower() in MISSING:
        return math.nan
    try:
        v = float(value.replace("−", "-"))
        if math.isfinite(v):
            return v
    except ValueError:
        pass
    raise ValueError(f"第 {row} 行 {name!r} 无法作为数值读取，请核对单位、公式或非数值内容")


def series_from(path, spec):
    opts = spec["read"]
    names, rows, sheet, sep = read_table(path, **opts)
    opts.update(sheet=sheet, sep=sep)
    x, ys, errors, group = spec.get("x"), spec.get("y"), spec.get("yerr"), spec.get("group")
    if not x and not ys and len(names) == 2:
        x, ys = "@A", ["@B"]
    if not x or not ys:
        raise ValueError("请用 --x 和 --y 指明列，多列数据不自动猜测")
    if errors and len(errors) != len(ys):
        raise ValueError("--yerr 与 --y 逐列对应")
    spec.update(x=x, y=ys, group=group, kind=spec.get("kind") or "both")
    ix = resolve(names, x)
    iy = [resolve(names, key) for key in ys]
    if len(set(iy)) < len(iy):
        raise ValueError("纵坐标列重复")
    ie = [resolve(names, key) for key in errors] if errors else [None] * len(ys)
    ig = resolve(names, group) if group else None
    groups = {}
    for n, row in enumerate(rows, opts["header"] + 1):
        key = clean(row[ig]) if ig is not None else ""
        if ig is not None and not key:
            if any(clean(row[j]) for j in [ix, *iy]):
                raise ValueError(f"第 {n} 行缺少分组值")
            for part in groups.values():
                part.append((n, row))
            continue
        if key.startswith("="):
            raise ValueError(f"第 {n} 行分组包含公式，请使用值表")
        groups.setdefault(key, []).append((n, row))

    def display(j):
        col = "@" + get_column_letter(j + 1)
        if not names[j]:
            return col
        return names[j] if names.count(names[j]) == 1 else f"{names[j]} ({col})"

    series = []
    categories = []
    for key, part in groups.items():
        def values(j):
            return np.array([number(row[j], n, names[j]) for n, row in part], dtype=float)
        if spec["kind"] == "bar":
            labels = [clean(r[ix]) for _, r in part]
            if not all(labels) or len(set(labels)) != len(labels) or any(v.startswith("=") for v in labels):
                raise ValueError("柱状图需要非空、不重复的类别名，不能使用公式")
            if categories and categories != labels:
                raise ValueError("分组柱状图的每组类别和顺序需一致")
            categories = labels
            xs = np.arange(len(labels), dtype=float)
        else:
            xs = values(ix)
        for j, k in zip(iy, ie):
            y = values(j)
            valid = np.isfinite(xs) & np.isfinite(y)
            if not valid.any():
                raise ValueError(f"{key} {names[j]} 没有成对的有效数据")
            err = values(k) if k is not None else None
            if err is not None and (not np.isfinite(err[valid]).all() or np.any(err[valid] < 0)):
                raise ValueError(f"{names[k]} 有缺失或负误差")
            label = display(j)
            if key:
                label = key if len(iy) == 1 or spec.get("panels") else f"{key} · {label}"
            series.append((label, xs, y, err))
    if not series:
        raise ValueError("未找到有效分组")
    if spec.get("labels"):
        if len(spec["labels"]) != len(series):
            raise ValueError("--labels 数量必须与曲线数相同")
        series = [(name, *s[1:]) for name, s in zip(spec["labels"], series)]
    meta = dict(columns=names, rows=len(rows), categories=categories,
                xlabel=display(ix), ylabel=display(iy[0]) if len(iy) == 1 else "",
                ylabels=[display(i) for i in iy],
                indices={"x": ix+1, "y": [i+1 for i in iy],
                         "yerr": [i+1 if i is not None else None for i in ie],
                         "group": ig+1 if ig is not None else None})
    return series, meta
