"""FA2-style block-level teaching schedule: aligned figures and separate pseudocode.

Run with --out <project directory>. This is a CPU-verified example, not a GPU kernel.
The k/w subloops and the buffer allocation are choices of this example.

Sections:
  1. Config / loops / shared_buffers / tiled_forward: the teaching schedule.
  2. dense / online / backward: CPU reference implementations used by the unit
     tests and numerical checks; they are not part of the figure layout.
  3. overview / storage / markdown / main: figure rendering and the export.
"""
import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import platform
import sys
import tempfile

import matplotlib
import numpy as np

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))
from note_draw import Page, arrow, box, label, space, INK, BLUE, TEAL, RED, GOLD, SOFT, MINT, SAND, SKY


@dataclass(frozen=True)
class Config:
    n: int = 256
    d: int = 128
    br: int = 64
    bc: int = 64
    bk: int = 32
    bv: int = 32

    def __post_init__(self):
        if any(type(x) is not int or x <= 0 for x in asdict(self).values()):
            raise ValueError("dimensions and tile capacities must be positive integers")


def ranges(n, step):
    return tuple((a, min(a + step, n)) for a in range(0, n, step))


def loops(c):
    # Loop contract shared by the Markdown and the exported verification record.
    return (
        ("1", "i", c.n, c.br, "parallel CTA"),
        ("1.1", "j", c.n, c.bc, "serial"),
        ("1.1.1", "k", c.d, c.bk, "serial reduction"),
        ("1.1.2", "w", c.d, c.bv, "serial output columns"),
    )


def shared_buffers(c):
    # Conservative separate FP32 buffers; K and V are not aliased.
    return {"Q": c.br*c.d*4, "K": c.bc*c.bk*4,
            "V": c.bc*c.bv*4, "E": c.br*c.bc*4}


def tiled_forward(q, k, v, c):
    """Float64 CPU execution of the documented noncausal schedule, with a trace."""
    if any(np.shape(x) != (c.n, c.d) for x in (q, k, v)):
        raise ValueError("Q, K and V must each have shape (N,d)")
    q, k, v = (np.asarray(x, dtype=np.float64) for x in (q, k, v))
    if not all(np.isfinite(x).all() for x in (q, k, v)):
        raise ValueError("finite inputs required")
    out = np.empty_like(q)
    lse = np.empty(c.n)
    trace = []
    for i, ie in ranges(c.n, c.br):
        qi = q[i:ie]
        m = np.full(ie-i, -np.inf)
        ell = np.zeros(ie-i)
        u = np.zeros((ie-i, c.d))
        for j, je in ranges(c.n, c.bc):
            s = np.zeros((ie-i, je-j))
            for a, ae in ranges(c.d, c.bk):
                s += qi[:, a:ae] @ k[j:je, a:ae].T
            s /= np.sqrt(c.d)
            new = np.maximum(m, s.max(axis=1))
            alpha = np.exp(m-new)
            e = np.exp(s-new[:, None])
            ell = alpha*ell + e.sum(axis=1)
            for w, we in ranges(c.d, c.bv):
                u[:, w:we] = alpha[:, None]*u[:, w:we] + e @ v[j:je, w:we]
            m = new
            trace.append(dict(i=(i, ie), j=(j, je), k=ranges(c.d, c.bk),
                              w=ranges(c.d, c.bv), m=m.copy(), ell=ell.copy(), u=u.copy()))
        out[i:ie] = u/ell[:, None]
        lse[i:ie] = m+np.log(ell)
    return out, lse, trace


# --- CPU reference implementations (used by the unit tests and numerical checks) ---
def dense(q, k, v, causal=False):
    scores = q @ k.T/np.sqrt(q.shape[1])
    if causal:
        scores[np.triu_indices(len(q),1)] = -np.inf
    probs = np.exp(scores-scores.max(axis=1,keepdims=True))
    probs /= probs.sum(axis=1,keepdims=True)
    return probs@v, probs


