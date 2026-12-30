---
name: note
description: 从 AI、加速器算子、系统与调度或传统数据结构与算法的论文、文档、源码、模型创作或重写结构化学习笔记，支持仓库总览与模块笔记。适用 /note、在 .note 写笔记、@.note 整理等明确创作请求。只读讨论用 chat，伴读已有笔记用 note-reading。
metadata:
  version: '0.17.1'
---
# 学习笔记创作

新建独立笔记、整体重写和拆篇由 note 主持。局部修订、补图和将讨论写回原笔记交给 note-reading，即使需要回查原始材料。只讨论原始材料用 chat，单独索取静态原理图用 note-draw。请求同时要求只读和写入时先只读解答，澄清后再进入写入流程。主持技能负责预览、确认、写入笔记与验收，绘图只继承本次明确的资产范围。

先读 [创作工作流](workflows/create-note.md) 与 [证据规则](rules/accuracy.md)。脚本路径以本 SKILL.md 所在目录为根，各文件内的相对 Markdown 链接从该文件所在目录解析。按下面顺序只读取相关文件。

1. 判形态。API 手册、规范、设计文档、技术博客与 README 读 [技术文档](references/form-doc.md)。论文正文或论文 PDF 读 [论文阅读](references/form-paper.md)，代码文件、仓库或模型读 [源码阅读](references/form-src.md)。论文正文与源码均是分析对象时读两份，源码为主。代码中仅有论文引用时按源码处理。
2. 判领域。模型、训练、注意力、推理、计算图或 GNN 读 [AI](references/domain-ai.md)（推理指模型与算子层面的前向计算与训练实现；推理服务、请求调度与资源管理归系统与调度）。排序、几何、图论、动态规划和数据结构读 [算法](references/domain-algo.md)。CUDA、CANN、HPC、kernel、算子、并行、分块、访存与 GPU/NPU/TPU 等加速器实现读 [加速器算子](references/domain-accel.md)。调度、推理系统、操作系统、并发、队列、DAG 调度与资源管理等系统级实现读 [系统与调度](references/domain-sys.md)。交叉领域按[核心问题选择主模板](workflows/create-note.md#交叉领域)，读取相关规范；只有无法确定学习目标才问。
3. 判粒度。单个学习主题默认一篇。AI 源码单篇可合写 1–3 个紧密相关且值得展开的子模块。带有多个独立主题的仓库、模型或指定模块可拆成总览与模块笔记，按[创作工作流](workflows/create-note.md)选目录和篇幅。用户指定粒度时按其要求执行。
4. 每篇选一份大纲。仓库或大型模块的总览用 [总览](outlines/repo-overview.md)。其余按领域选 AI [论文](outlines/ai-paper.md) 或 [源码](outlines/ai-src.md)，算法 [论文](outlines/algo-paper.md) 或 [源码](outlines/algo-src.md)，加速器算子 [论文](outlines/accel-paper.md) 或 [源码](outlines/accel-src.md)，系统与调度 [论文](outlines/sys-paper.md) 或 [源码](outlines/sys-src.md)。大纲定义默认标题与编号。源码笔记只在对应论文正文也参与分析时启用第 0 章。显式自定义结构仅对本次生效。
5. 按[图表规则](rules/diagrams.md)判断必备图、条件配图与可选图。原创静态原理图由同级 `note-draw` 生成，确认前仅规划。架构、依赖和执行路径优先用可核实的原图或 Mermaid。按需查[工具手册](references/tools.md)，支持 Python 静态控制流与 TensorFlow 本地导出图。不要默认执行目标代码或启动 Netron。
6. 展示目标路径、完整大纲和配套资产的写入范围，有图时列出拟嵌入的图号、来源与资产路径。多篇时一起展示目录树、每篇的职责与大纲，**确认前不写文件**。用户已经明确确认同一结构与写入范围时直接继续。确认后按 [写作规则](rules/writing.md) 连续完成。
7. 完成 [通用交付检查](rules/validation.md)，按其索引只读取本篇类型对应的专属检查。含公式的笔记用 `validate_note.py --math` 检查正文和表格的行内公式及独立公式，按可用的预览环境核对显示。报告可打开的路径、关键发现与未验证项。
