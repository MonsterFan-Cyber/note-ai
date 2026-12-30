<p align="center">
  <img src="docs/assets/note-ai.svg" width="100%" alt="note-ai · Skills · Read / Trace / Understand">
</p>

<h1 align="center">note-ai · 读懂论文，追踪源码，写下理解</h1>

<p align="center">
  <img src="docs/assets/skills.svg" alt="4 skills">
  <img src="docs/assets/templates.svg" alt="5 templates">
  <img src="docs/assets/python.svg" alt="Python 3.11+">
  <img src="docs/assets/platform.svg" alt="Windows installer">
</p>

<p align="center">
  <a href="#start">多平台安装</a> ·
  <a href="#use">使用示例</a> ·
  <a href="#models">模型分析</a> ·
  <a href="#dev">开发与测试</a> ·
  <a href="docs/note-ai-skills-plan.md">设计文档</a>
</p>

**先写笔记，再围绕笔记讨论，最后把新的理解补回笔记。** **note-ai** 将论文、文档和源码整理成结构化学习笔记，供你逐节阅读、提问、回查依据和持续完善，覆盖 AI 模型与传统数据结构和算法。

`note` 当前版本为 `0.15.0`。

| 你想做什么 | 使用哪个技能 | 什么时候写文件 |
|---|---|---|
| 记 · 从原始材料创作笔记 | [`note`](skills/note/SKILL.md) | 确认大纲和目标路径后 |
| 绘 · 绘制静态算法原理图 | [`note-draw`](skills/note-draw/SKILL.md) 0.1.0 | 独立索图直接生成，笔记插图随大纲确认 |
| 习 · 围绕已有笔记讨论、纠错与补充 | [`note-reading`](skills/note-reading/SKILL.md) | 预览具体差异并同意后 |
| 议 · 直接讨论原始论文或代码 | [`chat`](skills/chat/SKILL.md) | 始终只读 |

<a id="start"></a>
## 多平台安装

先安装你使用的 Harness，再从本仓库根目录安装四个技能。每个技能都要保留完整目录，例如 `<技能目录>/note/SKILL.md` 与同级的 `outlines/`、`scripts/`。只复制入口文件会丢失模板和工具。

### 1. 选择安装位置

个人级适合跨项目复用，项目级只放在要使用技能的目标项目内。表中的项目路径均相对于**目标项目根目录**。点击平台名查看对应文档。