def online(q, k, v, br, bc, causal=False):
    """CPU reference for square self-attention, starting at key zero."""
    n,d = q.shape
    out = np.zeros_like(q,dtype=float)
    lse = np.zeros((n,1))
    trace = []
    for a in range(0,n,br):
        ix = slice(a,a+br)
        m = np.full((len(q[ix]),1),-np.inf)
        ell = np.zeros_like(m)
        acc = np.zeros_like(out[ix])
        for b in range(0,n,bc):
            if causal and b>=a+len(m): break
            j = slice(b,b+bc)
            scores = q[ix]@k[j].T/np.sqrt(d)
            if causal:
                scores[np.arange(a,a+len(m))[:,None]<np.arange(b,b+len(k[j]))] = -np.inf
            new = np.maximum(m,scores.max(axis=1,keepdims=True))
            alpha = np.exp(m-new)
            e = np.exp(scores-new)
            acc = alpha*acc+e@v[j]
            ell = alpha*ell+e.sum(axis=1,keepdims=True)
            m = new
            trace.append((a,b,m.copy(),ell.copy(),acc.copy(),alpha.copy()))
        out[ix] = acc/ell
        lse[ix] = m+np.log(ell)
    return out,lse,trace


def backward(q,k,v,o,lse,do,br,bc,causal=False):
    n,d = q.shape
    dq,dk,dv = np.zeros((3,n,d))
    for b in range(0,n,bc):
        j = slice(b,b+bc)
        for a in range(0,n,br):
            i = slice(a,a+br)
            scores = q[i]@k[j].T/np.sqrt(d)
            if causal:
                scores[np.arange(n)[i,None]<np.arange(n)[j]] = -np.inf
            probs = np.exp(scores-lse[i])
            ds = probs*(do[i]@v[j].T-(o[i]*do[i]).sum(1,keepdims=True))/np.sqrt(d)
            dv[j] += probs.T@do[i]
            dk[j] += ds.T@q[i]
            dq[i] += ds@k[j]
    return dq,dk,dv


def verify(c):
    rng = np.random.default_rng(20261230)
    q, k, v = rng.normal(size=(3, c.n, c.d))
    actual, lse, trace = tiled_forward(q, k, v, c)
    scores = q @ k.T/np.sqrt(c.d)
    maximum = scores.max(axis=1)
    e = np.exp(scores-maximum[:, None])
    expected = (e/e.sum(axis=1, keepdims=True)) @ v
    expected_lse = maximum+np.log(e.sum(axis=1))
    np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-11)
    np.testing.assert_allclose(lse, expected_lse, rtol=1e-11, atol=1e-11)
    return {"config": asdict(c), "seed": 20261230, "cpu_dtype": "float64",
            "max_output_error": float(np.max(np.abs(actual-expected))),
            "max_lse_error": float(np.max(np.abs(lse-expected_lse))),
            "kv_updates": len(trace), "loops": loops(c), "shared_bytes": shared_buffers(c)}


def geometry(c):
    """(x,y,width,height), y downward; shared axes derive from the same N,d."""
    unit = 8/c.n
    n, d = c.n*unit, c.d*unit
    sx, sy, gap = d+3, n+1, 1
    return unit, {
        "Q": (2, sy, d, n), "KT": (sx, sy-gap-d, n, d),
        "S": (sx, sy, n, n), "V": (sx+n+2, sy-gap-n, d, n),
        "O": (sx+n+2, sy, d, n),
    }


