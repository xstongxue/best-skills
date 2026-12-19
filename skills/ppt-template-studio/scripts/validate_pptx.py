#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""结构校验 .pptx：尽量在打开 PowerPoint 之前发现“打不开/排版明显错误”。

用法：
    python scripts/validate_pptx.py deck.pptx
    python scripts/validate_pptx.py deck.pptx --expected-slides 14
    python scripts/validate_pptx.py deck.pptx --forbidden-keywords "2023年,旧项目名"

检查项：
  - zip 完整性、python-pptx 能否打开
  - 页数是否符合预期
  - 动画 p:timing 是否引用了已不存在的形状（会导致 PowerPoint 打不开）
  - shape id 是否重复
  - 顶层形状是否明显超出画布
  - 指定残留关键词是否出现
退出码：ERROR > 0 时返回 1。
"""
import argparse
import os
import sys
import zipfile

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}


def iter_text(shapes):
    for sh in shapes:
        if sh.shape_type == 6:
            yield from iter_text(sh.shapes)
        elif sh.has_text_frame and sh.text_frame.text.strip():
            yield sh.text_frame.text.strip()


def check_file(path, expected_slides=None, forbidden=None):
    errors, warnings = [], []
    if not os.path.exists(path):
        return [f"文件不存在：{path}"], []
    try:
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                errors.append(f"zip 损坏成员：{bad}")
    except Exception as e:
        return [f"不是有效的 zip/pptx：{e}"], []

    try:
        prs = Presentation(path)
    except Exception as e:
        return [f"python-pptx 无法打开：{e}"], []

    slides = list(prs.slides)
    if expected_slides is not None and len(slides) != expected_slides:
        errors.append(f"页数不符：实际 {len(slides)} 页，预期 {expected_slides} 页")

    sw = prs.slide_width
    sh_h = prs.slide_height
    forbidden = [k.strip() for k in (forbidden or []) if k.strip()]

    for idx, slide in enumerate(slides, 1):
        root = slide._element
        ids = [e.get("id") for e in root.iter(qn("p:cNvPr")) if e.get("id")]
        dup = sorted({x for x in ids if ids.count(x) > 1})
        if dup:
            errors.append(f"第 {idx} 页：重复 shape id {dup}")

        # 动画引用必须指向本页仍存在的形状
        id_set = set(ids)
        missing = []
        for tag in (qn("p:spTgt"), qn("p:bldP")):
            for e in root.iter(tag):
                spid = e.get("spid")
                if spid and spid not in id_set:
                    missing.append(spid)
        if missing:
            errors.append(
                f"第 {idx} 页：动画 timing 引用了已删除的形状 spid={sorted(set(missing))}；"
                "PowerPoint 可能无法打开，请清除该页 p:timing"
            )

        # 顶层形状越界（组合子形状相对坐标，不做误判）
        for sh in slide.shapes:
            if sh.left is None or sh.top is None or sh.width is None or sh.height is None:
                continue
            right = sh.left + sh.width
            bottom = sh.top + sh.height
            if sh.left < -Emu(18000) or sh.top < -Emu(18000) or right > sw + Emu(18000) or bottom > sh_h + Emu(18000):
                errors.append(
                    f"第 {idx} 页：形状「{sh.name}」超出画布 "
                    f"({Emu(sh.left).cm:.1f},{Emu(sh.top).cm:.1f}) "
                    f"{Emu(sh.width).cm:.1f}×{Emu(sh.height).cm:.1f}cm"
                )

        texts = list(iter_text(slide.shapes))
        if not texts and not any(sh.shape_type in (13, 3) for sh in slide.shapes):
            warnings.append(f"第 {idx} 页：没有文本/图片，请确认是否空白页")

        if forbidden:
            joined = "\n".join(texts)
            for kw in forbidden:
                if kw in joined:
                    errors.append(f"第 {idx} 页：发现残留关键词「{kw}」")

    stats = {"slides": len(slides), "width_cm": round(Emu(sw).cm, 2), "height_cm": round(Emu(sh_h).cm, 2)}
    return errors, warnings, stats


def main():
    ap = argparse.ArgumentParser(description="pptx 结构校验")
    ap.add_argument("pptx")
    ap.add_argument("--expected-slides", type=int, default=None)
    ap.add_argument("--forbidden-keywords", default="", help="英文逗号分隔的残留关键词")
    args = ap.parse_args()

    forbidden = [x for x in args.forbidden_keywords.split(",") if x.strip()]
    res = check_file(args.pptx, args.expected_slides, forbidden)
    if len(res) == 2:
        errors, warnings = res
        stats = None
    else:
        errors, warnings, stats = res

    if stats:
        print(f"文件：{args.pptx}")
        print(f"页数：{stats['slides']}  画布：{stats['width_cm']} × {stats['height_cm']} cm")
    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    if not errors and not warnings:
        print("OK：结构校验全部通过")
    elif not errors:
        print("OK：无 ERROR（有 WARN 请结合情况确认）")
    else:
        print(f"FAIL：{len(errors)} 个 ERROR，{len(warnings)} 个 WARN")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
