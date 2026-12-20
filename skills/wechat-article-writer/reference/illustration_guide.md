# 公众号正文插图 Draw.io 生成指南

供 wechat-article-writer 在 Step 5 生成正文插图时参考。用户要求「生成插图」「步骤图」「流程图」或排版建议中包含【正文插图】时使用。

## 使用时机

- 步骤图：教程步骤说明、操作流程、配置步骤
- 演示图：效果展示、功能演示、界面示意、数据/结果呈现
- 流程示意：节点+箭头
- 前后对比：修改前后、方案对比
- 截图占位：矩形+图注
- 表格 / 参数清单：多行多列对照

## 先记住三条硬规则（生成后逐条自查）

1. **画布随内容自适应**：宽按版式选，高由内容算出来，**禁止默认套 1200×900**；一张流程图不需要 900 高，一张表格也不需要。正文插图最终在手机屏上只有约 360–400 CSS px 宽，内容以外的空白等于白占篇幅。
2. **字号以「手机可读」为准**：标题 30，卡片标题 20–22，正文/说明 18–20，辅助标签 ≥15。不要为了塞内容把正文压到 14–16；宁可画布宽一点或换排版。
3. **去 AI 味**：白底、墨色字、细线、单一主色 + 小面积强调色。不要整页彩色底、不要大色块渐变大卡片、不要圆形数字徽章、不要底部「署名 + 链接」通栏、不要满屏居中。

## Step 1：收集输入

从用户消息或文章内容提取：用途、插入位置、插图类型、主题/内容、配色偏好（与封面一致）、要点。排版建议里已给出**配图清单**时，直接按清单每一项的「位置 / 类型 / 要点」执行，不用再从文章里猜。**不要给插图预设固定比例。**

## Step 2：选版式，定画布

| 版式 | 适用内容 | 建议画布宽 | 高度 |
|---|---|---|---|
| flow 流程 | 3–4 步一行；5–6 步两行蛇形 | 3 步 920 / 4 步 1020 / 5–6 步 1080 / 2 步 780 | 按文字行数算：标题区 + 卡片 + 可选一句话总结 |
| steps 步骤 | ≤3 步横排；>3 步纵向编号列表 | 960 / 920 | 同上 |
| cards 要点卡 | 4 张 2×2；5–9 张 3 列；更多 4 列 | 4 张 860–980 / 其余 980–1080 | 每行取该行最高的卡片 |
| compare 对比 | 左 ✗ 右 ✓，2–5 条 | 960 | 条目最多的一侧 |
| matrix 表格 | 3–5 列，3–6 行 | 1080 | 表头 + 各行行高 |
| stack 分层/规范 | 3–5 层，每层「色块 + 标题 + 说明」 | 1000 | 每层 56–90 |

**高度计算约定**：每个文字块按「字号 × 行高 × 换行后行数」估算高度，再加内边距；不要写死坐标。中文字符宽约等于字号，英文/数字约等于 0.55–0.6 倍字号，换行时不要把 `docs/<feature>/`、`package.json`、`pnpm` 这类词从中间拆开。

**画布尺寸**（只作参考，不是固定值）：常见结果为 860–1080 宽、400–700 高，长宽比大约在 1.6–3.7 之间。内容少的图就应该矮，内容多的图就高，**各张插图大小不一样是正常的**。

## Step 3：配色与字体（去 AI 味）

### 配色表（与 `cover_guide.md` 封面主题一一对应）

| 封面配色 | 主色（标题竖线 / 编号 / 箭头 / 重点） | 强调色（少量点缀） | 浅底（备用，一般不用） |
|---|---|---|---|
| 清新青绿（默认） | `#0F7B5A` | `#D97706` | `#EAF4EF` |
| 活力黄橙 | `#8F6400` | `#C2410C` | `#F8F1DF` |
| 粉紫梦幻 | `#6D2FA0` | `#C2410C` | `#F1EAF7` |
| 天蓝清爽 | `#0B5EB5` | `#C2620A` | `#E8F0FA` |

**中性色**：画布 `#FFFFFF`；标题 `#1F2328`；正文 `#30363D`；说明 `#5B6570`；辅助/反面项 `#8B949E`；分隔线 `#D5DCE3`。

**用色规则**：
- 画布永远是白底，不要铺浅色背景填满整张图
- 一图只用一个主色 + 一个强调色；强调色只给标题左侧竖线、一句话总结的竖线、对比图右侧勾号这类小面积元素
- 卡片/步骤框：白底 + `#D5DCE3` 1px 细描边（或仅用细横线分隔），**不要**彩色填充大块、不要渐变、不要圆角大徽章
- 标题左侧放一条 4–5px 宽、主色或强调色的小竖线，比色块标题栏更克制

### 字号与排版

| 元素 | 字号 | 字重 / 颜色 |
|---|---|---|
| 图标题 | 30 | 粗体 `#1F2328` |
| 副标题 | 17 | 常规 `#5B6570` |
| 步骤/卡片标题 | 20–22 | 粗体 `#1F2328` |
| 正文说明 | 18–20 | 常规 `#5B6570` |
| 编号 `01` `02` | 15–16 | 粗体 主色 |
| 一句话总结 | 18 | 常规 `#5B6570` + 左侧强调色短竖线 |
| 表格表头 / 正文 | 18 / 19 | 表头常规 `#5B6570`，首列粗体 `#1F2328` |
| 对比图左右标题 | 24 | 粗体：左 `#8B949E`，右 主色 |