def overview(c):
    p = Page("AI 04 / FLASHATTENTION ENGINEERING / 01", "对齐矩阵，沿编号还原块级执行",
             f"FA2 风格前向教学调度 · N={c.n}, d={c.d} · Br={c.br}, Bc={c.bc}, Bk={c.bk}, Bv={c.bv} · 非因果、无 dropout", height=12)
    ax = p.panel(title="Q × Kᵀ → S → 在线状态更新 → E × V → U → O",
                 foot="同编号 = 同一循环；i 为并行分工；k 完成后更新在线状态，再执行同层 w。完整伪代码见 pseudocode.md")
    unit, frames = geometry(c)
    focus = dict(i=c.br, j=2*c.bc, k=c.bk, w=c.bv)
    colors = {"Q": SOFT, "KT": SOFT, "S": "white", "V": SOFT, "O": SOFT}
    row_edges = {"Q": c.br, "KT": c.bk, "S": c.br, "V": c.bc, "O": c.br}
    col_edges = {"Q": c.bk, "KT": c.bc, "S": c.bc, "V": c.bv, "O": c.bv}
    shapes = {"Q": (c.n,c.d), "KT": (c.d,c.n), "S": (c.n,c.n), "V": (c.n,c.d), "O": (c.n,c.d)}
    titles = {"Q": "Q · N × d", "KT": "Kᵀ · d × N", "S": "S / E · N × N", "V": "V · N × d", "O": "O · N × d"}
    for name, (x,y,w,h) in frames.items():
        box(ax,x,y,w,h,colors[name],INK,lw=1.5,linestyle="--" if name=="S" else "-")
        nr,nc = shapes[name]
        for a,_ in ranges(nr,row_edges[name]):
            if a: ax.plot([x,x+w],[y+a*unit]*2,color="#c3ced7",lw=.6)
        for a,_ in ranges(nc,col_edges[name]):
            if a: ax.plot([x+a*unit]*2,[y,y+h],color="#c3ced7",lw=.6)
        label(ax,x+w/2,y+h+.42,titles[name],size=11)

    def shade(name, r0,r1,c0,c1,color,text=None):
        x,y,_,_ = frames[name]
        box(ax,x+c0*unit,y+r0*unit,(c1-c0)*unit,(r1-r0)*unit,color,INK,text,size=10,lw=.8)

    i,j,k,w = (focus[s] for s in "ijkw")
    shade("Q",i,i+c.br,0,c.d,MINT)
    shade("Q",i,i+c.br,k,k+c.bk,SKY,"Qᵢ,ₖ")
    shade("KT",0,c.d,j,j+c.bc,SAND)
    shade("KT",k,k+c.bk,j,j+c.bc,SKY,"Kᵀₖ,ⱼ")
    shade("S",i,i+c.br,j,j+c.bc,SAND,"Sᵢⱼ → Eᵢⱼ")
    shade("V",j,j+c.bc,0,c.d,SAND)
    shade("V",j,j+c.bc,w,w+c.bv,SKY,"V[j,w]")
    shade("O",i,i+c.br,0,c.d,MINT)
    shade("O",i,i+c.br,w,w+c.bv,SKY,"U[i,w]")
    qx,qy,qw,qh = frames["Q"]
    sx,sy,sw,sh = frames["S"]
    tx,ty,tw,th = frames["KT"]
    vx,vy,vw,vh = frames["V"]
    ox,oy,ow,oh = frames["O"]
    # Guides use shared row/column coordinates, rather than independently placed panels.
    for r in (i,i+c.br):
        yy = sy+r*unit
        ax.plot([qx,ox+ow],[yy,yy],"--",color=TEAL,lw=.8,zorder=4)
    for b in (j,j+c.bc):
        xx = sx+b*unit
        ax.plot([xx,xx],[ty,sy+sh],"--",color=GOLD,lw=.8,zorder=4)

    arrow(ax,(tx,ty-.55),(tx+tw,ty-.55),RED)
    label(ax,tx+tw/2,ty-1.0,"1.1 j →  [0,N), +Bc",RED,11)
    arrow(ax,(vx+vw+.65,vy),(vx+vw+.65,vy+vh),RED)
    label(ax,vx+vw+1.05,vy+vh/2,"1.1 j  +Bc",RED,10,rotation=90)
    arrow(ax,(qx,qy+qh+1.15),(qx+qw,qy+qh+1.15),BLUE)
    label(ax,qx+qw/2,qy+qh+1.6,"1.1.1 k → [0,d), +Bk",BLUE,10)
    arrow(ax,(tx-.55,ty),(tx-.55,ty+th),BLUE)
    label(ax,tx-.95,ty+th/2,"1.1.1 k  +Bk",BLUE,10,rotation=90)
    for xx,yy,ww in ((vx,vy-.65,vw),(ox,oy+oh+1.15,ow)):
        arrow(ax,(xx,yy),(xx+ww,yy),GOLD)
        label(ax,xx+ww/2,yy-.4 if yy<sy else yy+.45,"1.1.2 w → [0,d), +Bv",GOLD,10)
    ax.plot([qx-.6,qx-.9,qx-.9,qx-.6],[qy,qy,qy+qh,qy+qh],color=TEAL,lw=1.5)
    label(ax,qx-1.3,qy+qh/2,"1 i = blockIdx.x · parallel CTA",TEAL,10,rotation=90)
    label(ax,sx+sw/2,sy+sh+.9,"逻辑范围；仅 Sᵢⱼ / Eᵢⱼ 在片上存在",size=10)
    label(ax,ox+ow/2,oy+oh+.9,"U 跨 j 保留，F 后写 O",size=9.5)
    label(ax,qx+qw/2,qy-.45,"I: Qᵢ 驻留；m=−∞, ℓ=0, U=0",size=9.5)
    arrow(ax,(qx+qw+.3,qy+i*unit),(qx+qw+.3,qy+(i+c.br)*unit),TEAL,arrowstyle="<->")
    label(ax,qx+qw+.65,qy+(i+c.br/2)*unit,"Br",TEAL,9,rotation=90)
    arrow(ax,(tx+j*unit,ty+.18),(tx+(j+c.bc)*unit,ty+.18),TEAL,arrowstyle="<->")
    label(ax,tx+(j+c.bc/2)*unit,ty+.55,"Bc",TEAL,9)
    arrow(ax,(qx+k*unit,qy+(i+c.br)*unit+.3),(qx+(k+c.bk)*unit,qy+(i+c.br)*unit+.3),BLUE,arrowstyle="<->")
    label(ax,qx+(k+c.bk/2)*unit,qy+(i+c.br)*unit+.65,"Bk",BLUE,9)
    arrow(ax,(vx+w*unit,vy+(j+c.bc)*unit+.3),(vx+(w+c.bv)*unit,vy+(j+c.bc)*unit+.3),GOLD,arrowstyle="<->")
    label(ax,vx+(w+c.bv/2)*unit,vy+(j+c.bc)*unit+.65,"Bv",GOLD,9)
    # A compact relationship key, not pseudocode; complete execution lives in Markdown.
    for yy,txt,col in [(0,"1 i · 并行行块分工",TEAL),(1,"└ 1.1 j · 串行扫描 KV",RED),
                       (2,"    1.1.1 k · QK 归约",BLUE),(3,"    A · 在线归一化状态",INK),
                       (4,"    1.1.2 w · 更新 U 列块",GOLD),(5,"j 全部完成 → F · 写回 O / LSE",INK)]:
        label(ax,.4,yy,txt,col,10,ha="left")
    for yy,txt in [(6,"A: m′ = max(m, rowmax(S))"),(6.7,"α = exp(m−m′); E = exp(S−m′)"),
                   (7.4,"ℓ ← αℓ + rowsum(E)")]:
        label(ax,.4,yy,txt,size=9.5,ha="left")
    space(ax,(-.2,vx+vw+1.8),(sy+sh+2.25,-1.9))
    return p


