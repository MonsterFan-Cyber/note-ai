import numpy as np
from . import (Partition,Plan,Page,stages,arrow,box,label,matrix,tiles,space,path,INK,BLUE,TEAL,RED,GOLD,SOFT,MINT,SAND,SKY)

def scores(q,k,causal):
    s=q@k.T/np.sqrt(q.shape[1])
    if causal:s[np.triu_indices(len(q),1)]=-np.inf
    return s

def dense(q,k,v,causal):
    s=scores(q,k,causal)
    p=np.exp(s-s.max(1,keepdims=True))
    p/=p.sum(1,keepdims=True)
    return p@v,p

def online(q,k,v,br,bc,causal):
    """CPU reference for square self-attention, starting at key zero."""
    n,d=q.shape
    out=np.zeros_like(q,dtype=float)
    lse=np.zeros((n,1))
    trace=[]
    for a in range(0,n,br):
        ix=slice(a,a+br)
        m=np.full((len(q[ix]),1),-np.inf)
        l=np.zeros_like(m)
        acc=np.zeros_like(out[ix])
        for b in range(0,n,bc):
            if causal and b>=a+len(m):break
            j=slice(b,b+bc)
            s=q[ix]@k[j].T/np.sqrt(d)
            if causal:s[np.arange(a,a+len(m))[:,None]<np.arange(b,b+len(k[j]))]=-np.inf
            new=np.maximum(m,s.max(axis=1,keepdims=True))
            alpha=np.exp(m-new)
            e=np.exp(s-new)
            acc=alpha*acc+e@v[j]
            l=alpha*l+e.sum(1,keepdims=True)
            m=new
            trace.append((a,b,m.copy(),l.copy(),acc.copy(),alpha.copy()))
        out[ix]=acc/l
        lse[ix]=m+np.log(l)
    return out,lse,trace

def backward(q,k,v,o,lse,do,br,bc,causal):
    n,d=q.shape
    dq,dk,dv=np.zeros((3,n,d))
    for b in range(0,n,bc):
        j=slice(b,b+bc)
        for a in range(0,n,br):
            i=slice(a,a+br)
            s=q[i]@k[j].T/np.sqrt(d)
            if causal:s[np.arange(n)[i,None]<np.arange(n)[j]]=-np.inf
            p=np.exp(s-lse[i])
            ds=p*(do[i]@v[j].T-(o[i]*do[i]).sum(1,keepdims=True))/np.sqrt(d)
            dv[j]+=p.T@do[i]
            dk[j]+=ds.T@q[i]
            dq[i]+=ds@k[j]
    return dq,dk,dv

