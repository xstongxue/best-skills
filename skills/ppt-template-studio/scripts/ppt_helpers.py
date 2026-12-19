# -*- coding: utf-8 -*-
"""Reusable python-pptx helpers for template-based deck editing.

Import from a build script:
    import sys, os
    sys.path.insert(0, os.path.dirname(__file__))
    from ppt_helpers import *
"""
import copy
import os
import shutil

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt


def backup_file(path, suffix="_backup"):
    root, ext = os.path.splitext(path)
    dst = f"{root}{suffix}{ext}"
    if not os.path.exists(dst):
        shutil.copyfile(path, dst)
    return dst


def iter_shapes(shapes, include_groups=False):
    """Recursively yield shapes, descending into groups.

    include_groups=False -> leaf shapes only (default, good for text scans).
    include_groups=True  -> group shapes are yielded too before their children.
    """
    for sh in shapes:
        try:
            is_group = sh.shape_type == 6  # MSO_SHAPE_TYPE.GROUP
        except Exception:
            is_group = False
        if include_groups:
            yield sh
        if is_group:
            yield from iter_shapes(sh.shapes, include_groups=include_groups)
        elif not include_groups:
            yield sh


def find_shape(slide, shape_id):
    """Find a shape by id at any depth, including group shapes themselves."""
    for sh in iter_shapes(slide.shapes, include_groups=True):
        if sh.shape_id == shape_id:
            return sh
    raise KeyError(f"shape id {shape_id} not found on slide")


def remove_shapes(slide, shape_ids):
    """Remove shapes by id at any depth (top-level or inside groups)."""
    ids = set(shape_ids)
    for sh in list(iter_shapes(slide.shapes, include_groups=True)):
        if sh.shape_id in ids:
            el = sh._element
            parent = el.getparent()
            if parent is not None:
                parent.remove(el)
    return ids


def remove_timing(slide):
    """Remove animation timing block; required after deleting animated shapes."""
    removed = 0
    for el in list(slide._element.iter()):
        if el.tag == qn("p:timing"):
            el.getparent().remove(el)
            removed += 1
    return removed


def set_para_text(par, text):
    """Replace paragraph text while keeping first run formatting (pPr/rPr)."""
    p = par._p
    runs = p.findall(qn("a:r"))
    if runs:
        first = runs[0]
        for child in list(p):
            if child is not first and child.tag in (qn("a:r"), qn("a:br"), qn("a:fld")):
                p.remove(child)
        t = first.find(qn("a:t"))
        if t is None:
            t = etree.SubElement(first, qn("a:t"))
        t.text = text
        return
    r = etree.Element(qn("a:r"))
    end = p.find(qn("a:endParaRPr"))
    if end is not None:
        rpr = copy.deepcopy(end)
        rpr.tag = qn("a:rPr")
        r.append(rpr)
    t = etree.SubElement(r, qn("a:t"))
    t.text = text
    if end is not None:
        end.addprevious(r)
    else:
        p.append(r)


def rebuild_with_lines(shape, lines, proto_index=0):
    """Rebuild a text frame with the paragraph style of a prototype paragraph."""
    txBody = shape.text_frame._txBody
    ps = txBody.findall(qn("a:p"))
    nonempty = [p for p in ps if "".join(t.text or "" for t in p.iter(qn("a:t"))).strip()]
    proto = nonempty[min(proto_index, len(nonempty) - 1)] if nonempty else ps[0]
    pPr = proto.find(qn("a:pPr"))
    runs = proto.findall(qn("a:r"))
    rPr = None
    if runs:
        rp = runs[0].find(qn("a:rPr"))
        if rp is not None:
            rPr = copy.deepcopy(rp)
    endRPr = proto.find(qn("a:endParaRPr"))
    for p in ps:
        txBody.remove(p)
    for line in lines:
        newp = etree.SubElement(txBody, qn("a:p"))
        if pPr is not None:
            newp.append(copy.deepcopy(pPr))
        if line != "":
            r = etree.SubElement(newp, qn("a:r"))
            if rPr is not None:
                r.append(copy.deepcopy(rPr))
            t = etree.SubElement(r, qn("a:t"))
            t.text = line
            if line[:1].isspace() or line[-1:].isspace():
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        if endRPr is not None:
            newp.append(copy.deepcopy(endRPr))


