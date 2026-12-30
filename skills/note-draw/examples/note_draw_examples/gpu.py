"""SIMT teaching kernel. Each CTA covers at most 64 x 64 outputs."""
import numpy as np
from note_draw import (Page,arrow,box,label,tiles,space,path,INK,BLUE,TEAL,RED,GOLD,SOFT,MINT,SAND,SKY)
from .gemm_plan import Plan
from .pipeline import stages

def verify_gemm(plan):
    m,n,k=[a.edges[-1] for a in (plan.m,plan.n,plan.k)]
    if max(*plan.m.sizes,*plan.n.sizes)>64 or max(plan.k.sizes)>32:
        raise ValueError("64x64x32 physical capacity exceeded; split or choose a larger kernel")
    rng=np.random.default_rng(42)
    a,b=rng.normal(size=(m,k)),rng.normal(size=(k,n))
    c=np.zeros((m,n))
    for i,j,p in plan.traverse():
        u,v,w=plan.blocks(i,j,p)
        # Model masked cooperative loads and predicated register stores.
        l,r=np.zeros((64,32)),np.zeros((32,64))
        h,d=a[u].shape
        width=b[v].shape[1]
        l[:h,:d],r[:d,:width]=a[u],b[v]
        c[w]+=(l@r)[:h,:width]
    np.testing.assert_allclose(c,a@b,atol=1e-10)
    return c

