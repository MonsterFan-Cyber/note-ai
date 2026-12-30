# 案例索引

`note_draw_examples/` 是可由 `scripts/draw.py` 运行的图集，覆盖数值算法、计算几何、GPU 分块、AI 算子和系统主题。图集展示多个局部概念，适合查找画法与复现示例。

| 范围 | 主题 | 入口 |
|---|---|---|
| `la01`–`la05`、`nm01`–`nm04` | 线性代数与数值方法 | [numeric.py](note_draw_examples/numeric.py) |
| `cg01`–`cg05`、`3d01`–`3d05` | 二维与三维计算几何 | [geometry.py](note_draw_examples/geometry.py) |
| `gpu01`–`gpu04` | GEMM 分块、Tensor Core、归约与 bank 冲突 | [gpu.py](note_draw_examples/gpu.py) |
| `ai01`–`ai05` | 卷积、注意力、RoPE、KV 缓存与 FlashAttention | [systems.py](note_draw_examples/systems.py)、[FlashAttention 图集适配](note_draw_examples/flash_attention.py) |
| `ds01`–`ds02`、`dc01`–`dc02` | 数据结构与分布式计算 | [systems.py](note_draw_examples/systems.py) |

运行已登记的图集案例：

```powershell
python -B -X utf8 <技能目录>/scripts/draw.py all --out <项目目录>/figures/note-draw
```

这些案例以 CPU 教学计算与静态布局为主，不代表 GPU 性能测量。绘制矩阵和循环时遵循[通用绘图约定](../references/conventions.md)。

## 工程级案例

完整工程案例与图集分开维护，适用于需要关联图组、独立伪代码和验证报告的任务。

- [FlashAttention 工程案例](engineering/flash_attention.py)：生成对齐矩阵主图、存储状态图、`pseudocode.md`、数值校核报告和重绘入口。默认教学配置与假设见[工程案例说明](engineering/README.md)。

## 新主题

新算法直接在目标项目中编写重绘脚本，复用 `note_draw` 组件即可，无需加入图集注册表。GEMM 专用 `Plan` 和双缓冲 `stages` 是图集支持代码，不是通用绘图 API。
