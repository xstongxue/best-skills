---
name: ppt-template-studio
description: PPT 系列·模板母版模式（首选，不限公司）：基于任意现成 .pptx 模板——公司模板、学校/学院答辩模板、会议或竞赛模板、个人模板——以及月报/文档生成、重排或美化 PPT：整理大纲、提取母版/布局/配色/字体规范、按模板或内置风格填充内容、生成图表/表格/时间轴/KPI 页、导出 PNG 逐页检查溢出与重叠；没有模板时按内容气质选内置风格（企业品牌红白/商务深蓝/科技蓝/学术简约）。当用户提到基于模板生成PPT、月报转答辩PPT、论文答辩PPT、开题/中期答辩PPT、述职/转正/年度总结/工作汇报/项目评审/评审立项/培训课件/方案汇报/方案对比/复盘/产品介绍/PPT改版/PPT美化时使用。必须交付 .drawio 源文件或走 drawio2pptx 导出时改用 ppt-drawio-studio。
---

# 模板化 PPT 生成工作台

把「资料 → 大纲 → 母版/风格 → 填充 → PNG 质检 → 交付」做成固定流程。目标不是每次都从零设计，而是**有母版严格跟母版，没有母版按内容气质选风格**，并保证交付前每页都看过。

> 路径约定：本文件里的 `scripts/...`、`references/...` 均相对本 skill 根目录。执行命令前先 `cd` 到 skill 根目录，或把相对路径替换为绝对路径，避免在用户项目目录下找不到脚本。

## 输入与模式判断

先识别三件事：

1. **内容来源**：月报、周报、项目文档、学习记录、论文/开题材料、已有 PPT。`.md` 直接读；`.docx` / `.xlsx` / `.ppt` / `.txt` 按所在项目 `CLAUDE.md` 的读取限制执行（常见要求是用 PowerShell COM，禁止 bash 触碰，禁止落 `.xlsx` 中间副本）。
2. **模板来源**：用户是否给了 `.pptx` 模板或母版——**不限于公司模板**，学校/学院答辩模板、会议/竞赛模板、个人攒的模板一样适用。
3. **产出类型**：转正答辩 / 论文答辩 / 开题或中期 / 述职汇报 / 项目汇报 / 项目评审 / 阶段总结 / 培训分享 / 方案对比 / 复盘 / 产品介绍。用户没说页数时，按 `references/outline-templates.md` 的对应场景页序，评审/答辩类控制在 12–15 页。

| 情况 | 模式 | 策略 |
|---|---|---|
| 提供了 `.pptx` 模板（公司、学校、会议、个人均可） | **模板母版模式** | 保留母版、页眉页脚、Logo、品牌色、典型版式；优先复用现有页面结构，只替换内容和必要图标 |
| 没提供模板 | **内容风格模式** | 按内容类型从 `references/design-system.md` 选择风格（企业/学术/科技等），不默认做成纯白极简 |
| 已有 PPT 要重排 | **重构模式** | 先盘点原页结构与槽点，保留成熟页面，只重做问题页；改动前备份 |

**重要偏好**：有模板时不要为了“现代”把模板改成大面积深色/纯白极简；不管公司汇报还是学校答辩，保留原模板的品牌/机构视觉更稳。模板里老气的局部（错位时间轴、语义不匹配的卡通图标、风格不一致的孤立页）单独重做即可。

### 适用边界与同系列分工

本 skill 不限公司场景：**只要有现成 `.pptx` 模板，或想在本地直接产出 `.pptx`，都优先用它**。唯一需要换 `ppt-drawio-studio` 的是：必须交付 `.drawio` 源文件，或要走 drawio2pptx 导出（与场景是否为论文/汇报无关）。

- **必须交付 `.drawio` 源文件，或走 drawio2pptx 导出** → 使用 `ppt-drawio-studio`。
- **任意 `.pptx` 模板（公司/学校/会议/个人）、母版填充、现有 `.pptx` 重排、直接改模板页、无模板从零生成 `.pptx`** → 用本 skill。
- **底层 Office 文件读取/格式转换/校验** → 使用 `office-file-process`。
- **月报/周报内容总结** → 可先用 `md-report-summary`。

## Step 1：内容整理成大纲

1. 若 `md-report-summary` 或同类总结 skill 可用，先按它整理月报；不可用则直接按 `references/outline-templates.md` 的框架提炼。
2. 每条项目经历按 **背景/平台 → 我做了什么 → 量化结果 → 问题闭环 → 产出物** 归并，保留数字、平台名、接口数、信号数、文档页数等事实，不编造。
3. 把原始材料映射到页序；缺失信息标为“待确认”，不要把推测写成事实。
4. 先把大纲（页标题 + 每页要点）给用户确认，再进入排版。

默认答辩/转正页序（14 页）：

