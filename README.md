<p align="center">
  <img src="docs/assets/note-ai.svg" width="100%" alt="note-ai · Skills · Read / Trace / Understand">
</p>

<h1 align="center">note-ai · 读懂论文，追踪源码，写下理解</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/LICENSE-MIT-44cc11.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/AGENT-4%20SKILLS-60edd0.svg" alt="4 skills">
  <img src="https://img.shields.io/badge/TEMPLATES-9-9dbdff.svg" alt="9 templates">
  <img src="https://img.shields.io/badge/PYTHON-3.11%2B-e9c380.svg" alt="Python 3.11+">
</p>

<p align="center">
  <a href="#start">多平台安装</a> ·
  <a href="#use">使用示例</a> ·
  <a href="#models">模型分析</a> ·
  <a href="#dev">开发与测试</a> ·
  <a href="docs/note-ai-skills-plan.md">设计文档</a>
</p>

**先写笔记（自动绘制原理图），再围绕笔记讨论，最后把新的理解补回笔记和图片。** **note-ai** 将论文、文档和源码整理成结构化学习笔记，供你逐节阅读、提问、回查依据和持续完善，覆盖 AI 模型、传统数据结构和算法、GPU/NPU/TPU 等加速器算子，以及操作系统、推理服务与调度器等系统与调度。

`note` 当前版本为 `0.17.1`。

## 适用领域

`note` 主要面向以下四类主题，不再按更细的子领域拆分：

- **AI**：模型、训练、注意力、推理、计算图、GNN。
- **传统算法**：排序、几何、图论、动态规划、数据结构、运筹优化、数值计算。
- **加速器算子**：CUDA/CANN/Triton/TileLang 等 kernel、并行与分块、访存与性能。
- **系统与调度**：操作系统任务调度、LLM/推理服务、并发与队列、DAG 硬件约束调度、资源管理。

这四类覆盖计算机中「模型·算法·系统·底层性能」四条主线。

| 你想做什么 | 使用哪个技能 | 什么时候写文件 |
|---|---|---|
| 记 · 从原始材料创作笔记 | [`note`](skills/note/SKILL.md) | 确认大纲和目标路径后 |
| 绘 · 绘制静态算法原理图 | [`note-draw`](skills/note-draw/SKILL.md)  | 独立索图直接生成，笔记插图存入 `.note/assets/`，工程图附独立 Markdown 伪代码 |
| 习 · 围绕已有笔记讨论、纠错与补充 | [`note-reading`](skills/note-reading/SKILL.md) | 预览具体差异并同意后 |
| 议 · 直接讨论原始论文或代码 | [`chat`](skills/chat/SKILL.md) | 始终只读 |

<a id="start"></a>
## 多平台安装

先安装你使用的 Harness，再从本仓库安装四个技能。推荐把技能仓库固定克隆到 `~/workspace/skill`，各 Harness 只用联接（Windows 目录联接 / macOS·Linux 软链接）引用同一份源目录：改一次源文件，所有引用它的 Harness 立即同步，无需重复复制。每个技能都要保留完整目录，例如 `<技能目录>/note/SKILL.md` 与同级的 `outlines/`、`scripts/`。只复制入口文件会丢失模板和工具。

### 1. 准备源仓库（推荐）

把本仓库克隆到固定位置。下文脚本默认从仓库自身路径定位源目录，克隆到任意固定路径都可用，建议统一放在 `~/workspace/skill`：

```powershell
git clone <本仓库地址> "$HOME/workspace/skill"
```

四个技能的源目录即 `~/workspace/skill/skills/{chat,note,note-reading,note-draw}`。仓库放在这里后，不要再把技能目录复制到别处，否则各处副本会各自过时、互不同步。

### 2. 选择安装位置

个人级适合跨项目复用，项目级只放在要使用技能的目标项目内。表中的项目路径均相对于**目标项目根目录**。点击平台名查看对应文档。

