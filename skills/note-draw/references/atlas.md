# 参考图索引

按读者要辨认的关系选择脚本。参考 [Matplotlib Skill](https://github.com/tvhahn/matplotlib-skill) 的案例、重绘和缩图复核方法，所有图使用本项目的计算和绘图代码。

所有命令从本技能目录运行。案例有多页时使用相同编号和不同页码。先核对源材料，内置配置与用户材料不一致时改绘。

```sh
python -B -X utf8 scripts/draw.py ai04 --out figures/fa2 --proof preview
python -B -X utf8 scripts/draw.py gpu01 --spec plan.json --out figures/gemm --formats svg png pdf
python -B -X utf8 scripts/draw.py la03 --out .note/assets/src/lu --prefix fig-2- --formats svg --relative-to .note/src/lu.md --proof .note/.cache/src/lu
```

最后一条展示已确认的笔记资产模式，实际传入项目绝对路径。标准输出为图片 Markdown，补写来源、依据、简化范围和图注。程序不会修改笔记。已有同名文件会报错，明确允许更新时可加 `--force`。以 `all` 代替编号可批量出图。

| 编号 | 取用技巧 | 脚本 |
|---|---|---|
| la01 … la05 | 行列点积、分块与三种循环顺序、主元 LU 与 Schur 补、Householder QR、SVD | [numeric.py](../scripts/note_draw/numeric.py) |
| nm01 … nm04 | 牛顿切线、最速下降与共轭梯度、数值积分、网格对应稀疏矩阵 | [numeric.py](../scripts/note_draw/numeric.py) |
| cg01 … cg05 | 线段、凸包、Delaunay 与 Voronoi 对偶、裁剪、多边形内外判定 | [geometry.py](../scripts/note_draw/geometry.py) |
| 3d01 … 3d05 | 射线三角形、AABB、折射截面、刚体变换、BVH | [geometry.py](../scripts/note_draw/geometry.py) |
| gpu01 … gpu04 | 非均匀 SIMT、Tensor Core 层级、并行归约、bank 冲突 | [gpu.py](../scripts/note_draw/gpu.py) |
| ai01 … ai03、ai05 | 卷积、多头注意力、RoPE、分页 KV 缓存 | [systems.py](../scripts/note_draw/systems.py) |
| ai04 | FA2 的 HBM、分块、CTA、片上数据流、数值更新、Warp 对比、因果掩码与反向 | [attention.py](../scripts/note_draw/attention.py) |
| ds01、ds02、dc01、dc02 | KD 树、Dijkstra 队列、环形归约、张量并行 | [systems.py](../scripts/note_draw/systems.py) |

`plan.json` 示例。各数组为实际区间长度，focus 为从 0 开始的 [行块,列块]，默认最后一块。

```json
{"m":[64,32],"n":[64,48],"k":[32,16,32],"focus":[1,1]}
```

gpu01 的物理上限是 64 × 64 × 32。超出容量需重设内核线程和加载映射；完整展开过密时抽取代表块，图中保留全局偏移和省略区间。底层 Partition 支持任意正整数分块。使用 CPU 稠密对照校验数值，性能、指令选择和实际并发程度需另行测量。

- 通用组件参考 [绘制与校验](drawing.md)。
