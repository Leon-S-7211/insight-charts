# insight-charts 研报级图表

给研究报告、投委会和公司分析做图。仓库包含两个可以独立使用的 Agent Skill，也提供 Claude Code 和 DeepSeek Harness 插件入口。

| 想完成的任务 | 使用哪个 Skill |
|---|---|
| 画趋势、结构、估值、利润拆分等图表，选择配色、强调方式和标题 | [insight-charts](skills/insight-charts/) |
| 拆解增长机制，说明产品、竞争壁垒和客户价值如何相互影响 | [insight-flywheels](skills/insight-flywheels/) |

## 投研飞轮 · 英伟达示例

安装后，在支持 Skill 的智能体里输入下面这句话即可。

> 用 insight-flywheels 画英伟达的经营飞轮和生态飞轮，只给我图。

**经营飞轮**回答增长如何持续。左图从 CUDA 开发者、应用适配讲到 GPU 采购。右图把推理降本和集群扩容之间的条件画了出来。在延迟要求不变的前提下，当高峰需求超出现有集群的有效容量，就会产生扩容压力。

![英伟达经营双飞轮，左侧为 CUDA 平台，右侧为 AI 集群扩容](skills/insight-charts/assets/zh_flywheel.png)

**生态飞轮**回答哪些业务最重要，以及客户为什么选择它们。主业放在底环，连同支线共选 3–5 项。沿着弧线看技术如何落到产品上，再看客户得到什么，以及价值回到哪个环节。

<p align="center">
  <img src="skills/insight-charts/assets/zh_ecosystem.png" width="620" alt="英伟达生态飞轮，按市场标注收入和同比增速">
</p>

示例采用英伟达 [2026 财年收入分项](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000019/q4fy26cfocommentary.htm)。金额单位为亿美元，百分比为同比增速。数字对应市场类别，例如网络收入涵盖数据中心网络业务，NVLink 是其中的代表产品。图中箭头是基于公开材料的分析推演。可查看[经营图输入](skills/insight-charts/examples/zh_flywheel.json)、[生态图输入](skills/insight-charts/examples/zh_ecosystem.json)和[字段说明](skills/insight-flywheels/references/model.md)。

## 研报图表示例

常规图表提供 `teal` 深青和 `mono` 灰阶两套主题，支持虚线框、贴线标注、编号圆点、时代条和旁注。以下示例使用示意数据。

| | |
|---|---|
| ![](skills/insight-charts/assets/trend_events.png) 带事件分隔线的趋势图 | ![](skills/insight-charts/assets/stacked_family.png) 按家族配色的堆叠柱 |
| ![](skills/insight-charts/assets/panel_grid.png) 多图联排 | ![](skills/insight-charts/assets/scenario_fan.png) 情景区间图加驱动因素表 |
| ![](skills/insight-charts/assets/capability_ladder.png) 能力阶梯图 | ![](skills/insight-charts/assets/area_highlight.png) 突出一层的堆叠面积图 |
| ![](skills/insight-charts/assets/zh_phase_trend.png) 分阶段趋势图 | ![](skills/insight-charts/assets/zh_waterfall.png) 拆分瀑布图加旁注 |
| ![](skills/insight-charts/assets/zh_aligned.png) 按发展年份对齐 | ![](skills/insight-charts/assets/zh_process_cost.png) 流程加成本柱 |
| ![](skills/insight-charts/assets/zh_share_compare.png) 结构对比加编号旁注 | ![](skills/insight-charts/assets/zh_trend_eras.png) 时代条加虚线框 |
| ![](skills/insight-charts/assets/zh_cycle_panels.png) 周期指标联排 | ![](skills/insight-charts/assets/zh_tiers.png) 分层图 |
| ![](skills/insight-charts/assets/zh_stacked_total.png) 拆分加总和线 | ![](skills/insight-charts/assets/zh_sotp_panels.png) 环形构成图加分部估值 |

## 安装

### 只安装投研飞轮

把 [`skills/insight-flywheels`](skills/insight-flywheels/) 整个文件夹复制到智能体的技能目录。解压独立包后应能直接看到 `insight-flywheels/SKILL.md`。仅使用飞轮时，无需安装 matplotlib 或复制其他技能。

- 用 Python 3.10 或更新版本。仅用标准库即可生成文本版 SVG。
- PNG 导出需要 Inkscape 或 CairoSVG。建议安装 FontTools、fontconfig、Noto Sans CJK SC 和 Liberation Sans，便于测量中英文字宽并将字形转为轮廓。
- 在已安装字体和 Cairo 系统库的环境中，可执行 `python3 -m pip install fonttools cairosvg`。若系统已有 Inkscape，可以只安装 FontTools。
- 常规图表需要 Python 3.9+ 和 `matplotlib`，中文需要 Noto Sans SC、思源黑体或微软雅黑等字体。通过总入口调用新版飞轮时，两组依赖均需满足。

下面的复制命令从仓库根目录执行。安装两个技能时保持目录并列，便于从 `insight-charts` 直接调用新版飞轮。

### Claude Code

```bash
/plugin marketplace add Leon-S-7211/insight-charts
/plugin install insight-charts@insight-charts-marketplace
```

或者不走插件，直接复制技能目录：

```bash
mkdir -p ~/.claude/skills
cp -R skills/insight-charts skills/insight-flywheels ~/.claude/skills/
```

### DeepSeek Harness

下方第一条命令安装 npm 已发布版本。如需直接使用新版飞轮，请按后文的 GitHub 安装方式指定包含新版的提交，或复制技能目录。

