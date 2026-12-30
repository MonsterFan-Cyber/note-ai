---
name: note-draw
description: 创建或改绘静态算法原理图，用 Matplotlib 和 NumPy 表达计算几何、矩阵与张量、GPU 分块和 AI 算子的执行过程；工程图配套输出独立 Markdown 伪代码，以相同编号关联。用于直接索图或 note、note-reading 委托的插图。完整笔记由 note 主持，已有笔记补图由 note-reading 主持，单纯答疑、原图裁剪和 Mermaid 架构图沿用原工作流。
metadata:
  version: '0.2.3'
---
# 绘制静态算法原理图

按以下五步执行，每步先确认范围，再动手。

1. **明确结论与输入。** 确定读者要从图中推断的一个结论，核对输入、单位、符号与算法版本。以用户材料为准，不执行目标源码。没有具体参数时在图中标为教学示例。

2. **确定插图归属与路径。**
   - 服务于 `.note/` 笔记的图默认写入 `.note/assets/figures/<slug>/`，校样写入 `.note/.cache/figures/<slug>/`。
   - 独立于笔记的索图按指定路径交付；未指定时用目标项目根目录（无项目时用用户当前工作区）下的 `figures/<slug>/`，校样用同根的 `.cache/figures/<slug>/`。
   - 所有输出先解析为绝对路径，禁止写到技能安装目录。保留重绘脚本与输入。
   - 已有笔记补图由 note-reading 主持，创作中的插图由 note 主持；继承主持技能已确认的图号、来源、成图、长期源文件和缓存范围。确认前只规划，确认后按范围直接出图，变更范围交回主持技能，不写笔记。

3. **选择图类型并阅读对应约定。**
   - 数学关系用 `mathematical`，算法过程默认 `algorithmic`。
   - 矩阵计算和循环过程遵循 [矩阵与循环绘图约定](references/conventions.md)。
   - 涉及“工程原理图”、内核或 `implementation` 时必读 [工程图与伪代码](references/implementation.md)：主图展示对齐的运算对象、遍历、并行和状态更新，完整伪代码单独交付 `pseudocode.md`，以相同循环编号和步骤标识关联。
   - 用户只要求图片或指定其他组织方式时遵从用户。FlashAttention 工程图另读[对应案例](examples/README.md#工程级案例)，不能用概览案例代替工程图验收。

4. **复用组件与案例。**
   - 阅读 [绘制与校验](references/drawing.md)。通用绘图组件在 `scripts/note_draw/`。
   - 图集案例在 `examples/note_draw_examples/`，完整工程案例在 `examples/engineering/`。GEMM 计划和双缓冲示例只供图集案例复用，不属于通用绘图接口。
   - 按任务查阅 [案例索引](examples/README.md) 和 [参考图索引](references/atlas.md)；案例编号与源文件的对应关系以案例索引为准。
   - 新主题在目标项目中编写重绘脚本，无需登记为内置案例。`scripts/draw.py` 仅运行图集案例。以上路径相对于本技能目录。

5. **校验与交付。**
   - 运行脚本、核算图中数值、检查最终预览，修改后重跑。默认输出 SVG 和 PNG，按需 PDF。
   - 工程交付按图和伪代码共同追踪普通块与边缘块，检查循环范围、存储生命周期及写回。交付文件、重绘命令、假设和未核实部分。
   - 嵌入模式将伪代码片段、相对路径、替代文字和图注依据一起返回主持技能，由其写入对应章节。