**排版禁忌**：
- 不要满屏居中；标题、步骤、卡片说明一律左对齐
- 不要做「圆角彩色大块 + 白色居中文字」的流程卡片
- 不要用圆形徽章放序号；直接用 `01` `02` 小号数字文字
- 不要加底部通栏页脚（「小帅随笔 · best-skills / 开源地址」）；这些信息在文章末尾有，图里不需要
- 不要放装饰星星、圆点、大型半透明圆形
- 笔记体：外层卡片圆角 8–10，描边 1.2；分隔线 1px
- 强调方式用**字重 + 主色**，而不是加粗满屏

## Step 4：生成 Draw.io XML

- 画布 `pageWidth` / `pageHeight` 填实际算出的 W / H，`background="#FFFFFF"`，根节点铺一个白色 `rect` 覆盖全画布
- `html=1` 的文本标签里，`<` `>` 必须转义成 `&lt;` `&gt;`（例如 `docs/<feature>/`），否则会被当成 HTML 标签吞掉
- `vertex="1"`、`edge="1"`、id 递增
- 箭头细而短：`endArrow=blockThin;endFill=1;strokeWidth=1.6`，颜色用主色
- 编号已写在标题里（如「01 架构」）时，不再额外画序号

### XML 骨架示例（4 步流程，清新青绿，宽 1020，高按内容算出约 430）

```xml
<mxfile host="app.diagrams.net">
  <diagram name="流程" id="diag">
    <mxGraphModel dx="0" dy="0" grid="0" page="1" pageWidth="1020" pageHeight="430" background="#FFFFFF">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <mxCell id="2" value="" style="rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=none;" vertex="1" parent="1">
          <mxGeometry x="0" y="0" width="1020" height="430" as="geometry"/>
        </mxCell>

        <!-- 标题：左侧短竖线 + 墨色粗体 -->
        <mxCell id="3" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#D97706;strokeColor=none;arcSize=50;" vertex="1" parent="1">
          <mxGeometry x="44" y="40" width="5" height="28" as="geometry"/>
        </mxCell>
        <mxCell id="4" value="工作流：从一句话到可编辑图表" style="text;html=1;align=left;verticalAlign=middle;whiteSpace=wrap;fontSize=30;fontStyle=1;fontColor=#1F2328;" vertex="1" parent="1">
          <mxGeometry x="62" y="34" width="900" height="40" as="geometry"/>
        </mxCell>
        <mxCell id="5" value="先定内容，再转成 mxGraph XML" style="text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=17;fontColor=#5B6570;" vertex="1" parent="1">
          <mxGeometry x="62" y="78" width="900" height="26" as="geometry"/>
        </mxCell>

        <!-- 第 1 步：白底细描边卡片，左对齐 -->
        <mxCell id="10" value="" style="rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#D5DCE3;strokeWidth=1.2;arcSize=10;" vertex="1" parent="1">
          <mxGeometry x="44" y="130" width="215" height="170" as="geometry"/>
        </mxCell>
        <mxCell id="11" value="01" style="text;html=1;align=left;verticalAlign=top;fontSize=15;fontStyle=1;fontColor=#0F7B5A;" vertex="1" parent="1">
          <mxGeometry x="60" y="146" width="180" height="20" as="geometry"/>
        </mxCell>
        <mxCell id="12" value="说清楚要画什么" style="text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=20;fontStyle=1;fontColor=#1F2328;" vertex="1" parent="1">
          <mxGeometry x="60" y="176" width="183" height="28" as="geometry"/>
        </mxCell>
        <mxCell id="13" value="模型结构、流程步骤、对比内容" style="text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize=18;fontColor=#5B6570;" vertex="1" parent="1">
          <mxGeometry x="60" y="214" width="183" height="54" as="geometry"/>
        </mxCell>

        <!-- 卡片之间的短箭头 -->
        <mxCell id="14" value="" style="endArrow=blockThin;endFill=1;html=1;strokeColor=#0F7B5A;strokeWidth=1.6;" edge="1" parent="1">
          <mxGeometry relative="1" as="geometry">
            <mxPoint x="265" y="215" as="sourcePoint"/>
            <mxPoint x="299" y="215" as="targetPoint"/>
          </mxGeometry>
        </mxCell>

        <!-- 第 2–4 步按同样方式向右排；有一句话总结时放在卡片下方，左侧加一条强调色短竖线 -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

## Step 5：输出

1. 完整 mxGraph XML，保存为 `.drawio` 文件
2. 插图说明：1–2 句用途与插入位置

## 导出与自检

- 导出：`bash scripts/export-drawio.sh illustrations`（draw.io CLI `--scale 2`，会按图元边界自动裁切，不需要 page 尺寸精确贴合）
- 导出后检查：
  - 宽高比是否随内容变化（流程短图和对比图不会一样大）
  - 正文最小字号是否 ≥15，手机宽度下能否看清
  - 四边是否有大量空白（标题距顶、内容距底都应在 34–60 范围内）
  - 是否误用了彩色大块、圆形徽章、页脚通栏
  - 图片大小 ≤1MB（微信正文图限制）
- 构图比例：不再固定「默认 4:3」。用户明确要求比例（如 16:9）时按用户要求；否则一律内容自适应