```bash
dsh plugin --profile web add dsh-plugin-insight-charts
```

`web` 换成你实际使用的配置名，比如 `tui`、`headless`。DSH 桌面版请用应用内的插件管理安装，命令行装进 `web` 配置的插件不会出现在桌面版里。

也可以直接从 GitHub 安装，把 `<commit>` 换成本仓库最新的提交号：

```bash
dsh plugin --profile web add github:Leon-S-7211/insight-charts#<commit>
```

也可以将两个技能复制到 DSH 扫描的目录。

```bash
mkdir -p ~/.dsh/skills
cp -R skills/insight-charts skills/insight-flywheels ~/.dsh/skills/  # 全局安装
# 项目内安装时，将目标目录改成该项目的 .dsh/skills/
```

`~/.agents/skills/` 和 `<项目目录>/.agents/skills/` 同样会被扫描。

### 其他支持 SKILL.md 的智能体

按需复制 `skills/` 下的一个或两个文件夹，保留各自的 `SKILL.md` 及子目录。

## 用法

### 一条命令调用

直接安装时，可以用技能名称加需求。

```
/insight-charts 把这份月度数据画成带事件分隔线的趋势图，标出三次模型发布
/insight-charts 这一节讲应收质量，配一组四联图，标题写成结论
/insight-flywheels 结合这份年报画两张飞轮图。把产品的客户价值和回到主业的路径画清楚。
```

Claude Code 通过插件安装时使用 `/insight-charts:insight-charts` 或 `/insight-charts:insight-flywheels`。

### 直接从 JSON 生成图片

智能体负责查阅来源、判断机制、编写图中短语。脚本只读取本地规格并绘图。以下命令在仓库根目录执行，复现上方两张图。

```bash
python3 skills/insight-flywheels/scripts/render.py skills/insight-charts/examples/zh_flywheel.json --out output --individual
python3 skills/insight-flywheels/scripts/render.py skills/insight-charts/examples/zh_ecosystem.json --out output
```

输出目录包含 `operating.png`、`ecosystem.png` 及同名 SVG。`--individual` 还会单独导出每个经营轮。一个 JSON 可以同时包含 `operating` 和 `ecosystem`。仅需矢量图时加 `--svg-only`。SVG 元数据会保留来源和备注，公开前请检查内容。

总入口同样接受上述文件。旧版含 `wheels` 的规格仍按原样渲染。

```bash
cd skills/insight-charts
python3 scripts/insight_charts.py examples/zh_flywheel.json -o operating.png
python3 scripts/insight_charts.py examples/zh_ecosystem.json -o ecosystem.svg
python3 scripts/insight_charts.py examples/trend_events.json -o trend.png
python3 scripts/demo.py  # 重新生成全部示例
```

## 目录

```
skills/insight-flywheels/
  SKILL.md                    投研飞轮的选材、出图与检查流程
  references/model.md         关系图输入格式、指标口径与复核方法
  scripts/render.py           独立渲染入口
  agents/、assets/             技能配置、图标与版式样图
skills/insight-charts/
  SKILL.md                    技能入口：流程、选图表、调用方法、自查清单
  references/recipes.md       十六个画法的适用场景与参数、通用的强调记号
  references/style-tokens.md  色值、字号、版式
  references/writing-rhythm.md 放图时机、标题写法、整页排法
  scripts/insight_charts.py   绘图库与命令行入口
  scripts/demo.py             示例生成器
  examples/*.json             规格样例
  assets/*.png                成品图
.claude-plugin/               Claude Code 插件与市场清单
package.json, cordis.patch.yml, index.js, locale/, icon.svg   DeepSeek Harness 插件
```

## 说明

- 飞轮图中的经营关系需要结合实际材料复核。项目不提供投资建议。
- `npm test` 通过模拟技能服务检查两个入口及其资源路径。该检查不涉及实际模型调用。以上安装说明不代表本次已发布 npm 包或完成客户端实机测试。

## 更新记录

- **0.5.0** 新增可单独安装的 `insight-flywheels`。新版飞轮按实际业务关系布局，支持经营回路、生态分层、同一报告期的指标和矢量导出。更新英伟达示例，并保留旧版飞轮输入兼容性。
- **0.4.0**：飞轮图支持内外多圈、共用节点、分叉、从中心穿出的线、绕外侧的长弧，以及向外长的螺旋；分层图支持跨层的汇聚箭头。其余画法输出不变。示例图改存为 256 色 PNG（渐变图除外），安装包从 4.1 MB 缩到 1.7 MB。
- **0.3.0**：新增四个画法：拆分加总和线 `stacked_total`、环形构成图 `donuts`、飞轮图 `flywheel`、分层图 `tiers`。多图联排新增 `donut` 和 `stacked_total` 两种面板，环形图配瀑布图就是「收入结构加分部估值」的一页。前面的画法输出不变。
- **0.2.0**：新增五个画法：分阶段趋势图 `phase_trend`、拆分瀑布图 `waterfall`、按发展年份对齐 `aligned_compare`、流程加成本柱 `process_cost`、结构对比加编号旁注 `share_compare`。新增通用的强调记号 `marks`（虚线框、红叉、贴线小牌、编号圆点）、时代条 `eras`、旁注栏 `notes`。写作规则补充了一页一个论点、强调只用三种记号、先统一口径、首尾呼应、概念图写法和不建议照搬的做法。原有七个画法的输出不变。
- **0.1.1**：说明 `/insight-charts` 调用方式，放宽 DeepSeek Harness 版本范围。
- **0.1.0**：首个版本。

## 许可

MIT