def gemm(plan=None,focus=None):
    plan=plan or Plan.make()
    m,n,k=plan.m,plan.n,plan.k
    i,j=focus if focus is not None else (len(m.sizes)-1,len(n.sizes)-1)
    if min(i,j)<0:raise ValueError("negative tile")
    h,w=m.sizes[i],n.sizes[j]
    if len(m.sizes)*len(n.sizes)*len(k.sizes)>4096:raise ValueError("Too many snapshots. Use a representative subgrid.")
    verify_gemm(plan)
    count=len(k.sizes)
    # Paginate at three iterations while retaining global step numbers.
    for start in range(0,count,3):
        q=Page("GPU 01    /    SIMT GEMM     •     01    /    TILE WALK",
          f"Block ({j}, {i})   ·   固定输出块，沿 K 轴配对推进",
          f"M={m.edges[-1]}   N={n.edges[-1]}   K={k.edges[-1]}    |    Grid ({len(n.sizes)}, {len(m.sizes)}) 并行    ·    C += A × B    |    绿 已读    橙 当前    灰 待用",
          min(count-start,3),3)
        for t in range(start,min(start+3,count)):
            r=(t-start)*3
            d=k.sizes[t]
            def state(p):return SAND if p==t else MINT if p<t else SOFT
            for left in (True,False):
                a,b=(m,k) if left else (k,n)
                top=f"A [{i}, {t}]     {h} × {d}     →" if left else f"B [{t}, {j}]     {d} × {w}     ↓"
                ax=q.panel(r+int(not left),top, f"行 {m.edges[i]}:{m.edges[i+1]}   ·   k ∈ [{k.edges[t]}, {k.edges[t+1]})" if left else f"列 {n.edges[j]}:{n.edges[j+1]}   ·   第 {t+1}/{count} 轮    K +{d}")
                def shade(y,x):
                    return (state(x) if y==i else SOFT) if left else (state(y) if x==j else SOFT)
                centers=tiles(ax,a.sizes,b.sizes,shade,edge="#a1b3c5")
                focus_xy=centers[i,t] if left else centers[t,j]
                pad=.08*max(a.edges[-1],b.edges[-1])
                if left: arrow(ax,(0,-pad),(b.edges[-1],-pad),clip_on=False)
                else:arrow(ax,(-pad,0),(-pad,a.edges[-1]),clip_on=False)
                ax.scatter(*focus_xy,s=45,c=RED,zorder=6)
                space(ax,(-1.6*pad,b.edges[-1]+pad/2),(a.edges[-1]+pad/2,-1.6*pad))
            ax=q.panel(r+2,f"C [{i}, {j}]     {h} × {w}",("寄存器清零后累加" if t==0 else "继续累加") + (" → 写回" if t+1==count else " · 保留"))
            centers=tiles(ax,m.sizes,n.sizes,lambda y,x:SKY if (y,x)==(i,j) else SOFT,edge="#a1b3c5")
            for (y,x),pt in centers.items():
                if min(m.sizes[y],n.sizes[x])>=max(m.edges[-1],n.edges[-1])*.16:
                    label(ax,*pt,f"({x},{y})",BLUE if (y,x)==(i,j) else INK,10)
            box(ax,n.edges[j],m.edges[i],w,h,"none",BLUE,lw=2.6,clip_on=False)
        yield q
    q=Page("GPU 01    /    SIMT GEMM     •     02    /    OWNERSHIP",
           "一个线程保留 4 × 4 个累加值，越界位置禁止写回",
           f"示例 FP32   ·   blockDim (16,16)   ·   8 warps   ·   C 基址 ({m.edges[i]}, {n.edges[j]})   ·   有效 {h} × {w} / 物理 64 × 64",2,3)
    ax=q.panel(0,"CTA   /   64 × 64","斜线 屏蔽写回   ·   红框 Warp 0")
    box(ax,0,0,64,64,SOFT,"#98a9ba",hatch="///")
    box(ax,0,0,w,h,SKY,BLUE,None)
    for y in range(8,64,8):path(ax,[(0,y),(64,y)],INK,lw=.6,zorder=0)
    box(ax,0,0,64,8,"none",RED,lw=2,clip_on=False)
    space(ax,(0,64),(64,0))
    ax=q.panel(1,"Warp 0   /   8 × 64","每个小格为一个线程的 4 × 4")
    tiles(ax,[4]*2,[4]*16,lambda y,x:SAND if (x,y)==(2,1) else MINT)
    label(ax,10,13,"lane 18",RED)
    arrow(ax,(10,11),(10,6),RED)
    space(ax,(0,64),(20,-8))
    ax=q.panel(2,"Thread (2,1)   /   lane 18","局部行 [4,8)   列 [8,12)")
    tiles(ax,[1]*4,[1]*4,lambda y,x:SAND if y+4<h and x+8<w else SOFT,lambda y,x:"+" if y+4<h and x+8<w else "×")
    ax=q.panel(3,"共享内存   /   两组缓冲","行主序协作加载，超界填 0")
    space(ax,(0,10),(0,10))
    box(ax,1,1,3,6,MINT,TEAL,"A\n64×32")
    box(ax,4.5,4,5,2.5,SKY,BLUE,"B   32×64")
    label(ax,5,8.5,"t = 16 ty + tx",size=11)
    label(ax,6.8,2,"索引 t + 256 s\ns = 0 … 7",size=10)
    ax=q.panel(4,"每轮内层   /   q = 0 … ΔK−1","等待数据就绪 → CTA 同步")
    space(ax,(0,10),(0,10))
    box(ax,1,1,1,6,MINT,TEAL)
    box(ax,3,8,6,1,SKY,BLUE)
    box(ax,3,1,6,6,SAND,GOLD,"4 × 1  ⊗  1 × 4\n16 FMA")
    arrow(ax,(1.5,4),(3.4,4))
    arrow(ax,(6,8.5),(6,6.6))
    ax=q.panel(5,"C   /   寄存器 → 全局内存","只在最后一轮后写回")
    space(ax,(0,10),(0,10))
    for y,t in [(8,"row = 4 ty + u"),(6,"col = 4 tx + v"),(4,"u, v ∈ {0, 1, 2, 3}"),(1.5,f"row < {h}   ∧   col < {w}")]:
        box(ax,0,y-.8,10,1.6,SKY if y<2 else SOFT,text=t,size=11)
    yield q
    for start in range(0,count+1,5):
        seq=list(stages(count))[start:start+5]
        q=Page("GPU 01    /    SIMT GEMM     •     03    /    PIPELINE",
              "双缓冲   ·   预取下一对 Tile，计算当前外积",
              "示例调度，横轴为依赖阶段，实际重叠取决于硬件。每阶段末等待拷贝完成并做全块同步，再交换读写区。")
        ax=q.panel(0,"外层 p 遍历 K 块      →      内层 q 遍历块内 K      →      每线程更新 16 个寄存器","两组共享内存共 32 KiB   ·   W 写入    R 读取    A / B 使用相同的 K 区间")
        space(ax,(-1,len(seq)),(5,0),False)
        for row,name in enumerate(["phase","SMEM 0","SMEM 1","FMA","C"]):label(ax,-.1,row+.5,name,ha="right")
        for col,(load,compute) in enumerate(seq):
            label(ax,col+.5,.5,start+col,BLUE)
            if load is not None:box(ax,col,1+load%2,1,1,SKY,text=f"W   p{load} · {k.sizes[load]}")
            if compute is not None:
                box(ax,col,1+compute%2,1,1,MINT,text=f"R   p{compute}")
                box(ax,col,3,1,1,SAND,text=f"q < {k.sizes[compute]}")
            box(ax,col,4,1,1,SOFT,text="清零" if compute is None else "累加 → 写回" if compute==count-1 else "累加")
        yield q