def set_lines(shape, lines, force_rebuild=None, proto_index=0):
    """Set non-empty paragraph texts; optionally rebuild to preserve line style."""
    if isinstance(lines, str):
        lines = [lines]
    paras = shape.text_frame.paragraphs
    nonempty = [p for p in paras if p.text.strip()]
    if len(nonempty) == len(lines) and force_rebuild is not True:
        for par, line in zip(nonempty, lines):
            set_para_text(par, line)
        return
    rebuild_with_lines(shape, lines, proto_index)


def set_font_size(shape, pt):
    val = str(int(pt * 100))
    for par in shape.text_frame.paragraphs:
        for r in par._p.findall(qn("a:r")):
            rpr = r.find(qn("a:rPr"))
            if rpr is None:
                rpr = etree.Element(qn("a:rPr"))
                r.insert(0, rpr)
            rpr.set("sz", val)
        end = par._p.find(qn("a:endParaRPr"))
        if end is not None:
            end.set("sz", val)


def set_font(run, size, color=None, bold=None, name="微软雅黑"):
    """Set latin + east-asian font so Chinese does not fall back."""
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = _rgb(color)
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.Element(qn("a:ea"))
        latin = rPr.find(qn("a:latin"))
        cs = rPr.find(qn("a:cs"))
        if latin is not None:
            latin.addnext(ea)
        elif cs is not None:
            cs.addprevious(ea)
        else:
            rPr.append(ea)
    ea.set("typeface", name)
    return run


def set_icon_font(run, size, color=None):
    """Style a Segoe MDL2 Assets glyph run (latin + ea, otherwise PUA glyphs show tofu)."""
    run.font.name = "Segoe MDL2 Assets"
    run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = _rgb(color)
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.Element(qn("a:ea"))
        latin = rPr.find(qn("a:latin"))
        if latin is not None:
            latin.addnext(ea)
        else:
            rPr.append(ea)
    ea.set("typeface", "Segoe MDL2 Assets")
    return run


# ---------------------------------------------------------------------------
# 版式原语（通用积木）：单位统一用 cm，颜色用 "RRGGBB"/"#RRGGBB" 或 RGBColor
# ---------------------------------------------------------------------------

def _rgb(color, default=None):
    if color is None:
        if default is None:
            return None
        color = default
    if isinstance(color, RGBColor):
        return color
    s = str(color).lstrip("#")
    return RGBColor.from_string(s.upper())


def _apply_fill(shape, color):
    c = _rgb(color)
    if c is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = c


def _apply_line(shape, color=None, width_pt=0.75):
    if color is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = _rgb(color)
        shape.line.width = Pt(width_pt)


def _no_shadow(shape):
    try:
        shape.shadow.inherit = False
    except Exception:
        pass


def _tf_setup(tf, margin_cm=0.15, anchor=MSO_ANCHOR.MIDDLE, wrap=True):
    tf.word_wrap = wrap
    tf.margin_left = Cm(margin_cm)
    tf.margin_right = Cm(margin_cm)
    tf.margin_top = Cm(margin_cm * 0.6)
    tf.margin_bottom = Cm(margin_cm * 0.6)
    tf.vertical_anchor = anchor


def _add_text(shape, text, size, color="333333", bold=False, align=PP_ALIGN.LEFT,
              font="微软雅黑", anchor=MSO_ANCHOR.MIDDLE, margin_cm=0.15):
    tf = shape.text_frame
    tf.clear()
    _tf_setup(tf, margin_cm=margin_cm, anchor=anchor)
    p = tf.paragraphs[0]
    p.alignment = align
    lines = text.split("\n") if isinstance(text, str) else list(text)
    for i, line in enumerate(lines):
        if i > 0:
            p = tf.add_paragraph()
            p.alignment = align
        r = p.add_run()
        r.text = str(line)
        set_font(r, size, color=_rgb(color), bold=bold, name=font)
    return tf


def add_rect(slide, x, y, w, h, fill=None, line=None, radius=False, shape=None):
    """基础矩形/圆角矩形，单位 cm。"""
    kind = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    sh = slide.shapes.add_shape(kind, Cm(x), Cm(y), Cm(w), Cm(h))
    _apply_fill(sh, fill)
    _apply_line(sh, line)
    _no_shadow(sh)
    if radius:
        try:
            sh.adjustments[0] = 0.06
        except Exception:
            pass
    return sh


def add_text(slide, x, y, w, h, text, size=12, color="333333", bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, font="微软雅黑",
             margin_cm=0.05):
    """无边框文本框，单位 cm。"""
    sh = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    _add_text(sh, text, size, color, bold, align, font, anchor, margin_cm)
    return sh


