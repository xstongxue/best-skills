# pptx 生成与编辑常见坑

## 1. PowerPoint 打不开文件：残留动画引用

删除或替换带进入动画的形状后，`p:timing` 里仍引用旧 `spid`，PowerPoint 会报“无法打开文件”。处理：

```python
from pptx.oxml.ns import qn
for idx in modified_slide_indices:
    s = list(pres.slides)[idx]
    for el in list(s._element.iter()):
        if el.tag == qn("p:timing"):
            el.getparent().remove(el)
```

删除任何模板形状/整组形状后，最好对修改过的页直接清除 `p:timing`。

## 2. 保存时报 Permission denied

通常是上次 PowerPoint COM 没退出（`POWERPNT.EXE` 残留）占用文件。处理：脚本 `try/finally` 里 `$pres.Close()` + `$p.Quit()`；确认无残留进程后再保存。不要盲目杀用户正在编辑的可见实例。

## 3. 中文文件名与 COM

PowerShell 控制台可能把中文路径显示成乱码，但只要字符串正确仍可打开。调用 COM 导出脚本时传完整路径；导出文件用 ASCII 文件名（`s_01.png`）最稳。

## 4. 文本替换丢格式 / 擦掉进度行

- 一个文本框里可能有多段（标题 + 空段 + 进度说明），不要按 `text_frame.text` 整段覆盖。
- 只替换非空段落，或按索引定位；保留第一个 run 的 `<a:rPr>` 和段落 `<a:pPr>`，其余 run 删除。
- 需要增删行时用原型段落复制 `<a:pPr>` / `<a:rPr>` / `<a:endParaRPr>`，避免新段落样式丢失。

## 5. 空段落与换行符

模板文本框常含空段落。统计非空段落数决定是逐段改还是 `rebuild_with_lines`；不要假定段数等于文本行数。

## 6. SmartArt 文字

目录若用 SmartArt，文本在 `ppt/diagrams/data*.xml` 和 `drawing*.xml` 两处都有缓存。只改 data 不改 drawing，PowerPoint 仍显示旧字。若不想折腾，直接删掉 SmartArt 重绘目录页。

## 7. 组合形状坐标

`shape.left/top` 对组合子形状是相对坐标；打印/移动时用递归 `iter_shapes`，修改顶层组合用其自身坐标。删除组合记得清动画。

## 8. 文本溢出判断

python-pptx 无法自动算中文换行高度。最可靠是导出 PNG 后逐页看：
- 标题下方正文是否压到下一块
- 卡片底部最后一行是否越界
- 单个字/标点被挤到第二行（缩短文案或减 0.2–0.5pt）
- 大号数字与旁边单位文字重叠（数字字号与文本框分开算）

建议导出 1280×720 PNG，用图片查看工具逐页读，不要只检查页数。

## 9. 中文字体

只设 `run.font.name` 可能只作用于拉丁字形，中文回退成宋体/等线。要补：

```python
rPr = run._r.get_or_add_rPr()
ea = rPr.find(qn("a:ea"))
if ea is None:
    ea = etree.SubElement(rPr, qn("a:ea"))
ea.set("typeface", "微软雅黑")
```

## 10. `Segoe MDL2 Assets` 图标

- 图标文本用 `chr(0xE7BE)` 这类字符，字体必须设 `Segoe MDL2 Assets`。
- 在圆形 autoshape 内放图标时，把 text_frame 边距设为 0、垂直居中、段落居中；图标大小略小于圆直径。
- 不要用图标字符混排中文；`ea` 不应设成图标字体。

## 11. 模板页重排/删页

重排直接操作 `prs.slides._sldIdLst`，不要只改文件顺序。删页后移除对应 `sldId` 并 `drop_rel`，保留备份。页面页脚/页码若来自母版则无需逐页改；若模板页码在形状里要正则替换。

## 12. 带保护壳/加密文档与临时文件

项目 `CLAUDE.md` 若有读取限制（例如 DLP：`.docx/.xlsx/.ppt/.txt` 必须用 PowerShell COM、禁止 bash 触碰、禁止生成 `.xlsx` 中间文件），严格遵守。不要把中间文件交给 PowerPoint/Python 交叉读取。

## 13. 组合形状与副本 shape id

- 复制粘贴形状/整页时，新形状可能保留原 `cNvPr id` 导致同页重复 id；用 `validate_pptx.py` 可发现。新建形状优先用 `slide.shapes.add_*` 让 python-pptx 分配 id，克隆 XML 后要重新分配唯一 id。
- `find_shape` / `remove_shapes` 必须覆盖组合内部形状；组内子形状坐标是相对坐标，不能直接拿 `left/top` 和画布比较。

## 14. COM 与已有 PowerPoint 实例

- 不要用 `GetActiveObject` 抢用户正在编辑的窗口；导出脚本应新建不可见实例，并在 `finally` 里 `Close()` + `Quit()`。
- `Quit()` 前确认 `Presentations.Count == 0`，否则可能留下锁文件或弹保存提示；导出后若目标文件仍被占用，检查 `POWERPNT.EXE` 是否残留。
- 对同名目标反复导出前先关闭上一次的 COM 实例；保存主文件被占用时改存 `-v2.pptx`，不要强杀所有 Office 进程。

## 15. 自动校验与人工质检的分工

- `validate_pptx.py` 只能查结构问题（zip、页数、timing 悬空引用、重复 id、明显越界、残留关键词）；不能判断文字是否溢出、视觉是否美观。
- 结构校验通过后仍必须导出 PNG 逐页看；两轮仍无法判断时优先减少字数/调整框高，而不是继续缩字号。
- 用 `--forbidden-keywords "旧姓名,旧项目名,2023年"` 检查模板残留，多关键词用英文逗号分隔。

## 16. 交付前检查清单

- [ ] 备份原文件
- [ ] 修改过的页已清 `p:timing`
- [ ] `validate_pptx.py` 无 ERROR
- [ ] 全部导出 PNG 已逐页查看
- [ ] 无残留模板旧关键词/旧姓名/旧日期
- [ ] 标题与目录一致、页码正确
- [ ] 图标语义匹配、风格统一
- [ ] 所有数字有材料出处
- [ ] 文件可被 PowerPoint 正常打开