| Harness | 个人级目录 | 项目级目录 |
|---|---|---|
| [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md) | `~/.dsh/skills` | `.dsh/skills` |
| [华为云码道 CodeArts（CLI）](https://support.huaweicloud.com/usermanual-cli/华为云码道（CodeArts）代码智能体%20用户指南-pdf.pdf#page=38) | `~/.codeartsdoer/skills` | `.codeartsdoer/skills` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills` | `.claude/skills` |
| [Codex](scripts/install-skills.ps1) | `~/.codex/skills` | `.agents/skills` |

> 同一项目使用多个 Harness 时，DSH 也能读取 `.agents/skills`。把各 Harness 的技能目录都联接到同一份 `~/workspace/skill/skills` 即可共享，改一处全部同步，无需重复复制。若存在同名 `chat`，先检查其来源和作用域，避免覆盖或误调用。

### 3. Windows · 目录联接

在 PowerShell 中**只选一条** `$dest` 赋值语句。以下默认选择 DSH，其他平台取消对应行的注释即可。脚本从自身所在仓库（默认即 `~/workspace/skill`）的 `skills/<name>` 创建目录联接（Junction）。

```powershell
$dest = Join-Path $HOME '.dsh/skills'             # DSH
# $dest = Join-Path $HOME '.codeartsdoer/skills'   # CodeArts
# $dest = Join-Path $HOME '.claude/skills'         # Claude Code
# $dest = Join-Path $HOME '.codex/skills'          # Codex
# $dest = 'D:\Projects\my-app\.codeartsdoer\skills'  # CodeArts 项目级示例

./scripts/install-skills.ps1 -SkillsRoot $dest -WhatIf
./scripts/install-skills.ps1 -SkillsRoot $dest
```

省略 `-SkillsRoot` 时脚本使用 `$CODEX_HOME/skills`，未设置时使用 `~/.codex/skills`。重复运行会跳过已指向本仓库的联接，保留冲突项并报告名称。联接只依赖源仓库路径，修改源文件后无需重新复制，所有指向它的 Harness 同时生效。若宿主不扫描目录联接，改用第 5 节的完整目录复制兜底。

### 4. macOS / Linux · 软链接

将目标目录换成上表对应值。使用个人目录时保留 `$HOME`，项目级安装使用绝对路径。脚本从自身所在仓库（默认即 `~/workspace/skill`）的 `skills/<name>` 创建软链接，行为与 Windows 版一致：已指向本仓库的跳过，冲突项保留并报告。先预览再执行：

```sh
bash scripts/install-skills.sh --skills-root "$HOME/.dsh/skills" --dry-run
bash scripts/install-skills.sh --skills-root "$HOME/.dsh/skills"
```

省略 `--skills-root` 时脚本使用 `$CODEX_HOME/skills`，未设置时使用 `~/.codex/skills`。

### 5. 兜底：完整目录复制

仅在宿主不扫描目录联接/软链接时使用。复制安装不会跟随源仓库更新，需手动重新复制；也可在 Windows 文件管理器中将 `~/workspace/skill/skills/` 下的四个子目录直接复制到目标技能目录，遇到同名目录先核对，勿合并覆盖。

```sh
src="$HOME/workspace/skill/skills"
dest="$HOME/.dsh/skills"
mkdir -p "$dest" && for name in chat note note-reading note-draw; do
  if [ -e "$dest/$name" ] || [ -L "$dest/$name" ]; then
    printf '已存在，跳过 %s\n' "$dest/$name"
    continue
  fi
  cp -R "$src/$name" "$dest/"
done
```

### 6. 验证安装

重新打开目标项目或新建会话，检查技能列表中是否出现 `chat`、`note`、`note-reading` 和 `note-draw`。在 DSH 或 CodeArts 中可先用下方的自然语言示例测试，确认宿主选中了预期技能。Claude Code 可输入 `/note`，Codex 可输入 `$note`。若技能缺失，检查是否多套了一层 `skills/`、联接是否断开，以及项目是否启用了对应技能。

安装脚本不安装 Python 依赖。需要模型分析或笔记校验时，参见[开发与测试](#dev)。

<a id="use"></a>
## 使用示例

以分组查询注意力（GQA）的源码学习为例，先生成一份笔记，再从阅读中发现问题，讨论后将结论补回原笔记。

**先写一份笔记**

```text
使用 note，把 src/model.py 中的 Attention 模块整理成源码笔记，
保存到 .note/src/attention.md。先列出大纲和写入范围。
```

确认大纲后完成笔记，从模块定位、整体数据流到关键实现逐节阅读。

**围绕笔记讨论**

```text
使用 note-reading，读 .note/src/attention.md 的「数据流维度变化总览」。
为什么 Q 与 K、V 的投影宽度不同？请回查配置和源码，
用一个最小例子解释拆头后的形状。
```

**把讨论结果补回笔记**

```text
把刚才解释的头数关系、配置依据和最小例子补充到原笔记对应位置。
先展示具体差异，确认后写入。
```

继续阅读时，可以重复提问、回查和补充，让笔记逐步记录自己的理解。围绕已有笔记讨论和完善使用 `note-reading`；直接针对原始材料答疑可使用 `chat`。

只需局部补图时，由 `note-reading` 在差异预览中列出图注、相对链接及资产范围，获准后交给 `note-draw` 生成。固定标题区域用正文补充。整体重写、另写独立笔记或拆篇由 `note` 重新组织大纲。

### 效果预览

<!-- `note-draw` 用 Matplotlib/NumPy 生成静态算法原理图，并为工程图配套独立伪代码。下面都是真实产出（压缩缩略图）。

![覆盖 32 个主题的图集](docs/showcase/contact-sheet.jpg)

*总览：一张图覆盖线性代数、数值方法、计算几何、GPU 分块、AI 算子、数据结构等 32 个主题。* -->

| 线性代数 | 数值方法 | 计算几何 |
|:---:|:---:|:---:|
| ![线性代数分块](docs/showcase/featured-la03-01.jpg) | ![数值积分](docs/showcase/featured-nm03-01.jpg) | ![Delaunay](docs/showcase/featured-cg03-01.jpg) |
| 分块与循环顺序 | 数值积分 | Delaunay/Voronoi |

| GPU 分块 | AI 算子 | 数据结构 |
|:---:|:---:|:---:|
| ![GEMM](docs/showcase/featured-gpu01-01.jpg) | ![FlashAttention](docs/showcase/featured-eng-overview.jpg) | ![KD 树](docs/showcase/featured-ds01-01.jpg) |
| GEMM 分块与遍历 | FlashAttention 矩阵原理图 | KD 树 |

想看一篇完整的成品笔记（图 + 图注 + 独立伪代码），见 [FlashAttention 笔记样例](docs/showcase/flash-attention-note.md)。

### 绘制算法原理图

```text
使用 note-draw 画 CUDA GEMM 工程实现。M 分成 [64,32]，N 分成 [64,48]，
K 分成 [32,16,32]，追踪最后一个输出块，展示线程分工和双缓冲。
```

也可以让 note 在学习笔记中配图。独立运行需要 NumPy、Matplotlib、Pillow 和中文字体（如微软雅黑或 Noto Sans CJK SC）。仅使用原有笔记功能时无需安装绘图依赖。通用绘图组件与分块工具在 `scripts/note_draw/`，37 张可运行图集案例及其 GEMM、双缓冲辅助代码在 `examples/note_draw_examples/`，FlashAttention 工程案例在 `examples/engineering/`。路径均相对于 `skills/note-draw/`。新主题可在目标项目中编写脚本并组合组件。GPU 案例基于 CPU 计算的教学示例。

```powershell
python -m pip install -r skills/note-draw/scripts/requirements.txt
$draw = (Resolve-Path skills/note-draw/scripts/draw.py).Path
$project = Join-Path (Get-Location).Path 'tests/workspace/draw-demo'
python -B -X utf8 $draw gpu01 --out "$project/figures/gemm"
python -B -X utf8 $draw ai04 --out "$project/figures/flash" --proof "$project/.cache/figures/flash"
```

[绘图验收与复现](docs/note-draw.md)

例如“绘制工程 FlashAttention 原理图”，默认交付对齐矩阵与循环主图、必要的存储图，以及编号对应的独立 `pseudocode.md`。可运行的[工程案例](skills/note-draw/examples/engineering/flash_attention.py)及其[参数范围](skills/note-draw/examples/engineering/README.md)用于复现这种交付方式；实际内核按用户材料改绘。

### 围绕已有笔记补原理图

笔记已经存在、只想局部补一张原理图时，不必重写整篇：

1. 由 `note-reading` 在差异预览中列出要补的图号、图注、相对链接和资产范围，确认后再动手。
2. 由 `note-draw` 生成图片，写入该笔记的 `.note/assets/figures/<slug>/`（校样放 `.note/.cache/figures/<slug>/`），只回填图片链接与图注，不改写笔记正文和固定标题。
3. 图、图注与独立伪代码嵌在一篇笔记里的成品效果，见 [FlashAttention 笔记样例](docs/showcase/flash-attention-note.md)。

```text
这篇笔记第 4.3 节缺一张矩阵分块原理图，帮我补一张，图号沿用 4-2。
```

### 笔记写到哪里？

默认写入被分析项目的 `.note/`。源码的一个学习主题可在单篇展开 1–3 个紧密相关的子模块，各用 4.3 节下一个四级标题。大型仓库或模块可按职责和数据流拆成多篇，放在 `.note/src/` 下的项目或主题目录中，通过 [总览](skills/note/outlines/repo-overview.md) 连接直达笔记和子系统索引。确认目录树和各篇大纲后开始写入。

| 材料 | AI | 传统算法 | 加速器算子 | 系统与调度 | 默认目录 |
|---|---|---|---|---|---|
| 论文 | [方法与实验](skills/note/outlines/ai-paper.md) | [证明与复杂度](skills/note/outlines/algo-paper.md) | [语义、性能与实测](skills/note/outlines/accel-paper.md) | [架构、调度与实测](skills/note/outlines/sys-paper.md) | `.note/paper/` |
| 源码 | [模块架构、前向计算与验证](skills/note/outlines/ai-src.md) | [实现与边界测试](skills/note/outlines/algo-src.md) | [并行映射、访存与实测](skills/note/outlines/accel-src.md) | [组件、并发与调度](skills/note/outlines/sys-src.md) | `.note/src/` |

[技术文档](skills/note/references/form-doc.md)单独成篇时，按接口行为或方法原理选源码或论文作为基础模板，使用确认过的自定义大纲。跨领域按[核心问题](skills/note/workflows/create-note.md#交叉领域)选主模板。加速器算子源码第 3 版与系统源码第 2 版分别在 7.4 对照论文、7.5 对照相邻实现。[工具手册](skills/note/references/tools.md)列出了可展开的章节与旧版兼容范围。

论文笔记在开头列作者、作者单位与论文链接，并逐项讲清基线短板与改动的对应关系。AI 源码笔记从模块接口出发，说明可学习参数、生效配置、关键计算与状态变化，并用最小例子交代预期结果和验证依据。源码引用使用文件路径与限定符号名。对同时分析论文与复现代码的源码模块，启用第 0 章「论文背景」。长期图表与结构数据放入 `.note/assets/`，可再生成的中间文件放入 `.note/.cache/`。

<a id="models"></a>
## 模型分析

读论文先看原图和公式，读源码先追踪 `forward`。静态工具列出构造赋值候选，轻量模型构造提供模块包含关系。前向图由源码中的调用和数据依赖确定，再检查 Mermaid 语法与显示效果。

| 目标 | 方法 |
|---|---|
| 只有源码或配置 | 用 Python AST、配置与 Safetensors 头提取结构信息 |
| 查看模块层级 | 用兼容的 Transformers 实现在 meta 设备上构造模型，生成 Mermaid 和 JSON |
| 核实特定输入的形状 | 加载可信本地权重，使用 PyTorch Hooks，按需尝试 FX |
| 交互查看计算图 | 将目标模块导出为 `.pt2`，通过 Netron 在本机查看 |

在仓库根目录运行下面的命令，替换为你自己的本地模型目录。模型和论文不随 Git 仓库分发。

```powershell
$tool = "skills/note/scripts/inspect_model.py"
$model = "tests/resources/models/SmolLM2-135M-Instruct"
python -B -X utf8 $tool $model --config --json
python -B -X utf8 $tool $model --module model.layers.0.mlp --tree --mermaid
```

[工具手册](skills/note/references/tools.md) · · [图表规则](skills/note/rules/diagrams.md) · [公式写作与校验](skills/note/rules/writing.md)

<a id="dev"></a>
## 开发与测试

| 目录 | 内容 |
|---|---|
| [skills/](skills/) | 四个技能及其工作流、模板、规则和工具 |
| [scripts/](scripts/) | 用户级技能安装和版本检查脚本 |
| [tests/](tests/) | 自动化测试、轻量样本与行为验收用例 |
| [docs/](docs/) | 设计方案、示例和项目视觉素材 |
| [changelog/](changelog/) | 技能版本记录及更新清单 |

推荐 Python 3.11+。笔记校验需要 PyYAML，完整测试还需要 PyTorch、绘图依赖和中文字体。公式与 TensorFlow 文件测试分别需要 Node.js 能加载 KaTeX 和 Python 能导入 TensorBoard 的 protobuf 定义，缺失时对应测试会跳过。

```powershell
python -m pip install -r skills/note/scripts/requirements.txt -r skills/note-draw/scripts/requirements.txt
# 按需安装模型分析与交互查看依赖
python -m pip install -r skills/note/scripts/requirements-model.txt
python -B -X utf8 scripts/check_note_release.py
python -B -m unittest discover -s tests/unit -v
```

本地模型、论文、外部源码和历史归档分别放在 `tests/resources/` 的 `models/`、`papers/`、`src/` 下。手动验收可用 `tests/workspace/` 作为工作区，单元测试使用临时目录。这两个本地目录均由 Git 忽略，首次使用时按需创建。

[行为验收与已知限制](tests/cases/acceptance.md) · [技能设计与实施计划](docs/note-ai-skills-plan.md)