`封面 → 目录 → 个人概况与目标 → 学习情况（前置） → 成果总览/KPI → 核心项目 ×3 → 支撑项目 ×2 → 知识沉淀（后置） → 不足与改进 → 下阶段规划 → 致谢/Q&A`

其他常见场景（述职/项目评审/培训/产品介绍/方案对比等）的页序与内容抓手见 `references/outline-templates.md`；版式选型见 `references/layout-cookbook.md`。多份材料时间或口径冲突时，以最新月报/正式文档为准，并在交付说明里标注合并口径。

## Step 2：提取模板或确定风格

### 模板母版模式

1. 用 `scripts/analyze_pptx_template.py` 扫描模板，输出结构报告：
   `python scripts/analyze_pptx_template.py template.pptx template_report.md`
2. 人工确认：页面尺寸、母版/版式名、Logo 与页眉页脚、主色、标题/正文字体、字号、典型可复用页面、是否存在动画/SmartArt。
3. 选 2–4 张最有代表性的模板页作为页面范式；不要复用全部旧内容页，避免继承空格和动画。
4. 保留模板的**品牌骨架**：页眉 Logo、分隔线、页码装饰、配色和字体。只重做内容区。
5. 模板里如果某页风格明显断层，按模板骨架重建该页，而不是另起一套视觉。
6. 模板只有母版/封面、没有合适内容页时，采用**母版骨架 + 重建内容页**混合：保留母版页眉页脚与品牌元素，内容区按 `references/design-system.md` 的模块重建；不要因为没有现成内容页就退回纯文字。
7. 模板含多个母版/版式时，按场景选版式：封面页、目录页、内容页、章节过渡页、结尾页分别映射；没有合适版式时新建页面并套用最接近的版式再重绘内容区。
8. 模板扫描报告只做参考，不要盲信统计色频：主色/强调色要结合 Logo、标题和页眉判断。

### 内容风格模式

先读 `references/design-system.md`，从预设里选一套：企业品牌红白、商务深蓝、科技蓝、学术简约。最少包含：
- 明确的 1 个主色 + 1 个强调色 + 2–3 个辅助色
- 统一封面、页眉、标题、页脚、页码规则
- 同一种图标体系（Windows 自带 `Segoe MDL2 Assets` 可用，无需联网下载）
- 内容页至少有一种视觉层次（卡片、色条、KPI 数字、时间轴），避免整页纯文字

## Step 3：按版式填充

优先用 `python-pptx + lxml`；需要从零生成大量新页时也可按 `office-file-process` 的 pptx 路线。常用函数在 `scripts/ppt_helpers.py`（除文本/形状编辑外，已内置通用版式原语，单位统一 cm）：

- `add_card`：圆角卡片 + 顶部色条 + 图标 + 编号列表
- `add_kpi_row`：一排 KPI 数字卡
- `add_timeline`：横向/网格时间轴阶段卡
- `add_table`：按模板配色生成表头/斑马纹/边框的表格
- `add_chart`：原生柱状/条形/折线/饼图
- `add_image`：等比例放置图片（contain/cover，禁止拉伸）
- `add_icon_circle`：Segoe MDL2 图标圆
- `add_text` / `add_rect` / `add_notes`：文本框、色块、演讲备注
- `add_chapter_divider`：章节过渡页

先用这些原语拼页面；不要为每个场景重写一套坐标。版式配方（哪类内容配哪些原语）见 `references/layout-cookbook.md`。

执行规则：

1. **先备份**原文件，例如 `backup_before_edit_YYYYMMDD.pptx`，不要静默覆盖。
2. **保留式替换**：修改现有文本时复制原段落的 `<a:pPr>` 和 `<a:rPr>`，只替换 `<a:t>`，避免字体字号丢失。只有模板页文本框结构不可用时才重建文本框。
3. **中文字体**：设置 `run.font.name` 的同时补 `<a:ea typeface="微软雅黑"/>`，防止中文回退字体。
4. **图标**：用 `Segoe MDL2 Assets` 字形放在色块圆形里；字形必须语义匹配内容，同一套页面图标风格统一。已验证可用码位见 `references/design-system.md`。
5. **删除模板旧内容页时**：如果该页有动画，PowerPoint 会因 `p:timing` 指向已删除形状而无法打开文件；删除形状后立即移除该页 `<p:timing>`。
6. **SmartArt 目录**：文字同时缓存在 `ppt/diagrams/data*.xml` 与 `drawing*.xml`，只改一处会显示旧文字；两处都改，或直接重绘目录页。
7. **版式重建**：按 16:9（25.4 × 14.2875 cm）或模板页面尺寸，计算安全区、栏宽、卡片高度；项目页优先统一成同一版式，不要让某一页独自变成纯文本框。
8. **内容层级**：标题 22–26pt，卡片标题 14–18pt，正文 9–11pt，辅助 7.5–9pt；正文密度过大时优先拆页或缩短句子，不要无限缩小字号。
9. **图表/表格/图示**：数据对比优先用图表或 KPI 卡片，不贴大段表格；必须用表格时精简行列、统一表头底色与字号，避免默认蓝色表格样式破坏模板风格；架构/流程/时间轴用原生形状绘制，方便后续编辑。
10. **图片/Logo 等素材**：优先复用模板已有 Logo、图标、母版背景；需要外部图片时避免版权风险与拉伸变形，图片比例保持原图比例。
11. **演讲备注**：用户需要讲稿时，把逐页口语讲稿写入对应页 `notes_slide.notes_text_frame`，或单独输出 `xxx-script.md`；不要在正文页塞讲稿。
12. **文件占用**：保存/导出前确认目标 `.pptx` 没被 PowerPoint 占用；被占用时另存 `-v2.pptx`，不要强行覆盖。