def hardware():
    q=Page("GPU 02    /    TENSOR CORE","从 CTA 到一条矩阵乘加指令","示例分层   ·   FP16 输入 / FP32 累加   ·   每个 K 阶段深 32   ·   图中坐标均为父块内偏移",cols=3)
    for i,(r,c,depth,caption) in enumerate([(128,128,32,"4 warps 并行，各占 64 × 64"),(64,64,32,"每个 Warp 覆盖 4 × 8 个输出片"),(16,8,16,"32 lanes 协作，按 K 连做两次")]):
        ax=q.panel(i,["CTA","Warp 0","mma.m16n8k16"][i]+f"   /   {r} × {c} × {depth}",caption)
        if i<2:tiles(ax,[64]*2 if i==0 else [16]*4,[64]*2 if i==0 else [8]*8,lambda y,x:SAND if x==y==0 else SKY,lambda y,x:f"W{2*y+x}" if not i else "")
        else:
            space(ax,(0,26),(34,0))
            box(ax,0,17,16,16,MINT,text="A  16 × 16")
            box(ax,17,0,8,16,SKY,text="B\n16 × 8",size=10)
            box(ax,17,17,8,16,SAND,text="D\n16 × 8")
    yield q
    q=Page("GPU 03    /    REDUCTION","每轮将右半区加到左半区","8 个线程   ·   Shared Memory   ·   每轮读写后全块同步，非活跃线程也参加同步")
    ax=q.panel(0,"同一列对应固定线程，橙色为本轮读入的右操作数","最终由线程 0 写出")
    x=np.arange(1,9)
    space(ax,(-1,8),(7,0),False)
    for t in range(4):
        d=len(x)//2
        label(ax,-.5,2*t+.45,f"s={d}")
        for i,v in enumerate(x):
            box(ax,i,2*t,1,.9,SAND if i>=d and d else MINT,text=v)
            if i<d:arrow(ax,(i+d+.5,2*t+.9),(i+.5,2*t+2),BLUE)
        if d:x=x[:d]+x[d:]
    np.testing.assert_equal(x,[36])
    yield q
    q=Page("GPU 04    /    MEMORY BANKS","列读取   ·   多一列 Padding 如何分散访问","32 个线程分别读取 tile[lane, 0]   ·   FP32   ·   32 banks，4 字节一组   ·   bank = (lane × stride) mod 32",cols=2)
    for j in [0,1]:
        lanes=np.arange(32)
        banks=lanes*(32+j)%32
        ax=q.panel(j,f"行跨度 {32+j}   /   {len(set(banks))} 个 bank",["不同地址同时落入 bank 0","32 个地址分别落入不同 bank"][j])
        space(ax,(-1,32),(-.3,1.3),False)
        for a,b in zip(lanes,banks):path(ax,[(a,1),(b,0)],TEAL if j else RED,lw=1)
        for y in [0,1]:
            ax.scatter(lanes,np.full(32,y),s=16,color=INK)
            for x in [0,15,31]:label(ax,x,1.2 if y else -.2,("lane " if y else "bank ")+str(x),size=10)
    yield q
