# 绘制与校验

用 Python 3.11+，依赖见 `scripts/requirements.txt`。优先复用环境，缺包时用隔离环境。将本技能的 `scripts` 放入 PYTHONPATH，或运行脚本时传入该目录并在导入前加到 sys.path。无需 GPU、SciPy、GUI、网络或服务。

## 代码职责与导入

| 目录 | 职责 | 使用方式 |
|---|---|---|
| `scripts/note_draw/` | 通用图形、矩阵网格、标注、页面、导出与视觉检查 | `from note_draw import Page, matrix, arrow` |
| `scripts/note_draw_planning/` | 正整数分块与区间、GEMM 块索引和循环遍历、双缓冲调度模型 | `from note_draw_planning import Partition, Plan, stages` |
| `examples/` | 具体算法计算、教学参数、成图布局；`note_draw_examples/` 保存原图集和注册表 | 按案例说明使用独立入口或 `scripts/draw.py` 复现 |

绘图组件的网格函数使用辅助包中的 `Partition` 计算边界。辅助包独立于绘图库，二者均不导入案例。`Plan` 只描述 GEMM 的 M/N/K 块关系，`stages` 只描述双缓冲阶段。使用前核对适用性。案例中的线程配置、算法与容量限制属于对应示例。

新主题直接在目标项目中保存重绘脚本，复用前两类代码或原生 Matplotlib。仅需导入案例时，额外将本技能的 `examples` 放入 PYTHONPATH，使用 `note_draw_examples` 包。导入通用组件无需加载案例。

## 最小可运行组合

矩阵乘法主图与循环过程按 [矩阵与循环绘图约定](conventions.md) 组织。下例仅展示组件调用和导出。

```python
from pathlib import Path
from note_draw import Page, matrix, MINT, SOFT
import numpy as np

a = np.arange(6).reshape(2, 3)
p = Page("LA   /   TRANSPOSE", "转置把第 2 行映射到第 2 列", "示例矩阵，浅绿为同一组数", cols=2)
matrix(p.panel(0, "A", "2 × 3"), a, lambda i,j: MINT if i==1 else SOFT)
matrix(p.panel(1, "Aᵀ", "3 × 2"), a.T, lambda i,j: MINT if j==1 else SOFT)
np.testing.assert_equal(a[1], a.T[:,1])
root = Path.cwd().resolve()  # 从目标项目根目录运行
p.save(root / "figures/transpose/transpose", formats=("svg","png"), proof=root / ".cache/figures/transpose")
```

- `Page(key,title,subtitle,rows=1,cols=1,height=None)` 的 `panel(index,title,foot,three=False,span=1)` 返回普通 Matplotlib Axes，按行从 0 编号。`p.fig` 可加跨图连线、插图和图例。`space(ax,(xmin,xmax),(ymin,ymax),equal=True)` 设置坐标。几何图保持等比例，三维用 `ax.set_box_aspect` 对应真实轴跨度，检查正交投影和被遮挡的交点，必要时补剖面。
- `matrix(ax,data,fill=None,fmt="g",size=13)` 和 `tiles(ax,rows,cols,fill,txt)` 返回 (行,列) 到中心坐标的字典，向下为正，rows 和 cols 为各段实际尺寸，fill 与 txt 接收 (i,j)。过密时汇总或抽出细节，禁止把巨大矩阵逐元素展开。`box(ax,x,y,w,h,fill,edge,text)`、`label(ax,x,y,text,color,size)`、`path(ax,points,color)`、`arrow(ax,start,end,color,curve)` 使用数据坐标。直接读 [canvas.py](../scripts/note_draw/canvas.py) 查完整参数。
- 用推导出的数据生成形状、坐标、数字和标签。核对独立参考值、守恒量、退化情况。公式用 MathText，中文和含美元符号的 MathText 分到独立文本对象，避免字体回退导致汉字静默丢失。中文缺字时使用系统已有的中文字体，或提供可用字体并重启 Python。未经同意不擅改图中文字语言。
- `save` 接收无扩展名路径，审查文字边界、标签碰撞和纯色背景对比度。字体缺字、重叠时先修图。细小标记或密集注释优先拆图。`proof` 可选，生成 420 px 宽预览、灰度及红绿混淆近似图。它们只辅助目检，不代表无障碍合规。人工核对高亮、数字、线条与文字相交、跨面板一致性和笔记嵌入宽度。复杂背景、三维遮挡和原生刻度等需要单独检查。
- SVG 默认转路径以保持字形，需可编辑文字时显式调整字体选项并在目标环境检查。自定义脚本相对自身定位数据，固定随机种子，保留运行参数与库版本。

工程图的独立伪代码、存储清单、图文对应和验收见 [工程图与伪代码](implementation.md)。通用组件无需内置算法模板；[FlashAttention 工程案例](../examples/note_draw_examples/flash_attention.py) 展示组合方式，计算参数与布局适用范围由案例单独说明。