def add_icon_circle(slide, x, y, d, glyph, bg="E0202C", fg="FFFFFF", size=None):
    """圆形色块 + Segoe MDL2 图标；glyph 传字符或码位（如 0xE7BE / "E7BE"）。"""
    if isinstance(glyph, int):
        ch = chr(glyph)
    else:
        s = str(glyph)
        ch = chr(int(s, 16)) if all(c in "0123456789abcdefABCDEF" for c in s) and len(s) >= 4 else s
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x), Cm(y), Cm(d), Cm(d))
    _apply_fill(sh, bg)
    _apply_line(sh, None)
    _no_shadow(sh)
    tf = sh.text_frame
    tf.clear()
    _tf_setup(tf, margin_cm=0, anchor=MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = ch
    set_icon_font(r, size or max(8, d * 14), color=_rgb(fg))
    return sh


def add_card(slide, x, y, w, h, title="", lines=None, accent="E0202C",
             fill="FFFFFF", border="E1E6EE", icon=None, title_size=13,
             body_size=9.5, title_color="2B3A4F", body_color="333333",
             numbered=True, header_h=None):
    """通用卡片：浅色底 + 左侧/顶部色条 + 可选图标 + 标题 + 编号列表。

    lines: 字符串列表或带换行字符串；图标 glyph 可选。
    返回卡片底色矩形 shape（调用方可继续加元素）。
    """
    lines = [] if lines is None else ([lines] if isinstance(lines, str) else list(lines))
    card = add_rect(slide, x, y, w, h, fill=fill, line=border, radius=True)
    # 顶部色条
    add_rect(slide, x, y, w, 0.12, fill=accent, line=None)
    ty = y + 0.35
    tx = x + 0.35
    if icon:
        add_icon_circle(slide, tx, ty, 0.72, icon, bg=accent, fg="FFFFFF", size=15)
        tx += 0.95
    if title:
        add_text(slide, tx, ty, x + w - tx - 0.25, 0.72, title, title_size, title_color,
                 bold=True, anchor=MSO_ANCHOR.MIDDLE, margin_cm=0.02)
    body_y = ty + 0.92
    body_h = y + h - body_y - 0.25
    if lines and body_h > 0.2:
        body = add_text(slide, x + 0.35, body_y, w - 0.7, body_h, "", body_size,
                        body_color, anchor=MSO_ANCHOR.TOP, margin_cm=0.02)
        tf = body.text_frame
        tf.clear()
        _tf_setup(tf, margin_cm=0.02, anchor=MSO_ANCHOR.TOP)
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(3)
            prefix = f"{i + 1:02d}  " if numbered else "•  "
            r = p.add_run()
            r.text = (prefix if numbered else "• ") + str(line)
            set_font(r, body_size, color=_rgb(body_color), name="微软雅黑")
    return card


def add_kpi_row(slide, x, y, w, h, items, accent="E0202C", gap=0.25):
    """一排 KPI 数字卡。items: [{value, label, note?}] 或 [(value, label, note?)]。"""
    n = len(items)
    if n == 0:
        return []
    cw = (w - gap * (n - 1)) / n
    cards = []
    for i, item in enumerate(items):
        if isinstance(item, dict):
            value = item.get("value", "")
            label = item.get("label", "")
            note = item.get("note", "")
            color = item.get("color", "2B3A4F")
        else:
            value = item[0] if len(item) > 0 else ""
            label = item[1] if len(item) > 1 else ""
            note = item[2] if len(item) > 2 else ""
            color = "2B3A4F"
        cx = x + i * (cw + gap)
        card = add_rect(slide, cx, y, cw, h, fill="FFFFFF", line="E1E6EE", radius=True)
        add_rect(slide, cx, y, 0.1, h, fill=accent, line=None)
        add_text(slide, cx + 0.2, y + 0.12, cw - 0.35, h * 0.52, str(value), 24,
                 accent, bold=True, align=PP_ALIGN.CENTER, margin_cm=0.02)
        add_text(slide, cx + 0.2, y + h * 0.58, cw - 0.35, 0.5, str(label), 10.5,
                 color, bold=True, align=PP_ALIGN.CENTER, margin_cm=0.02)
        if note:
            add_text(slide, cx + 0.2, y + h * 0.76, cw - 0.35, h * 0.2, str(note), 8,
                     "666E7A", align=PP_ALIGN.CENTER, margin_cm=0.02)
        cards.append(card)
    return cards


def add_timeline(slide, x, y, w, h, stages, accent="E0202C", cols=None,
                 title_size=12, body_size=9):
    """时间轴/阶段卡片。

    stages: [{title, desc, when?, icon?}] 或 [(title, desc)]。
    3 个或 cols 未指定且 n<=3 时横向排布；4–6 个默认 2 行网格。
    """
    specs = []
    for st in stages:
        if isinstance(st, dict):
            specs.append(st)
        else:
            specs.append({"title": st[0], "desc": st[1] if len(st) > 1 else ""})
    n = len(specs)
    if n == 0:
        return []
    cols = cols or (n if n <= 3 else (3 if n <= 6 else 4))
    rows = (n + cols - 1) // cols
    gap = 0.22
    cw = (w - gap * (cols - 1)) / cols
    ch = (h - gap * (rows - 1)) / rows
    out = []
    for i, st in enumerate(specs):
        r, c = divmod(i, cols)
        cx = x + c * (cw + gap)
        cy = y + r * (ch + gap)
        add_rect(slide, cx, cy, cw, ch, fill="FFFFFF", line="E1E6EE", radius=True)
        add_rect(slide, cx, cy, cw, 0.1, fill=accent, line=None)
        ix = cx + 0.3
        iy = cy + 0.35
        if st.get("icon"):
            add_icon_circle(slide, ix, iy, 0.62, st["icon"], bg=accent, fg="FFFFFF", size=13)
            ix += 0.8
        when = st.get("when", "")
        if when:
            add_text(slide, ix, iy, cx + cw - ix - 0.2, 0.45, str(when), 8.5, accent,
                     bold=True, margin_cm=0.02)
            ty = iy + 0.42
        else:
            ty = iy
        add_text(slide, ix, ty, cx + cw - ix - 0.2, 0.55, st.get("title", ""), title_size,
                 "2B3A4F", bold=True, margin_cm=0.02)
        if st.get("desc"):
            add_text(slide, cx + 0.3, cy + 1.35, cw - 0.55, ch - 1.5, str(st["desc"]),
                     body_size, "333333", anchor=MSO_ANCHOR.TOP, margin_cm=0.02)
        out.append(cx)
    return out


def add_table(slide, x, y, w, h, headers, rows, header_fill="2B3A4F",
              header_color="FFFFFF", body_size=9.5, header_size=10,
              border="E1E6EE", zebra="F6F7FA", align=PP_ALIGN.LEFT,
              col_widths=None, first_col_bold=False):
    """带模板配色的表格，替代 PowerPoint 默认蓝表。"""
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Cm(x), Cm(y), Cm(w), Cm(h))
    table = shape.table
    if col_widths:
        total = sum(col_widths)
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Cm(w * cw / total)
    for j, head in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(header_fill)
        cell.margin_left = Cm(0.12)
        cell.margin_right = Cm(0.12)
        cell.margin_top = Cm(0.06)
        cell.margin_bottom = Cm(0.06)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = str(head)
        set_font(r, header_size, color=_rgb(header_color), bold=True, name="微软雅黑")
    for i, row in enumerate(rows):
        bg = zebra if i % 2 == 1 else "FFFFFF"
        for j in range(len(headers)):
            cell = table.cell(i + 1, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(bg)
            cell.margin_left = Cm(0.12)
            cell.margin_right = Cm(0.12)
            cell.margin_top = Cm(0.05)
            cell.margin_bottom = Cm(0.05)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = align
            r = p.add_run()
            r.text = str(row[j]) if j < len(row) else ""
            set_font(r, body_size, color=_rgb("333333"),
                     bold=(first_col_bold and j == 0), name="微软雅黑")
    # 细边框（tcPr 子元素顺序：lnL, lnR, lnT, lnB 必须在 fill 之前）
    for i in range(len(rows) + 1):
        for j in range(len(headers)):
            cell = table.cell(i, j)
            tcPr = cell._tc.get_or_add_tcPr()
            for idx, tag in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):
                el = tcPr.find(qn(tag))
                if el is not None:
                    tcPr.remove(el)
                el = etree.Element(qn(tag))
                el.set("w", "6350")
                solid = etree.SubElement(el, qn("a:solidFill"))
                clr = etree.SubElement(solid, qn("a:srgbClr"))
                clr.set("val", str(border).lstrip("#").upper())
                tcPr.insert(idx, el)
    return shape