def storage(c):
    p = Page("AI 04 / FLASHATTENTION ENGINEERING / 02", "驻留、替换与跨轮状态分开标明",
             "示例选择：同步协作加载、单缓冲、FP32；资源为容量模型，不代表实际 CUDA 内核的寄存器或占用率", height=10)
    ax = p.panel(title="与主图共用 1 / 1.1 / 1.1.1 / 1.1.2 和 I / A / F",
                 foot="没有指定实际内核：warp / lane、MMA 指令、布局、spill、异步流水线均未映射；完整执行骨架在独立 Markdown")
    space(ax,(-.4,24.4),(16.3,-.8),False)
    for x,w,title in [(0,4.7,"HBM"),(7,7,"共享内存 · 每 CTA"),(16.2,7.8,"寄存器分布状态 · 逻辑容量")]:
        label(ax,x+w/2,-.25,title,BLUE,12)
    for x,w,y,h,text,col in [
        (0,4.7,.7,1.3,"Q / K / V",SOFT),
        (7,7,.7,1.3,"I: Qᵢ · Br × d · 跨 j 驻留",MINT),
        (7,7,3.0,1.3,"1.1.1: Kⱼ,ₖ · Bc × Bk · 每 k 替换",SKY),
        (7,7,5.3,1.3,"A: Eᵢⱼ · Br × Bc · 保留至 w 完成",SAND),
        (7,7,7.6,1.3,"1.1.2: V[j,w] · Bc × Bv · 每 w 替换",SKY),
        (16.2,7.8,.7,1.3,"I: m=−∞, ℓ=0, U=0 · 每 i 初始化",MINT),
        (16.2,7.8,3.0,1.3,"1.1.1: S=0 后沿 k 累加 · Br × Bc",SKY),
        (16.2,7.8,5.3,1.3,"A: m′, α, ℓ′ · 按行归约与广播",SAND),
        (16.2,7.8,7.6,1.3,"1.1.2: U ← αU + E V · 跨 j 保留",MINT),
        (0,4.7,7.6,1.3,"F: Oᵢ 与 LSEᵢ",SKY),
    ]: box(ax,x,y,w,h,col,INK,text,9.5,lw=.8)
    arrow(ax,(4.7,1.35),(7,1.35))
    arrow(ax,(4.7,1.8),(7,3.65),BLUE)
    arrow(ax,(4.7,2.0),(7,8.25),GOLD)
    for y in (3.65,5.95,8.25): arrow(ax,(14,y),(16.2,y))
    arrow(ax,(14,1.35),(16.2,3.3),TEAL)
    arrow(ax,(14,6.3),(16.2,7.85),GOLD)
    arrow(ax,(20,6.6),(20,7.6),RED)
    label(ax,20.45,7.1,"α",RED,10)
    arrow(ax,(18.5,4.3),(13,5.3),RED)
    ax.plot([20.1,20.1,2.35],[8.9,9.3,9.3],color=TEAL,lw=1.8,zorder=5)
    arrow(ax,(2.35,9.3),(2.35,8.9),TEAL)
    label(ax,11.3,9.7,"F: j 扫描全部结束后，O = U / ℓ；LSE = m + log ℓ",size=11)
    label(ax,12,10.7,"同步：加载完成 → 消费；所有消费者完成 → 覆盖同一共享缓冲",RED,11)
    counts = shared_buffers(c)
    formula = "4 × (Br·d + Bc·Bk + Bc·Bv + Br·Bc)"
    label(ax,12,11.8,"共享内存 = Q + K + V + E = "+formula,size=11)
    label(ax,12,12.7," + ".join(f"{name}: {n//1024} KiB" for name,n in counts.items())+
          f" = {sum(counts.values())//1024} KiB / CTA",size=11)
    label(ax,12,13.7,f"寄存器逻辑主体：U {c.br*c.d*4//1024} KiB + S {c.br*c.bc*4//1024} KiB；另有行状态和临时量",size=11)
    label(ax,12,14.7,"K / V 分配独立；未计 padding、归约 scratch、编译器临时量；不据此推断硬件可运行性",size=10)
    label(ax,12,15.6,"S 完成缩放后生成 E；E 未按 ℓ 归一化；α 在每轮 j 对每个 U 列块只施加一次",size=10)
    return p