## Step 4：结构校验 + 导出 PNG 逐页质检

1. 先跑结构校验（检查文件可打开、动画引用、形状越界、重复 shape id、残留关键词）：

```bash
python scripts/validate_pptx.py "D:\path\deck.pptx" --expected-slides 14
```

- 有 `ERROR` 必须先修；`WARN` 结合情况判断。
- 修改过带动画的模板页后，尤其要确认没有 `timing` 指向已删除形状。

2. 跑交付前预检（文本溢出/字体缺失/空占位符/图片拉伸，可选生成缩略图总览）：

```bash
python scripts/preflight_pptx.py "D:\path\deck.pptx"
# 已导出 PNG 时可直接汇总缩略图：
python scripts/preflight_pptx.py "D:\path\deck.pptx" --render-dir "D:\path\preview" --contact-sheet "D:\path\preview\sheet.png"
```

- `❌ OVERFLOW` 需要处理；`TIGHT/WARN` 结合看图判断。
- 自动扫描只筛高风险页，不能替代逐页看图。

3. 用 PowerPoint COM 导出全部页面：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/export_slides.ps1 `
  -SlidePath "D:\path\deck.pptx" -OutputDir "D:\path\preview"
```

或直接调用：

```bash
powershell -NoProfile -Command "\$p=New-Object -ComObject PowerPoint.Application; \$pres=\$p.Presentations.Open('D:\path\deck.pptx',\$true,\$false,\$false); \$i=1; foreach(\$sl in \$pres.Slides){ \$sl.Export(('D:\path\preview\s_{0:D2}.png' -f \$i),'PNG',1280,720); \$i++ }; \$pres.Close(); \$p.Quit()"
```

脚本/命令结束后确认没有残留 `POWERPNT.EXE`，否则下次保存会报 Permission denied。运行前保存并关闭自己打开的 PowerPoint，避免 COM 退出影响个人窗口；不要用脚本强杀用户可见的 Office 进程。

4. 用图片查看工具逐页读 `s_01.png` … `s_NN.png`（或先看 `sheet.png` 总览再重点看可疑页），重点查：
   - 文字溢出卡片/页面底边、换行只剩一个字、元素重叠
   - 图标与文字语义是否匹配
   - 页标题与目录是否一致，页码是否正确
   - 模板残留旧关键词是否清理干净（旧项目名、旧姓名、旧日期）
   - 每类页面版式是否统一
5. 发现问题回改脚本 → 重新生成/导出 → 再看，至少 1–2 轮，不要只导出不检查。

## Step 5：交付

说明：
- 成品路径与原模板/备份路径
- 最终页序表（页码 + 页面 + 简述）
- 预览图目录
- 对姓名、日期、岗位等假设信息做提示，方便用户替换

## 参考资源

- 大纲与页数：[references/outline-templates.md](references/outline-templates.md)
- 内容类型 → 版式选型：[references/layout-cookbook.md](references/layout-cookbook.md)
- 无模板风格、配色、图标码位、版式：[references/design-system.md](references/design-system.md)
- python-pptx / COM 常见坑：[references/pptx-pitfalls.md](references/pptx-pitfalls.md)
- 模板扫描：[scripts/analyze_pptx_template.py](scripts/analyze_pptx_template.py)（输出逐页结构 + 封面/目录/内容页/致谢候选标签，报告末尾给出建议复用页）
- 结构校验：[scripts/validate_pptx.py](scripts/validate_pptx.py)
- 交付前预检（溢出/字体/图片/缩略图）：[scripts/preflight_pptx.py](scripts/preflight_pptx.py)
- 文本/形状编辑 + 版式原语：[scripts/ppt_helpers.py](scripts/ppt_helpers.py)
- PNG 导出：[scripts/export_slides.ps1](scripts/export_slides.ps1)
