# 可运行参考案例

`note_draw_examples/` 保存算法计算、教学参数、布局及案例注册表。通过 `../scripts/draw.py` 运行已登记案例。案例可用于复现和借鉴局部画法，新主题在目标项目中保存重绘脚本，无需加入注册表。通用组件与导入方法见 [绘制与校验](../references/drawing.md)。

## 参数适用范围

| 案例 | 参数与假设 | 改绘时核对 |
|---|---|---|
| `numeric.py` | 固定小矩阵与教学问题，包含逻辑串行 GEMM 循环顺序示例 | 矩阵维度、数值、分块与驻留对象，串行顺序不代表 GPU 调度 |
| `geometry.py` | 固定二维、三维几何场景与数值 | 坐标、单位、投影、退化情况及遮挡 |
| `gpu.py` 的 `gpu01` | FP32 教学 SIMT GEMM，CTA 容量 64×64×32，blockDim 为 16×16，每线程 4×4 累加器，两组共享缓冲 | `--spec` 仅调整容量内的 M/N/K 分块及 focus。改变容量、线程映射或流水线需重写对应计算与布局 |
| `gpu.py` 的其他案例 | 各自固定的 Tensor Core 层级、共享内存归约或 bank 模型 | 指令形状、warp 分工、数据类型、bank 宽度与目标硬件 |
| `note_draw_examples/flash_attention.py` | 工程图默认 N=256、d=128、Br=Bc=64、Bk=Bv=32；非因果前向块级调度。另提供 CPU online/dense/backward 参考函数 | 参数化函数便于数值校核，但图布局只针对默认参数。前后向、掩码、状态生命周期和真实硬件映射需依据目标实现核对 |
| `systems.py` | 卷积、多头注意力、RoPE、分页缓存、树图及分布式计算的独立教学场景 | 各函数中的尺寸、索引、数据布局与执行假设 |

这些案例在 CPU 上核算教学过程，不提供 GPU 性能测量。历史案例展示的是特定关系，改绘时按 [矩阵与循环绘图约定](../references/conventions.md) 检查目标主图，不能直接把旧布局视为新任务的验收结果。

## FlashAttention 案例

工程请求优先参考 [flash_attention.py](flash_attention.py)，不要只运行 `ai04` 概览图。该案例提供严格对齐的 Q/Kᵀ/S/V/O 主图、存储与状态图、独立 `pseudocode.md`、数值校核报告和项目内重绘入口。图中不放完整伪代码，编号与文档对应。

```powershell
python -B -X utf8 <本技能绝对路径>/examples/note_draw_examples/flash_attention.py --out <目标项目绝对路径>/figures/flash-attention
```

### 工程案例的适用范围

- 依据 FA2 前向在线状态更新，采用 Q 行块并行、KV 块串行。k 归约和 w 输出列循环是为了讲清分块而展开的同层先后步骤，不代表实际库的指令调度。
- 默认 N=256、d=128、Br=Bc=64、Bk=Bv=32，非因果、单头、无 dropout。CLI 固定这一配置；`Config` 支持正整数维度和分块容量，用于 CPU 校核。图中高亮与排版针对默认配置，更换配置后需调整高亮、重新核对排版，不能把计算函数可接受的参数范围当成布局适用范围。
- 示例选择 FP32、同步协作加载、单缓冲、Q/K/V/E 四个独立共享区。共享容量 64 KiB/CTA，不含 padding 与归约 scratch；U/S 是寄存器分布的逻辑状态，不由容量公式推断寄存器占用或硬件可运行性。CPU 用 float64 校核，不模拟 GPU 舍入和同步。
- 生成时同时验证默认配置和 N=11,d=7 的非整除尾块。`--force` 才覆盖同名输出；重绘入口依赖本机安装的技能。用户提供实际内核、掩码或其他版本时，按其材料在项目内改绘，不直接套用本例。

### 概览案例与专属检查

工程前向按 Q 行块维护状态，依次扫描 KV 块。CPU backward 参考按 KV 块遍历并累加 dQ、dK、dV。循环顺序、Q 驻留和 K/V 替换属于工程教学实现，实际共享内存与寄存器映射需依据目标代码重新确定。矩阵乘法归约轴与 KV 扫描轴应分别标注，避免用同一个 K 名称混淆。

核对 [FlashAttention-2 算法 1、2 和图 2、3](https://arxiv.org/pdf/2307.08691) 中的前后向分工、跨块在线归一化、掩码与反向 dQ 合并。GEMM 分层与流水线可参考 [CUTLASS](https://docs.nvidia.com/cutlass/latest/media/docs/cpp/efficient_gemm.html)。这些来源用于对应案例，不构成其他算法的固定执行方案。

任何 FlashAttention 工程版本至少说明：QK 归约与 KV 扫描的区别、分数块何时完整、在线最大值与分母的更新、旧 U 的重缩放、E 与归一化 P 的区别、最终 O/LSE 写回，以及状态和缓冲的生命周期。不要把参考图中的“三次 GEMM”、固定 d 阈值或共享内存表达式直接当成算法定义。

## 库外主题

例如 MoE，应从用户材料确定路由、token 分组、专家计算与输出合并，再编写项目内脚本。可复用矩阵、分块、箭头和页面组件。`Plan` 仅在需要表达 GEMM 块关系时使用，不能用其三重循环替代整个 MoE 执行结构。路由策略、容量、通信和并行关系由目标材料决定，未知部分标为假设。

## 导入迁移

原 `note_draw.attention`、`note_draw.gpu`、`note_draw.numeric`、`note_draw.geometry`、`note_draw.systems` 改从 `note_draw_examples` 导入，需要将技能的 `scripts` 和 `examples` 加入 Python 搜索路径。`Partition`、`Plan`、`stages` 改从 `note_draw_planning` 导入。`scripts/draw.py` 的案例编号和命令参数保持不变。