| Harness | 个人级目录 | 项目级目录 |
|---|---|---|
| [DeepSeek Harness（DSH）](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md) | `~/.dsh/skills` | `.dsh/skills` |
| [华为云码道 CodeArts（CLI）](https://support.huaweicloud.com/usermanual-cli/华为云码道（CodeArts）代码智能体%20用户指南-pdf.pdf#page=38) | `~/.codeartsdoer/skills` | `.codeartsdoer/skills` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills` | `.claude/skills` |
| [Codex](scripts/install-skills.ps1) | `~/.codex/skills` | `.agents/skills` |

> 同一项目使用多个 Harness 时，DSH 也能读取 `.agents/skills`。已有共享安装时无需重复复制。若存在同名 `chat`，先检查其来源和作用域，避免覆盖或误调用。

### 2. Windows · 目录联接

在 PowerShell 中**只选一条** `$dest` 赋值语句。以下默认选择 DSH，其他平台取消对应行的注释即可。

```powershell
$dest = Join-Path $HOME '.dsh/skills'             # DSH
# $dest = Join-Path $HOME '.codeartsdoer/skills'   # CodeArts
# $dest = Join-Path $HOME '.claude/skills'         # Claude Code
# $dest = Join-Path $HOME '.codex/skills'          # Codex
# $dest = 'D:\Projects\my-app\.codeartsdoer\skills'  # CodeArts 项目级示例

./scripts/install-skills.ps1 -SkillsRoot $dest -WhatIf
./scripts/install-skills.ps1 -SkillsRoot $dest
```

省略 `-SkillsRoot` 时脚本使用 `$CODEX_HOME/skills`，未设置时使用 `~/.codex/skills`。重复运行会跳过已指向本仓库的联接，保留冲突项并报告名称。联接依赖本仓库路径，修改源文件后无需重新复制。若宿主不扫描联接，可以使用下面的完整目录复制方式。

### 3. macOS / Linux · 复制安装

将第一行换成上表对应的目录。使用个人目录时保留 `$HOME`，项目级安装使用绝对路径。

```sh
dest="$HOME/.dsh/skills"
mkdir -p "$dest" && for name in chat note note-reading note-draw; do
  if [ -e "$dest/$name" ] || [ -L "$dest/$name" ]; then
    printf '已存在，跳过 %s\n' "$dest/$name"
    continue
  fi
  cp -R "skills/$name" "$dest/"
done
```

复制安装后，仓库更新不会自动同步。也可在 Windows 文件管理器中将 [skills/](skills/) 下的四个子目录直接复制到目标技能目录，遇到同名目录先核对，勿合并覆盖。

### 4. 验证安装

重新打开目标项目或新建会话，检查技能列表中是否出现 `chat`、`note`、`note-reading` 和 `note-draw`。在 DSH 或 CodeArts 中可先用下方的自然语言示例测试，确认宿主选中了预期技能。Claude Code 可输入 `/note`，Codex 可输入 `$note`。若技能缺失，检查是否多套了一层 `skills/`，以及项目是否启用了对应技能。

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

### 绘制算法原理图

```text
使用 note-draw 画 CUDA GEMM 工程实现。M 分成 [64,32]，N 分成 [64,48]，
K 分成 [32,16,32]，追踪最后一个输出块，展示线程分工和双缓冲。
```

也可以让 note 在学习笔记中配图。独立运行需要 NumPy、Matplotlib、Pillow 和中文字体（如微软雅黑或 Noto Sans CJK SC）。仅使用原有笔记功能时无需安装绘图依赖。内置 32 个[案例](skills/note-draw/references/atlas.md)，可直接编辑 Python 和组合组件。GPU 图基于 CPU 计算的教学示例。

```powershell
python -m pip install -r skills/note-draw/scripts/requirements.txt
python -B -X utf8 skills/note-draw/scripts/draw.py gpu01 --out figures/gemm
python -B -X utf8 skills/note-draw/scripts/draw.py ai04 --out figures/flash --proof figures/flash/proof
```

[绘图验收与复现](docs/note-draw.md)

### 笔记写到哪里？

默认写入被分析项目的 `.note/`。AI 源码的一个学习主题可在单篇展开 1–3 个紧密相关的子模块，各用 4.3 节下一个四级标题。大型仓库或模块可按职责和数据流拆成多篇，放在 `.note/src/` 下的项目或主题目录中，通过 [总览](skills/note/outlines/repo-overview.md) 连接直达笔记和子系统索引。确认目录树和各篇大纲后开始写入。

| 材料 | AI | 传统算法 | 默认目录 |
|---|---|---|---|
| 论文 | [方法与实验](skills/note/outlines/ai-paper.md) | [证明与复杂度](skills/note/outlines/algo-paper.md) | `.note/paper/` |
| 源码 | [模块架构、前向计算与验证](skills/note/outlines/ai-src.md) | [实现与边界测试](skills/note/outlines/algo-src.md) | `.note/src/` |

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

[工具手册](skills/note/references/tools.md) · [架构笔记示例](docs/examples/smollm2-architecture.md) · [图表规则](skills/note/rules/diagrams.md)

<a id="dev"></a>
## 开发与测试

| 目录 | 内容 |
|---|---|
| [skills/](skills/) | 四个技能及其工作流、模板、规则和工具 |
| [scripts/](scripts/) | 用户级技能安装和版本检查脚本 |
| [tests/](tests/) | 自动化测试、轻量样本与行为验收用例 |
| [docs/](docs/) | 设计方案、示例和项目视觉素材 |
| [changelog/](changelog/) | 技能版本记录及更新清单 |

推荐 Python 3.11+。笔记校验需要 PyYAML，完整测试还需要 PyTorch、绘图依赖和中文字体。已有兼容环境时可直接运行测试。

```powershell
python -m pip install -r skills/note/scripts/requirements.txt -r skills/note-draw/scripts/requirements.txt
# 按需安装模型分析与交互查看依赖
python -m pip install -r skills/note/scripts/requirements-model.txt
python -B -X utf8 scripts/check_note_release.py
python -B -m unittest discover -s tests -v
```

本地模型、论文、外部源码和历史归档分别放在 `tests/resources/` 的 `models/`、`papers/`、`src/`、`archive/` 下。测试运行时以 `tests/workspace/` 为目标工作区。这两个本地目录均由 Git 忽略，首次使用时按需创建。

[行为验收与已知限制](tests/cases/acceptance.md) · [技能设计与实施计划](docs/note-ai-skills-plan.md)
