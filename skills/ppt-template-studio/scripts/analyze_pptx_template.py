# -*- coding: utf-8 -*-
"""Inspect a .pptx template and write a compact markdown structure report.

Usage:
    python analyze_pptx_template.py template.pptx report.md

报告包含：页面尺寸、主题色/字体、逐页结构（形状/图片/图表/表格/SmartArt/动画/文本），
以及每页的“复用候选标签”（封面/目录/内容页/致谢候选）和建议复用的模板页。
"""
import sys
import zipfile

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def cm(v):
    try:
        return round(v / 360000, 2)
    except Exception:
        return None


def iter_leaf(shapes):
    for sh in shapes:
        if sh.shape_type == 6:
            yield from iter_leaf(sh.shapes)
        else:
            yield sh


def theme_info(path):
    info = {"colors": {}, "fonts": {}}
    try:
        with zipfile.ZipFile(path) as z:
            theme_names = [n for n in z.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml")]
            if not theme_names:
                return info
            root = etree.fromstring(z.read(theme_names[0]))
            ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
            scheme = root.find(".//a:clrScheme", ns)
            if scheme is not None:
                for child in scheme:
                    name = etree.QName(child).localname
                    srgb = child.find("a:srgbClr", ns)
                    sysclr = child.find("a:sysClr", ns)
                    if srgb is not None:
                        info["colors"][name] = "#" + srgb.get("val")
                    elif sysclr is not None:
                        info["colors"][name] = "#" + sysclr.get("lastClr", "")
            fs = root.find(".//a:fontScheme", ns)
            if fs is not None:
                for kind in ("majorFont", "minorFont"):
                    el = fs.find(f"a:{kind}", ns)
                    if el is not None:
                        latin = el.find("a:latin", ns)
                        ea = el.find("a:ea", ns)
                        info["fonts"][kind] = {
                            "latin": latin.get("typeface") if latin is not None else "",
                            "ea": ea.get("typeface") if ea is not None else "",
                        }
    except Exception as e:
        info["error"] = str(e)
    return info


def is_smartart(slide):
    try:
        for el in slide._element.iter():
            tag = etree.QName(el).localname
            if tag in ("relIds", "dataModelExt"):
                return True
    except Exception:
        pass
    return False


def classify(texts, n_pics, n_charts, n_tables, n_shapes):
    """根据每页文本/元素特征给出复用候选标签。"""
    tags = []
    total_chars = sum(len(t) for t in texts)
    short_items = sum(1 for t in texts if 0 < len(t) <= 18)
    has_number = any(len(t) <= 4 and t.strip().isdigit() for t in texts)
    if total_chars <= 120 and n_pics >= 1 and n_shapes >= 2:
        tags.append("封面候选")
    if total_chars <= 60 and n_shapes <= 6 and not n_pics:
        tags.append("致谢候选")
    if 3 <= short_items <= 8 and total_chars <= 260 and n_charts == 0 and n_tables == 0:
        tags.append("目录候选")
    if total_chars >= 120 or n_charts or n_tables or n_shapes >= 8:
        tags.append("内容页候选")
    if has_number and total_chars <= 160 and n_shapes >= 4:
        tags.append("章节/过渡页候选")
    if n_charts:
        tags.append("图表页")
    if n_tables:
        tags.append("表格页")
    return tags


def main():
    if len(sys.argv) < 2:
        print("usage: python analyze_pptx_template.py template.pptx [report.md]")
        sys.exit(1)
    path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None

    prs = Presentation(path)
    lines = []
    lines.append("# 模板分析报告\n")
    lines.append(f"- 文件：`{path}`")
    lines.append(f"- 页面尺寸：{cm(prs.slide_width)} × {cm(prs.slide_height)} cm")
    lines.append(f"- 页数：{len(prs.slides)}")
    layouts = {}
    for s in prs.slides:
        layouts[s.slide_layout.name] = layouts.get(s.slide_layout.name, 0) + 1
    lines.append("- 版式使用：" + "、".join(f"{k}×{v}" for k, v in layouts.items()))
    masters = len(prs.slide_masters)
    lines.append(f"- 母版数：{masters}；全部版式：" +
                 "、".join(l.name for m in prs.slide_masters for l in m.slide_layouts))

    tinfo = theme_info(path)
    if tinfo.get("colors"):
        lines.append("\n## 主题色\n")
        lines.append(" | ".join(f"{k}: `{v}`" for k, v in tinfo["colors"].items()))
    if tinfo.get("fonts"):
        lines.append("\n## 主题字体\n")
        for k, v in tinfo["fonts"].items():
            lines.append(f"- {k}: latin=`{v.get('latin')}` ea=`{v.get('ea')}`")

    lines.append("\n## 逐页结构\n")
    candidates = {"封面候选": [], "目录候选": [], "内容页候选": [], "致谢候选": [], "章节/过渡页候选": []}
    for i, s in enumerate(prs.slides, 1):
        has_timing = s._element.find(".//" + qn("p:timing")) is not None
        texts, pics, groups, fonts = [], 0, 0, set()
        charts, tables = 0, 0
        for sh in iter_leaf(s.shapes):
            if sh.shape_type == 13:
                pics += 1
            if getattr(sh, "has_chart", False) and sh.has_chart:
                charts += 1
            if getattr(sh, "has_table", False) and sh.has_table:
                tables += 1
            if sh.has_text_frame:
                t = " / ".join(x.strip() for x in sh.text_frame.text.splitlines() if x.strip())
                if t:
                    texts.append(t[:80])
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size:
                            fonts.add(round(r.font.size.pt, 1))
        for sh in s.shapes:
            if sh.shape_type == 6:
                groups += 1
        smart = is_smartart(s)
        n_shapes = len(list(iter_leaf(s.shapes)))
        tags = classify(texts, pics, charts, tables, n_shapes)
        for t in tags:
            candidates.setdefault(t, []).append(i)
        lines.append(f"\n### Slide {i:02d} — `{s.slide_layout.name}`"
                     + (f"  [{'/'.join(tags)}]" if tags else ""))
        meta = [f"文本块 {len(texts)}", f"形状 {n_shapes}"]
        if pics:
            meta.append(f"图片 {pics}")
        if charts:
            meta.append(f"图表 {charts}")
        if tables:
            meta.append(f"表格 {tables}")
        if groups:
            meta.append(f"组合 {groups}")
        if smart:
            meta.append("SmartArt（改字需同时改 data/drawing XML 或重绘）")
        if has_timing:
            meta.append("含动画! 改形状后需清 p:timing")
        if fonts:
            meta.append("字号 " + ", ".join(str(x) for x in sorted(fonts)[:12]))
        lines.append("- " + "；".join(meta))
        for t in texts[:8]:
            lines.append(f"  - {t}")

    lines.append("\n## 建议复用的页面范式\n")
    for kind in ("封面候选", "目录候选", "内容页候选", "章节/过渡页候选", "致谢候选"):
        pages = candidates.get(kind) or []
        if pages:
            lines.append(f"- **{kind}**：Slide " + "、".join(f"{p:02d}" for p in pages[:4])
                         + "（保留骨架、替换内容；动画页先清 p:timing）")
    lines.append("\n> 标签由文本密度/图片/图表/形状数启发式推断，仅作参考；最终以打开页面目检为准。")
    lines.append("> 风格断层页或只剩纯文本框的页，建议按模板骨架重建内容区，而不是直接复用。")

    report = "\n".join(lines)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(report)
        print("written", out)
    else:
        print(report)


if __name__ == "__main__":
    main()