def add_chart(slide, x, y, w, h, kind, categories, series, title=None,
              colors=None, has_legend=None, data_labels=False):
    """原生图表。kind: 'bar' | 'column' | 'line' | 'pie'。series: [(name, [v...])]. """
    chart_data = CategoryChartData()
    chart_data.categories = categories
    for item in series:
        chart_data.add_series(item[0], item[1])
    kinds = {
        "bar": XL_CHART_TYPE.BAR_CLUSTERED,
        "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
        "pie": XL_CHART_TYPE.PIE,
    }
    frame = slide.shapes.add_chart(kinds[kind], Cm(x), Cm(y), Cm(w), Cm(h), chart_data)
    chart = frame.chart
    chart.has_title = bool(title)
    if title:
        chart.chart_title.text_frame.text = title
        for p in chart.chart_title.text_frame.paragraphs:
            for r in p.runs:
                set_font(r, 11, color=_rgb("2B3A4F"), bold=True, name="微软雅黑")
    palette = colors or ["E0202C", "2B3A4F", "4472C4", "12B5A5", "F2A93B", "8DBF45"]
    for i, plot_series in enumerate(chart.series):
        try:
            fill = plot_series.format.fill
            fill.solid()
            fill.fore_color.rgb = _rgb(palette[i % len(palette)])
        except Exception:
            pass
        if kind == "line":
            try:
                plot_series.format.line.color.rgb = _rgb(palette[i % len(palette)])
            except Exception:
                pass
    if kind == "pie":
        try:
            pts = chart.series[0].points
            for i, pt in enumerate(pts):
                pt.format.fill.solid()
                pt.format.fill.fore_color.rgb = _rgb(palette[i % len(palette)])
        except Exception:
            pass
    chart.has_legend = (len(series) > 1) if has_legend is None else has_legend
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
    if data_labels:
        try:
            chart.plots[0].has_data_labels = True
        except Exception:
            pass
    return frame