def flash():
    """Atlas entry point. Detailed source and pseudocode are exported by main()."""
    c = Config()
    yield overview(c)
    yield storage(c)


def markdown(c, report, command):
    loop_table = "\n".join(f"| {num} | {var} | [0,{end}), +{step} | {kind} |"
                            for num,var,end,step,kind in loops(c))
    buffers = shared_buffers(c)
    storage_table = "\n".join(f"| {name} | {size} | 1 |" for name,size in buffers.items())
    return f"""# FlashAttention 工程图与伪代码

## 范围与依据

单头、方形、非因果前向，无 dropout。Q/K/V/O 为 N×d，LSE 为 N。
N={c.n}，d={c.d}，Br={c.br}，Bc={c.bc}，Bk={c.bk}，Bv={c.bv}。
图中容量按 FP32（4 字节）计算；CPU 校核使用 float64，不模拟 FP32 舍入。

在线状态更新依据 [FlashAttention-2 算法 1](https://arxiv.org/pdf/2307.08691)。
这里额外展开 k 归约与 w 输出列循环，选择 Q 行块并行、块内串行扫描 KV 的教学调度；
单缓冲分配、k/w 分块和同步安排是本案例选择，不是所有 FlashAttention 实现的固定方案。
参考材料中的不同循环顺序应另画对比版本，不把它们混入本图。

## 矩阵与遍历

![对齐矩阵、配对分块和循环编号](overview.png)

Q/S/O 共享 query 行轴，Kᵀ/S 共享 key 列轴，V/O 共享输出列轴；
Q 的列与 Kᵀ 的行使用同一 k 区间，S/E 的列与 V 的行使用同一 j 区间。
主图按相同单位比例绘制，高亮 i={c.br}、j={2*c.bc}、k={c.bk}、w={c.bv}。
S/E 的 N×N 外框表示逻辑计算范围，仅当前 Br×Bc 块在片上存在，不分配完整矩阵。
K 原形状 N×d，图中逻辑转置为 d×N，不要求 HBM 中物理转置。

| 编号 | 变量 | 起点范围与步长 | 执行关系 |
|---|---|---|---|
{loop_table}

1 包含 1.1；1.1 包含同层 1.1.1 和 1.1.2。
每轮 j 内先完成全部 k，再执行 A，随后执行全部 w。
i 表示不同 CTA 的并行归属，没有 CTA 之间的先后关系。
I/A/F 是操作标识，循环层级只由数字编号表达。

## 完整执行骨架

以下是块级伪代码，不是可直接编译的 CUDA。`barrier()` 表示该教学布局中的 CTA 同步，
真实实现需按参与线程及 warp 映射展开。所有减法、乘法、除法中的行向量均沿列广播。

```text
[1] parallel_for i in range(0, N, Br):     # 每 CTA 负责一个 Q 行块
    I = [i, min(i+Br,N))                  # 有效 query 行
    [I] load Q[I,:] -> Q_smem             # 一次加载，跨 j 保留
        barrier()                        # Q 对全部消费者可见
        m = -inf[|I|]; ell = 0[|I|]; U = 0[|I|,d]

    [1.1] for j in range(0, N, Bc):       # 串行扫描 KV
        J = [j, min(j+Bc,N))
        S = 0[|I|,|J|]                   # 每轮 j 清零

        [1.1.1] for k in range(0, d, Bk):
            R = [k, min(k+Bk,d))
            load K[J,R] -> K_smem        # 物理容量 Bc×Bk；越界填 0
            barrier()                    # 本轮加载完成
            S += Q_smem[:,R] @ transpose(K_smem[J,R])
            barrier()                    # 所有消费者结束，才允许下一轮覆盖 K

        [A] S *= 1/sqrt(d)               # k 全部完成后缩放
            m_new = maximum(m, rowmax(S))
            alpha = exp(m-m_new)
            E = exp(S-m_new[:,None])     # 尚未按 ell 归一化
            ell = alpha*ell + rowsum(E)  # 每轮 j 更新一次
            publish E -> E_smem; barrier()

        [1.1.2] for w in range(0, d, Bv):
            W = [w, min(w+Bv,d))
            load V[J,W] -> V_smem        # 物理容量 Bc×Bv；越界填 0
            barrier()
            U[:,W] = alpha[:,None]*U[:,W] + E_smem[:,J] @ V_smem[J,W]
            barrier()                    # V 可替换；最后一轮也结束了 E 的消费

        m = m_new                        # 跨 j 保留 m、ell、U
        # 下一轮 j 可以重用 K/V/E；所有协作线程仍参与同步

    [F] O[I,:] = U/ell[:,None]           # 仅在全部 j 完成后写回
        LSE[I] = m+log(ell)
```

`I/J/R/W` 在共享区使用相对各自起点的局部偏移，以上下标保留全局符号以对应主图。
物理尾部容量不参与 rowmax/rowsum；若实现保留完整物理 S 块，应在归约前将无效 key 列置为 −∞，
无效 query 行不更新或写回，但不能提前退出协作同步。k 尾部零填充，w 尾部不写回。
本例无 causal mask；加入 causal 时还需处理跳过块及整行无有效项，不能只修改一个颜色。

## 图文对应

| 标识 | 图中对象与方向 | 有效访问及生命周期 |
|---|---|---|
| 1 / I | Q、S、O 同一行带，左侧并行括号 | I 行归一个 CTA；Q 与 m/ell/U 跨全部 j 保留 |
| 1.1 | Kᵀ 向右、V 向下，同一 j 编号 | J 同时选择 K 和 V 的 key 行；每轮重置 S |
| 1.1.1 | Q 向右、Kᵀ 向下，同一 k 编号 | R 配对加载并归约；K 消费结束后复用 |
| A | 当前 Sᵢⱼ → Eᵢⱼ；存储图的行状态 | k 完成后更新最大值和分母，E 保留至 w 完成 |
| 1.1.2 | V、O 同向列箭头 | W 选择输出列；每轮 j 对每个 U[:,W] 缩放一次并累加 |
| F | O 与 HBM 写回连线 | 全部 j 完成后归一化，写有效 O 和 LSE |

## 存储与同步

![共享缓冲、寄存器状态与写回](storage.png)

共享容量为 `4*(Br*d + Bc*Bk + Bc*Bv + Br*Bc)` 字节。

| 共享缓冲 | 单份容量（字节） | 份数 |
|---|---|---|
{storage_table}

合计 {sum(buffers.values())} 字节，即 {sum(buffers.values())/1024:g} KiB/CTA。
Q 跨 j 驻留，K 每 k 替换，V 每 w 替换，E 每 j 替换。K/V 独立分配，未做别名复用；没有双缓冲。
寄存器分布的逻辑主体为 U（Br×d）与 S（Br×Bc），另有 m/ell/m_new/alpha 和临时量。
这些字节数不是编译后的物理寄存器分配，未计 padding、归约 scratch、spill 和编译器临时量。
HBM 输入 Q/K/V，输出 O/LSE；完整 S/P 不落 HBM。

每次协作加载后等待可见，每次覆盖前等待全部消费者结束。E 发布后同步，最后一个 w 消费后才允许覆盖。
未提供目标内核与硬件，因此未映射 warp/lane、MMA 指令、访存合并、实际寄存器数或占用率；本案例不能据此证明硬件可运行性。

## 验证与重绘

固定种子 {report['seed']}，float64 块级执行与独立稠密 softmax 比较：
最大输出误差 {report['max_output_error']:.3g}，最大 LSE 误差 {report['max_lse_error']:.3g}。
另用 N=11,d=7,Br=4,Bc=3,Bk=3,Bv=2 校核四个轴的尾块。
详细参数、数值误差与依赖版本见 [verification.json](verification.json)。

```powershell
{command}
```

复用已有目录时在上述命令后加 `--force`；也可在本目录运行 `python -B -X utf8 draw.py --force`。
重绘依赖本机安装的 note-draw，位置写在脚本中。
"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--force", action="store_true", help="replace matching generated files")
    args = parser.parse_args(argv)
    dest = args.out.resolve()
    c = Config()
    report = verify(c)
    report["edge_case"] = verify(Config(11,7,4,3,3,2))
    report["versions"] = {"python": platform.python_version(), "numpy": np.__version__, "matplotlib": matplotlib.__version__}
    command = f'python -B -X utf8 "{Path(__file__).resolve()}" --out "{dest}"'
    # Complete rendering and audits before copying any file to the destination.
    with tempfile.TemporaryDirectory(prefix="fa engineering ") as temp:
        stage = Path(temp)
        for name, page in (("overview",overview(c)),("storage",storage(c))):
            page.save(stage/name, proof=stage)
        (stage/"verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        (stage/"pseudocode.md").write_text(markdown(c,report,command),encoding="utf8")
        (stage/"draw.py").write_text(
            "# Requires the installed note-draw example and its drawing dependencies.\n"
            "import sys\nfrom pathlib import Path\n"
            f"sys.path.insert(0, {str(Path(__file__).resolve().parent.parent)!r})\n"
            "from engineering.flash_attention import main\n"
            "if __name__ == '__main__':\n"
            "    main(['--out', str(Path(__file__).resolve().parent), *sys.argv[1:]])\n",encoding="utf8")
        files = sorted(stage.iterdir())
        for src in files:
            target = dest/src.name
            if target.is_symlink() or target.exists() and (not args.force or not target.is_file()):
                raise FileExistsError(target)
        dest.mkdir(parents=True,exist_ok=True)
        for src in files:
            with (dest/src.name).open("wb" if args.force else "xb") as stream:
                stream.write(src.read_bytes())
    print(dest/"pseudocode.md")


if __name__ == "__main__":
    main()
