# 参考图索引

各案例的参数、容量和算法版本适用范围见 [案例说明](../examples/README.md)。矩阵对齐与循环编号遵循 [通用约定](conventions.md)。

“绘制工程 FlashAttention 原理图”使用 [工程案例](../examples/note_draw_examples/flash_attention.py) 借鉴矩阵对齐、循环编号、存储图和独立 Markdown 伪代码；其参数范围见 [案例说明](../examples/README.md#flashattention-案例)。下表 `ai04` 是分主题概览，不能单独作为工程交付的验收样例。

按读者要辨认的关系选择参考案例。具体算法、教学参数和布局保存在 `examples/note_draw_examples/`，用于借鉴和复现。新主题按用户材料编写项目内脚本，无需加入案例注册表。通用组件与可选规划辅助代码见 [绘制与校验](drawing.md)。参考 [Matplotlib Skill](https://github.com/tvhahn/matplotlib-skill) 的案例、重绘和缩图复核方法，所有图使用本项目的计算和绘图代码。

以下为 Bash 示例。先将 `DRAW` 指向本技能根目录，`PROJECT` 指向目标项目根目录，两者使用绝对路径。脚本从技能根目录读取，输入、输出与校样均按目标项目定位。案例有多页时使用相同编号和不同页码。内置配置与用户材料不一致时改绘。

```sh
: "${DRAW:?请设置绘图技能根目录}" "${PROJECT:?请设置目标项目根目录}"
python -B -X utf8 "$DRAW/scripts/draw.py" ai04 --out "$PROJECT/figures/fa2" --proof "$PROJECT/.cache/figures/fa2"
python -B -X utf8 "$DRAW/scripts/draw.py" gpu01 --spec "$PROJECT/plan.json" --out "$PROJECT/figures/gemm" --formats svg png pdf
python -B -X utf8 "$DRAW/scripts/draw.py" la03 --out "$PROJECT/.note/assets/src/lu" --prefix fig-2- --formats svg --relative-to "$PROJECT/.note/src/lu.md" --proof "$PROJECT/.note/.cache/src/lu"
```

`scripts/draw.py` 是案例命令入口，注册表、参数解析与渲染逻辑在 [render.py](../examples/note_draw_examples/render.py)。最后一条展示已确认的笔记资产模式。标准输出为图片 Markdown，补写来源、依据、简化范围和图注。程序不会修改笔记。已有同名文件会报错，明确允许更新时可加 `--force`。以 `all` 代替编号可批量出图。

| 编号 | 取用技巧 | 脚本 |
|---|---|---|
| la01 … la05 | 行列点积、分块与三种循环顺序、主元 LU 与 Schur 补、Householder QR、SVD | [numeric.py](../examples/note_draw_examples/numeric.py) |
| nm01 … nm04 | 牛顿切线、最速下降与共轭梯度、数值积分、网格对应稀疏矩阵 | [numeric.py](../examples/note_draw_examples/numeric.py) |
| cg01 … cg05 | 线段、凸包、Delaunay 与 Voronoi 对偶、裁剪、多边形内外判定 | [geometry.py](../examples/note_draw_examples/geometry.py) |
| 3d01 … 3d05 | 射线三角形、AABB、折射截面、刚体变换、BVH | [geometry.py](../examples/note_draw_examples/geometry.py) |
| gpu01 … gpu04 | 非均匀 SIMT、Tensor Core 层级、并行归约、bank 冲突 | [gpu.py](../examples/note_draw_examples/gpu.py) |
| ai01 … ai03、ai05 | 卷积、多头注意力、RoPE、分页 KV 缓存 | [systems.py](../examples/note_draw_examples/systems.py) |
| ai04 | FA2 的 HBM、分块、CTA、片上数据流、数值更新、Warp 对比、因果掩码与反向 | [flash_attention.py](../examples/note_draw_examples/flash_attention.py) |
| ds01、ds02、dc01、dc02 | KD 树、Dijkstra 队列、环形归约、张量并行 | [systems.py](../examples/note_draw_examples/systems.py) |

`plan.json` 示例。各数组为实际区间长度，focus 为从 0 开始的 [行块,列块]，默认最后一块。

```json
{"m":[64,32],"n":[64,48],"k":[32,16,32],"focus":[1,1]}
```

gpu01 的物理上限是 64 × 64 × 32。超出容量需重设内核线程和加载映射；完整展开过密时抽取代表块，图中保留全局偏移和省略区间。底层 Partition 支持任意正整数分块。使用 CPU 稠密对照校验数值，性能、指令选择和实际并发程度需另行测量。

- 通用组件参考 [绘制与校验](drawing.md)。