def add_image(slide, path, x, y, w, h, mode="contain", border=None):
    """等比例放置图片/Logo，禁止拉伸。

    mode='contain' 按比例缩进框内并留白；mode='cover' 按框裁切填满。
    为简化实现，cover 采用“先按框比例放最大，再裁剪”的图片框方式
    （PowerPoint 的 crop 属性需按原图比例计算）。
    """
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    img_ratio = iw / ih
    box_ratio = w / h
    if mode == "contain":
        if img_ratio > box_ratio:
            dw, dh = w, w / img_ratio
        else:
            dh, dw = h, h * img_ratio
        px = x + (w - dw) / 2
        py = y + (h - dh) / 2
        pic = slide.shapes.add_picture(path, Cm(px), Cm(py), Cm(dw), Cm(dh))
    else:  # cover
        pic = slide.shapes.add_picture(path, Cm(x), Cm(y), Cm(w), Cm(h))
        if img_ratio > box_ratio:
            # 图片更宽，裁左右
            visible = box_ratio / img_ratio
            crop = (1 - visible) / 2
            pic.crop_left = crop
            pic.crop_right = crop
        else:
            visible = img_ratio / box_ratio
            crop = (1 - visible) / 2
            pic.crop_top = crop
            pic.crop_bottom = crop
    if border:
        pic.line.color.rgb = _rgb(border)
        pic.line.width = Pt(0.75)
    return pic


def add_notes(slide, text):
    """写演讲备注。"""
    slide.notes_slide.notes_text_frame.text = text or ""
    return slide.notes_slide


def add_chapter_divider(slide, number, title, subtitle="", accent="E0202C",
                        dark="2B3A4F"):
    """章节过渡页：左侧大号章节号 + 标题 + 副标题。"""
    w = slide.part.package.presentation_part.presentation.slide_width / 360000
    h = slide.part.package.presentation_part.presentation.slide_height / 360000
    bg = add_rect(slide, 0, 0, w, h, fill=dark, line=None)
    add_rect(slide, 1.2, h * 0.32, 0.12, h * 0.34, fill=accent, line=None)
    add_text(slide, 1.55, h * 0.26, 4.0, 2.0, str(number), 54, accent, bold=True,
             margin_cm=0.02)
    add_text(slide, 1.55, h * 0.48, w - 3.0, 1.0, title, 28, "FFFFFF", bold=True,
             margin_cm=0.02)
    if subtitle:
        add_text(slide, 1.55, h * 0.60, w - 3.0, 0.8, subtitle, 13, "D9DEE7",
                 margin_cm=0.02)
    return bg
