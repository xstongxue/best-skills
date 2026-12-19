#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""交付前预检：文本溢出 + 字体缺失 + 空文本框/占位符 + 图片拉伸 + 可选缩略图总览。

用法：
    python scripts/preflight_pptx.py deck.pptx
    python scripts/preflight_pptx.py deck.pptx --contact-sheet preview/sheet.png
    python scripts/preflight_pptx.py deck.pptx --render-dir preview --contact-sheet preview/sheet.png

说明：
  - 溢出判断用真实字体文件量宽高（找不到字体的按中文全宽/西文半宽估算并提示 WARN）；
    结果用于筛出高风险页，不能替代逐页看 PNG。
  - --contact-sheet 需要已导出的 s_01.png… 或自动调用 export_slides.ps1（Windows+PowerPoint）。
退出码：有 OVERFLOW 类问题返回 1，否则 0。
"""
import argparse
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

try:
    from pptx import Presentation
    from pptx.util import Emu
except ImportError:
    sys.exit("需要 python-pptx：pip install python-pptx")

FONT_FILES = {
    "微软雅黑": ["msyh.ttc", "msyh.ttf", "msyhl.ttc"],
    "Microsoft YaHei": ["msyh.ttc", "msyh.ttf"],
    "宋体": ["simsun.ttc", "SimSun.ttf"],
    "SimSun": ["simsun.ttc"],
    "黑体": ["simhei.ttf"],
    "Times New Roman": ["times.ttf"],
    "Arial": ["arial.ttf"],
    "Calibri": ["calibri.ttf"],
    "Georgia": ["georgia.ttf"],
    "Consolas": ["consola.ttf"],
}
FONT_DIRS = [
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
    os.path.expanduser("~/AppData/Local/Microsoft/Windows/Fonts"),
    "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
    "/System/Library/Fonts", "/Library/Fonts",
]
LINE_SPACING = 1.2
_fonts = {}
_missing = set()


def find_font(name):
    if name in _fonts:
        return _fonts[name]
    path = None
    for cand in FONT_FILES.get(name, []):
        for d in FONT_DIRS:
            if not os.path.isdir(d):
                continue
            p = os.path.join(d, cand)
            if os.path.exists(p):
                path = p
                break
            try:
                for f in os.listdir(d):
                    if f.lower() == cand.lower():
                        path = os.path.join(d, f)
                        break
            except OSError:
                pass
            if path:
                break
        if path:
            break
    _fonts[name] = path
    if path is None and name in FONT_FILES:
        _missing.add(name)
    return path


def text_width(text, font, size):
    if font is not None:
        try:
            return font.getlength(text)
        except Exception:
            try:
                return font.getsize(text)[0]
            except Exception:
                pass
    return sum(size * (1.0 if ord(c) > 0x2E80 else 0.55) for c in text)


def wrap_count(text, font, size, avail_w):
    if avail_w <= 0:
        return len(text.splitlines()) or 1
    total = 0
    for para in text.split("\n"):
        if not para.strip():
            total += 1
            continue
        w, lines, i = 0.0, 1, 0
        while i < len(para):
            ch = para[i]
            if ord(ch) <= 0x2E80 and ch not in " \t":
                j = i
                while j < len(para) and ord(para[j]) <= 0x2E80 and para[j] not in " \t":
                    j += 1
                chunk, step = para[i:j], j - i
            else:
                chunk, step = ch, 1
            cw = text_width(chunk, font, size)
            if w + cw > avail_w and w > 0:
                lines += 1
                w = cw
            else:
                w += cw
            i += step
        total += lines
    return max(1, total)


def iter_shapes(shapes):
    for sh in shapes:
        yield sh
        try:
            is_group = sh.shape_type == 6
        except Exception:
            is_group = False
        if is_group or hasattr(sh, "shapes"):
            try:
                yield from iter_shapes(sh.shapes)
            except Exception:
                pass


def scan(path):
    prs = Presentation(path)
    issues = []
    slide_w, slide_h = Emu(prs.slide_width).pt, Emu(prs.slide_height).pt
    n_boxes = 0
    for idx, slide in enumerate(prs.slides, 1):
        for sh in iter_shapes(slide.shapes):
            # 图片拉伸：未裁剪时显示比例与原图比例不一致
            try:
                if sh.shape_type == 13:
                    iw, ih = sh.image.size
                    crop_w = 1 - (sh.crop_left + sh.crop_right)
                    crop_h = 1 - (sh.crop_top + sh.crop_bottom)
                    natural = (iw * crop_w) / (ih * crop_h)
                    shown = (sh.width or 1) / (sh.height or 1)
                    if natural > 0 and abs(shown / natural - 1) > 0.08 and crop_w >= 0.999 and crop_h >= 0.999:
                        issues.append(("WARN", idx, "图片比例畸变",
                                       "原图 %.2f vs 显示 %.2f（相差 %.0f%%）"
                                       % (natural, shown, abs(shown / natural - 1) * 100),
                                       sh.name))
            except Exception:
                pass

            # 空文本框/占位符
            try:
                is_ph = sh.is_placeholder
            except Exception:
                is_ph = False
            if sh.has_text_frame:
                text = sh.text_frame.text
                if not text.strip():
                    if is_ph:
                        issues.append(("WARN", idx, "空占位符", "占位符未填写内容", sh.name))
                    continue
                n_boxes += 1

                # 字体与字号：取该框占比最高的字体/字号，按最大字号保守计算
                size, fname = 18.0, "微软雅黑"
                sizes, names = [], []
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        if run.font.size is not None:
                            sizes.append(run.font.size.pt)
                        if run.font.name:
                            names.append(run.font.name)
                if sizes:
                    size = max(sizes)
                if names:
                    fname = max(set(names), key=names.count)

                font_path = find_font(fname)
                pil_font = None
                if Image is not None:
                    px = max(1, int(round(size)))
                    try:
                        pil_font = ImageFont.truetype(font_path or "arial.ttf", px)
                    except Exception:
                        pil_font = None

                tf = sh.text_frame
                pad_x = sum(Emu(v).pt for v in (tf.margin_left, tf.margin_right) if v is not None)
                pad_y = sum(Emu(v).pt for v in (tf.margin_top, tf.margin_bottom) if v is not None)
                box_w = Emu(sh.width).pt if sh.width else 0
                box_h = Emu(sh.height).pt if sh.height else 0
                avail_w = box_w - pad_x
                # 逐段统计，忽略空段落（模板标题常带多个空段做占位）
                para_lines = 0
                for para in tf.paragraphs:
                    ptxt = "".join(r.text for r in para.runs)
                    if not ptxt.strip():
                        continue
                    para_lines += wrap_count(ptxt, pil_font, size, avail_w)
                lines = max(1, para_lines)
                need_h = lines * size * LINE_SPACING + pad_y
                ratio = need_h / box_h if box_h else 9
                preview = text.replace("\n", "⏎")[:32]
                # 单行文字：宽度不够才算溢出；高度只要不短于字号就不报
                if box_w and lines == 1 and text_width(text, pil_font, size) > avail_w * 1.02:
                    issues.append(("OVERFLOW", idx, "宽度不够",
                                   "需 %.0fpt / 可用 %.0fpt" % (text_width(text, pil_font, size), avail_w),
                                   preview))
                elif lines == 1 and box_h and box_h < size * 0.55:
                    issues.append(("OVERFLOW", idx, "高度不够",
                                   "框高 %.0fpt 远小于字号 %.0fpt" % (box_h, size), preview))
                elif lines > 1 and box_h and (need_h - box_h > 6 or ratio > 1.18):
                    issues.append(("OVERFLOW", idx, "高度不够",
                                   "需 %.0fpt / 框高 %.0fpt（%d 行 × %.0fpt）"
                                   % (need_h, box_h, lines, size), preview))
                elif ratio > 1.02 and lines > 1:
                    issues.append(("TIGHT", idx, "几乎顶满",
                                   "需 %.0fpt / 框高 %.0fpt（%d 行）" % (need_h, box_h, lines), preview))
                if not font_path and fname in FONT_FILES:
                    issues.append(("WARN", idx, "字体缺失", "本机未找到字体 %s，按估算计算" % fname, preview))
    if _missing:
        issues.append(("WARN", 0, "字体缺失汇总", "、".join(sorted(_missing)), ""))
    return issues, n_boxes


def make_contact_sheet(pptx, render_dir, out_path, cols=4, thumb_w=480, pad=12):
    if Image is None:
        print("WARN  未安装 Pillow，跳过缩略图总览")
        return False
    tmp = None
    if not render_dir:
        if platform.system() != "Windows":
            print("WARN  非 Windows 且未提供 --render-dir，跳过缩略图总览")
            return False
        tmp = tempfile.mkdtemp(prefix="ppt_preview_")
        render_dir = tmp
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "export_slides.ps1")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-File", script, "-SlidePath", os.path.abspath(pptx),
                        "-OutputDir", render_dir], check=True,
                       stdout=subprocess.DEVNULL)
    files = sorted(f for f in os.listdir(render_dir) if f.lower().endswith(".png"))
    skip = os.path.basename(out_path).lower() if out_path else None
    files = [f for f in files if f.lower() != skip and not f.lower().startswith("sheet")]
    if not files:
        print("WARN  渲染目录没有 PNG：%s" % render_dir)
        return False
    images = []
    for f in files:
        im = Image.open(os.path.join(render_dir, f)).convert("RGB")
        ratio = thumb_w / im.width
        images.append((f, im.resize((thumb_w, int(im.height * ratio)), Image.LANCZOS)))
    if not images:
        return False
    tw, th = images[0][1].size
    rows = math.ceil(len(images) / cols)
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + 22) + (rows + 1) * pad), "#E9ECF1")
    draw = ImageDraw.Draw(sheet)
    try:
        label_font = ImageFont.truetype(find_font("Arial") or "arial.ttf", 14)
    except Exception:
        label_font = ImageFont.load_default()
    for i, (name, im) in enumerate(images):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + 22 + pad)
        sheet.paste(im, (x, y))
        draw.text((x + 2, y + th + 3), name.replace(".png", ""), fill="#333333", font=label_font)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sheet.save(out_path)
    print("✅ 缩略图总览：%s（%d 页）" % (out_path, len(images)))
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    return True


def main():
    ap = argparse.ArgumentParser(description="pptx 交付前预检")
    ap.add_argument("pptx")
    ap.add_argument("--render-dir", default=None, help="已导出的 s_NN.png 目录")
    ap.add_argument("--contact-sheet", default=None, help="输出缩略图总览 PNG 路径")
    ap.add_argument("--cols", type=int, default=4)
    args = ap.parse_args()
    if not os.path.exists(args.pptx):
        sys.exit("找不到文件：%s" % args.pptx)

    issues, n_boxes = scan(args.pptx)
    order = {"OVERFLOW": 0, "TIGHT": 1, "WARN": 2}
    marks = {"OVERFLOW": "❌", "TIGHT": "⚠️ ", "WARN": "○ "}
    for lvl, idx, kind, detail, extra in sorted(
            issues, key=lambda x: (x[0] != "OVERFLOW", x[0] != "TIGHT", x[1])):
        where = f"第 {idx:2d} 页" if idx else "全局"
        print("%s %s [%s] %s" % (marks[lvl], where, kind, detail))
        if extra:
            print("     「%s」" % extra)
    bad = sum(1 for i in issues if i[0] == "OVERFLOW")
    tight = sum(1 for i in issues if i[0] == "TIGHT")
    warn = sum(1 for i in issues if i[0] == "WARN")
    print("-" * 60)
    print("文本框 %d 个：%d 处溢出，%d 处几乎顶满，%d 条提醒" % (n_boxes, bad, tight, warn))
    print("提醒：自动扫描只能筛高风险页，仍要逐页看 PNG。")

    if args.contact_sheet:
        make_contact_sheet(args.pptx, args.render_dir, args.contact_sheet, cols=args.cols)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
