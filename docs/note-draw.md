# 绘图验收与复现

在仓库根目录按 [README](../README.md#dev) 准备绘图依赖。先运行绘图测试，再用 [参考图索引](../skills/note-draw/references/atlas.md) 选择案例。以下 PowerShell 示例将输出放入独立的测试目录，重复执行不会覆盖上一次的成图。

技能中的代码分为三个目录。`scripts/note_draw/` 提供通用绘图组件，`scripts/note_draw/` 提供通用绘图和分块组件，`examples/note_draw_examples/` 保存图集案例及其 GEMM、双缓冲辅助代码，`examples/engineering/` 保存完整工程案例。路径均相对于 `skills/note-draw/`。`scripts/draw.py` 保留为图集命令入口，独立案例使用其说明中的入口。新主题在目标项目中编写脚本，无需向图集注册。

```powershell
python -B -X utf8 -m unittest discover -s tests/unit -p test_draw.py -v
$draw = (Resolve-Path skills/note-draw/scripts/draw.py).Path
$root = Join-Path (Get-Location).Path ("tests/workspace/draw-" + [guid]::NewGuid().ToString("N"))
python -B -X utf8 $draw la02 --out "$root/figures/blocks" --proof "$root/.cache/figures/blocks"
```

1. 笔记插图放在 `.note/assets/figures/<主题>/`，校样放在 `.note/.cache/figures/<主题>/`。独立索图使用项目根目录 `figures/<主题>/` 和 `.cache/figures/<主题>/`。打开 SVG、PNG 与校样，核对块边界、配对方向、数字、图例及文字遮挡。按最终嵌入宽度再看一次。
2. 选择一个输出块，沿图追踪所需的输入块和累加次序。独立计算结果，检查普通块与边缘块。教学参数需要在图中标明。
   矩阵乘法主图核对共享轴、分块边界和配对归约区间。沿循环层级编号核对包含关系、同层先后与并行标识，具体规则见 [通用约定](../skills/note-draw/references/conventions.md)。
3. 在笔记内使用时，先确认成图和缓存路径。用 `--relative-to` 传入实际笔记路径，用 `--prefix` 区分图号，核对输出的 Markdown、图注和来源。脚本只生成资产并输出链接。
4. 保留重绘命令、输入参数、自定义脚本、依赖版本与尚未核实的假设。自动检查无法保证所有连线、遮挡和投影均可读，仍需目检。

更多细节见[绘制与校验](../skills/note-draw/references/drawing.md)和[工程实现图](../skills/note-draw/references/implementation.md)。

## FlashAttention 工程图与独立伪代码

以“绘制工程 FlashAttention 原理图”为独立索图验收输入。没有目标代码时说明采用 FA2 风格块级教学调度；提供代码后按其实际循环与存储重画。验收时应看到对齐的 Q/Kᵀ/S/V/O、循环包含与同层先后、驻留和更新状态、容量说明，以及独立 Markdown 中的完整执行骨架和图文对应。完整伪代码不排进图片。

```powershell
$example = (Resolve-Path skills/note-draw/examples/engineering/flash_attention.py).Path
$out = Join-Path (Get-Location).Path ("tests/workspace/flash-engineering-" + [guid]::NewGuid().ToString("N"))
python -B -X utf8 "$example" --out "$out"
```

输出 `overview.svg/png`、`storage.svg/png`、`pseudocode.md`、`verification.json`、`draw.py` 和两张校样。Markdown 以相对链接嵌入图；本目录的重绘入口依赖技能安装位置，覆盖时显式传 `--force`。示例布局只支持其默认配置，计算函数的参数范围不代表布局可直接泛化。

除数值误差外，核对两个乘法的共享轴、Q/K 的同 k 区间、S/V 的同 j 区间、k 完成后才生成 E、每轮 j 对 U 的缩放次数、E 缓冲复用点与最终写回。容量为该示例的教学分配；未知的线程级映射保留为证据缺口。原参考图片可辅助人工比较信息密度，不是自动测试依赖。

