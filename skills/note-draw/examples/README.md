# 案例索引

`note_draw_examples/` 是可由 `scripts/draw.py` 运行的图集，覆盖数值算法、计算几何、GPU 分块、AI 算子和系统主题。图集展示多个局部概念，适合查找画法与复现示例。**本文件是案例编号与源文件的唯一索引，其他文档引用案例时以此表为准。**

## 图集案例

| 编号 | 主题 | 脚本 |
|---|---|---|
| `la01`–`la05` | 行列点积、分块与三种循环顺序、主元 LU 与 Schur 补、Householder QR、SVD | [numeric.py](note_draw_examples/numeric.py) |
| `nm01`–`nm04` | 牛顿切线、最速下降与共轭梯度、数值积分、网格对应稀疏矩阵 | [numeric.py](note_draw_examples/numeric.py) |
| `cg01`–`cg05` | 线段、凸包、Delaunay 与 Voronoi 对偶、裁剪、多边形内外判定 | [geometry.py](note_draw_examples/geometry.py) |
| `3d01`–`3d05` | 射线三角形、AABB、折射截面、刚体变换、BVH | [geometry.py](note_draw_examples/geometry.py) |
| `gpu01`–`gpu04` | 非均匀 SIMT、Tensor Core 层级、并行归约、bank 冲突 | [gpu.py](note_draw_examples/gpu.py) |
| `ai01`–`ai03`、`ai05` | 卷积、多头注意力、RoPE、分页 KV 缓存 | [systems.py](note_draw_examples/systems.py) |
| `ai04` | FA2 的 HBM、分块、CTA、片上数据流、数值更新、Warp 对比、因果掩码与反向 | [engineering/flash_attention.py](engineering/flash_attention.py) |
| `ds01`、`ds02`、`dc01`、`dc02` | KD 树、Dijkstra 队列、环形归约、张量并行 | [systems.py](note_draw_examples/systems.py) |

运行已登记的图集案例：

```powershell
python -B -X utf8 <技能目录>/scripts/draw.py all --out <项目目录>/figures/note-draw
```

这些案例以 CPU 教学计算与静态布局为主，不代表 GPU 性能测量。绘制矩阵和循环时遵循[通用绘图约定](../references/conventions.md)。

## 工程级案例

完整工程案例与图集分开维护，适用于需要关联图组、独立伪代码和验证报告的任务。

- [FlashAttention 工程案例](engineering/flash_attention.py)：生成对齐矩阵主图、存储状态图、`pseudocode.md`、数值校核报告和重绘入口。默认教学配置与假设见[工程案例说明](engineering/README.md)。
- `ai04` 的图集页（overview 与 storage）由 [note_draw_examples/flash_attention.py](note_draw_examples/flash_attention.py) 转发到上述工程案例；图集入口只复用其绘图，独立的工程交付仍使用 `engineering/flash_attention.py`。

## 新主题

新算法直接在目标项目中编写重绘脚本，复用 `note_draw` 组件即可，无需加入图集注册表。GEMM 专用 `Plan` 和双缓冲 `stages` 是图集支持代码，不是通用绘图 API。