def flash():
    tag="AI 04    /    FLASHATTENTION-2     •     "
    p=Page(tag+"01    /    HBM","同一个输出，显存中保留的数据不同","单头示例   ·   N = 4096，d = 128   ·   缩放因子 1 / √128   ·   不含 dropout，比较前向激活",cols=2)
    for t in (0,1):
        ax=p.panel(t,["标准分步实现   /   HBM","FA2   /   当前片上工作集"][t],["S 和 P 各有 16,777,216 个元素","HBM 写回 O 与每行 LSE"][t])
        space(ax,(0,16),(0,8))
        for x,s in [(0,"Q"),(1,"K"),(2,"V")]:box(ax,x,1,.95,6,MINT,text=s)
        arrow(ax,(3,4),(4.5,4))
        for x,s in [(4.5,"S"),(9,"P")]:
            box(ax,x,2,4,4,SOFT,"#819eb1" if t else "white",None if t else s,linestyle="--" if t else "-")
            if t:
                box(ax,x+1,3.8,.6,1.2,SAND,GOLD)
                label(ax,x+2,1.2,s+" 块")
        arrow(ax,(13,4),(14.6,4))
        box(ax,14.6,1,1.1,6,SKY,text="O")
    yield p
    p=Page(tag+"02    /    TILING","固定 128 行 Q，每轮读 64 行 K 和 V","教学配置   ·   每头 32 个 Q 块并行，每块完整扫描 64 个 KV 块   ·   展开第 i 个 CTA 的第 j 轮",cols=3)
    for t,(r,c,head,tail) in enumerate([(128,128,"Qᵢ  ·  128 × 128","行 [128·i, 128·i+128)"),(64,128,"Kⱼ 和 Vⱼ  ·  各 64 × 128","行 [64·j, 64·j+64)"),(128,64,"Sᵢⱼ  ·  128 × 64","Qᵢ Kⱼᵀ / √128  →  在线更新")]):
        ax=p.panel(t,head,tail)
        tiles(ax,[32]*(r//32),[32]*(c//32),lambda y,x:[MINT,SKY,SAND][t])
        space(ax,((c-128)/2,(c+128)/2),((r+128)/2,(r-128)/2))
    yield p
    p=Page(tag+"03    /    GRID","不同 CTA 并行负责不同行，块内沿列前进","每头独立   ·   展示前 4 个 CTA 和前 6 轮   ·   方格表示计算范围，完整分数矩阵不落入 HBM")
    ax=p.panel(0,"KV 块 j    →    0 … 63      /      每轮 ΔK = 64 行","当前示例 j = 2   ·   每个 CTA 独立维护 128 行状态，完成第 63 轮后写回")
    space(ax,(-1.6,8),(4,0),False)
    for i in range(4):
        label(ax,-.12,i+.5,f"CTA {i}  ·  Q{i}",ha="right")
        for j in range(6):box(ax,j,i,1,1,MINT if j<2 else SAND if j==2 else SOFT,text=f"{i}, {j}")
        arrow(ax,(6,i+.5),(6.9,i+.5))
        box(ax,7,i,1,1,SKY,text=f"O{i}")
    yield p
    p=Page(tag+"04    /    WORKING SET","Q 驻留，K / V 流入，逐行累加到最终写回","教学内核的存储分配示意   ·   具体寄存器布局依赖实现   ·   每轮等待协作加载完成，覆盖共享区前同步")
    ax=p.panel(0,"HBM                             片上共享区                          寄存器与运算                           HBM","i 固定   ·   内层 j 依次取 0 … 63   ·   初值 m = −∞，ℓ = 0，U = 0")
    space(ax,(0,16),(0,6),False)
    for row,(a,b,c) in enumerate([("Qᵢ","Qᵢ  常驻","S = Qᵢ Kⱼᵀ / √d"),("Kⱼ","Kⱼ  替换","m, ℓ, E = exp(S − m)"),("Vⱼ","Vⱼ  替换","U ← αU + E Vⱼ")]):
        y=4.5-2*row
        for x,w,t,fc in [(0,2.4,a,SOFT),(4,2.4,b,MINT),(8,4,c,SAND)]:box(ax,x,y,w,1.3,fc,text=t)
        for x in (2.4,6.4):arrow(ax,(x,y+.65),(x+1.6,y+.65))
    for y in [4.5,2.5]:arrow(ax,(10,y),(10,y-.7))
    arrow(ax,(6.4,3.3),(8,4.9),BLUE)
    box(ax,13.3,.5,2.7,1.3,SKY,text="Oᵢ = U / ℓ")
    box(ax,13.3,2.5,2.7,1.3,SKY,text="Lᵢ = m + log ℓ")
    for y in (1.15,3.15):arrow(ax,(12,y),(13.3,y))
    yield p
    q=np.tile([1.,1.],(6,1))
    k=np.c_[[1,0,2,1,-1,3],np.zeros(6)]*np.sqrt(2)
    v=np.array([[1.,0],[0,2],[1,1],[2,1],[0,1],[1,3]])
    o,l,tr=online(q,k,v,2,2,True)
    np.testing.assert_allclose(o,dense(q,k,v,True)[0])
    p=Page(tag+"05    /    ONLINE SOFTMAX","最大值变化时，旧分母和旧累加器一起缩放","数值例   ·   仅看末行，d = 2，Q = [1, 1]   ·   S 已缩放   ·   α = exp(m旧 − m新)，E = exp(S − m新)",cols=3,height=6.4)
    for j,(_,b,m,z,u,alpha) in enumerate(tr[-3:]):
        a=p.panel(j,f"第 {j+1} 块   /   α = {alpha[-1,0]:.3f}", "U ← αU + EV" if j<2 else "O = U / ℓ = [%.3f, %.3f]"%tuple(o[-1]))
        space(a,(0,10),(0,10))
        for t in range(2):
            box(a,t*5,8,5,1.5,SAND,text=f"S = {scores(q,k,True)[-1,b+t]:g}")
            box(a,t*5,6.5,5,1.5,SKY,text="V = [%g, %g]"%tuple(v[b+t]),size=10)
        arrow(a,(5,6.4),(5,5.3))
        for y,s in [(4,"m = %.2f"%m[-1,0]),(2.5,"ℓ = αℓ + ΣE = %.3f"%z[-1,0]),(1,"U = [%.3f, %.3f]"%tuple(u[-1]))]:box(a,0,y,10,1.4,MINT,text=s,size=11)
    yield p
    p=Page(tag+"06    /    WARPS","切分 Q 后，每个 Warp 独立完成自己的输出行","前向   ·   4 warps 示意   ·   同色同号表示同一个 Warp 的工作   ·   浅灰表示共享访问",cols=2)
    for t in (0,1):
        ax=p.panel(t,["FA1   /   Split-K","FA2   /   Split-Q"][t],["局部结果经共享内存合并","每个 Warp 写 32 行，免跨 Warp 输出归约"][t])
        space(ax,(0,15),(0,7))
        for x,s,split in [(0,"Q",t),(5.5,"K, V",1-t),(11,"O",t)]:
            label(ax,x+2,6.4,s)
            if split:
                for r,fc in enumerate([MINT,SKY,SAND,"#efcfdf"]):box(ax,x,4.5-1.3*r,4,1.3,fc,text=f"W{r}",size=10)
            else:box(ax,x,.6,4,5.2,SOFT,text="Σ" if x==11 else "共享")
        for x in [4,9.5]:arrow(ax,(x,3.2),(x+1.5,3.2))
    yield p
    p=Page(tag+"07    /    CAUSAL MASK","按全局行列索引比较，跨对角线的块逐元素屏蔽","方格按真实比例   ·   绿 全算    灰 跳过    橙 局部有效    × 屏蔽   ·   左上对齐的自注意力",cols=2)
    for t,b in enumerate([4,3]):
        ax=p.panel(t,f"Q 块 4 行   /   KV 块 {b} 行","只保留 key 下标 ≤ query 下标")
        for i in range(0,12,4):
            for j in range(0,12,b):
                mask=np.arange(i,i+4)[:,None]>=np.arange(j,j+b)
                box(ax,j,i,b,4,MINT if mask.all() else SAND if mask.any() else SOFT,INK)
                if mask.any():
                    for y,x in zip(*np.where(~mask)):box(ax,j+x,i+y,1,1,SOFT,text="×",size=9)
        space(ax,(0,12),(12,0))
    yield p
    do=np.ones_like(o)
    dq,dk,dv=backward(q,k,v,o,l,do,2,2,True)
    np.testing.assert_allclose(dv.sum(0),do.sum(0))
    p=Page(tag+"08    /    BACKWARD","反向按列分工，多个 CTA 共同更新 dQ","沿用第 5 图，dO 全为 1   ·   读 Q、K、V、O 和 LSE   ·   重算 P = exp(S − LSE)，因果掩码保持一致",cols=3)
    ax=p.panel(0,"每列一个 CTA   /   i ↓","每轮重算 2 × 2 的 P 块")
    tiles(ax,[2]*3,[2]*3,lambda i,j:SOFT if j>i else [MINT,SAND,SKY][j],lambda i,j:"×" if j>i else f"CTA {j}",10)
    ax=p.panel(1,"dQ   /   跨列原子累加","dS K / √d   ·   6 × 2")
    matrix(ax,dq,lambda i,j:SOFT if j else MINT,".2f",10)
    ax=p.panel(2,"各列私有 dK 和 dV","dSᵀ Q / √d     |     Pᵀ dO")
    matrix(ax,np.c_[dk,dv],lambda i,j:SAND if j<2 else SKY,".2f",10)
    yield p
